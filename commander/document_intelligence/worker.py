"""Durable document worker, independent of browser sessions and the run worker."""

from __future__ import annotations

import logging
import signal
import threading
import uuid

from commander.db import Database
from commander.db import json as db_json
from commander.document_intelligence.adapters import PatramAdapter, build_adapter
from commander.document_intelligence.pipeline import document_event, process_job
from commander.errors import DomainError
from commander.settings import Settings

logger = logging.getLogger(__name__)


class DocumentWorker:
    def __init__(self, settings: Settings, adapter: PatramAdapter | None = None, transport=None):
        self.settings = settings
        self.db = Database(settings)
        self.id = str(uuid.uuid4())
        self.adapter = adapter
        if self.adapter is None and settings.document_intelligence_enabled:
            if (
                settings.document_adapter == "patram_transformers"
                and not settings.patram_api_key.strip()
            ):
                raise DomainError(
                    "PATRAM_API_KEY is required on the private runtime worker", 503, "disabled"
                )
            self.adapter = build_adapter(settings, transport)

    def heartbeat(self):
        if not self.settings.document_intelligence_enabled or self.adapter is None:
            return
        self.db.one(
            "INSERT INTO document_worker_heartbeats(id) VALUES (%s) ON CONFLICT(id) DO UPDATE SET seen_at=now() RETURNING id",
            (self.id,),
        )

    def recover(self):
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM document_jobs WHERE status='running' AND lease_until<now() FOR UPDATE SKIP LOCKED"
            ).fetchall()
            for row in rows:
                status = "queued" if row["attempts"] < 3 else "failed"
                conn.execute(
                    """UPDATE document_jobs SET status=%s,stage=%s,lease_token=NULL,lease_until=NULL,
                       error=%s,updated_at=now(),completed_at=CASE WHEN %s='failed' THEN now() ELSE completed_at END
                       WHERE id=%s AND status='running'""",
                    (
                        status,
                        "queued" if status == "queued" else "failed",
                        None
                        if status == "queued"
                        else "Document worker stopped repeatedly; retry limit reached",
                        status,
                        row["id"],
                    ),
                )
                conn.execute(
                    "INSERT INTO document_events(job_id,owner_id,kind,payload) VALUES (%s,%s,'recovered',%s)",
                    (row["id"], row["owner_id"], db_json({"status": status})),
                )

    def claim(self):
        with self.db.connect() as conn:
            row = conn.execute(
                """SELECT j.* FROM document_jobs j
                   WHERE j.status='queued'
                   AND EXISTS(SELECT 1 FROM owners o WHERE o.id=j.owner_id AND o.disabled_at IS NULL)
                   ORDER BY j.created_at, j.id LIMIT 1 FOR UPDATE SKIP LOCKED"""
            ).fetchone()
            if not row:
                return None
            token = uuid.uuid4()
            return conn.execute(
                """UPDATE document_jobs SET status='running',stage='claimed',lease_token=%s,
                   lease_until=now()+make_interval(secs => %s),attempts=attempts+1,updated_at=now()
                   WHERE id=%s RETURNING *""",
                (token, self.settings.document_processing_timeout_seconds + 60, row["id"]),
            ).fetchone()

    def _fail(self, job, error: DomainError):
        failed = self.db.one(
            """UPDATE document_jobs SET status='failed',stage='failed',error=%s,lease_token=NULL,
               lease_until=NULL,updated_at=now(),completed_at=now()
               WHERE id=%s AND owner_id=%s AND status='running' AND lease_token=%s RETURNING id""",
            (error.message, job["id"], job["owner_id"], job["lease_token"]),
        )
        if failed:
            document_event(
                self.db,
                job["id"],
                job["owner_id"],
                "error",
                {"code": error.code, "message": error.message},
            )

    def tick(self):
        if not self.settings.document_intelligence_enabled or self.adapter is None:
            return False
        self.heartbeat()
        self.recover()
        job = self.claim()
        if not job:
            return False
        document_event(self.db, job["id"], job["owner_id"], "started", {"attempt": job["attempts"]})
        try:
            process_job(self.db, self.settings, job, self.adapter)
        except DomainError as exc:
            self._fail(job, exc)
        except Exception as exc:
            logger.warning("document_failure job=%s type=%s", job["id"], type(exc).__name__)
            self._fail(
                job,
                DomainError(
                    "Document processing failed due to an internal error; check diagnostics",
                    500,
                    "internal_error",
                ),
            )
        self.heartbeat()
        return True

    def serve(self):
        self.db.migrate()
        stop = threading.Event()
        signal.signal(signal.SIGTERM, lambda *_: stop.set())
        signal.signal(signal.SIGINT, lambda *_: stop.set())

        def pulse():
            while not stop.wait(10):
                try:
                    self.heartbeat()
                except Exception:
                    logger.error("document_worker_heartbeat_failed")

        thread = threading.Thread(target=pulse, daemon=True)
        thread.start()
        while not stop.is_set():
            try:
                worked = self.tick()
            except Exception:
                logger.error("document_worker_tick_failed")
                worked = False
            if not worked:
                stop.wait(2)
        thread.join(timeout=1)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    DocumentWorker(Settings()).serve()
