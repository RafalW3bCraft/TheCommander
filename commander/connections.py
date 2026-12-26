from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Any

from cryptography.fernet import Fernet
from pydantic import ValidationError

from commander import auth
from commander.db import json
from commander.errors import DomainError
from commander.providers import Provider, ProviderError
from commander.settings import inference_endpoint, inference_model

KINDS = ("nebius", "github", "tavily", "workspace", "openai", "anthropic", "vultr")


def usable_secret(value):
    return bool(
        value
        and value.isascii()
        and value.isprintable()
        and not any(c.isspace() for c in value)
        and not any(part in value.lower() for part in ("your-", "change-this", "placeholder"))
    )


@contextmanager
def owner_lock(db, owner):
    # Session lock serializes revoke/cancel against the dispatch boundary. Separate
    # transactions persist intent before I/O; process death releases the lock.
    # The request-level 15s statement timeout must not abort a waiter while a
    # bounded model/provider call is still inside the critical section.
    with db.connect(statement_timeout_ms=120000) as conn:
        conn.commit()
        conn.autocommit = True
        conn.execute("SELECT pg_advisory_lock(hashtextextended(%s, 719))", (str(owner),))
        try:
            yield
        finally:
            conn.execute("SELECT pg_advisory_unlock(hashtextextended(%s, 719))", (str(owner),))


class Connections:
    def __init__(self, db, settings, transport=None):
        self.db, self.settings = db, settings
        self.cipher = Fernet(settings.encryption_key.encode())
        self.provider = Provider(settings, transport)

    def get(self, owner, kind):
        auth.require_active(self.db, owner)
        row = self.db.one("SELECT * FROM connections WHERE owner_id=%s AND kind=%s", (owner, kind))
        if not row and kind == "vultr":
            from commander.demo_grants import connection

            return connection(self.db, owner)
        if not row or row["status"] == "revoked":
            raise DomainError(f"Configure the {kind} connection first", 409, "disconnected")
        if not row["config"].get("enabled", True):
            raise DomainError(f"The {kind} connection is disabled", 409, "disabled")
        expiry = row["config"].get("expires_at")
        if expiry and datetime.fromisoformat(expiry) <= datetime.now(timezone.utc):
            raise DomainError(f"The {kind} credential has expired; replace it", 409, "expired")
        return row

    def secret(self, row):
        return self.cipher.decrypt(bytes(row["secret"])).decode() if row["secret"] else ""

    def list(self, owner):
        auth.require_active(self.db, owner)
        rows = {
            r["kind"]: r
            for r in self.db.all("SELECT * FROM connections WHERE owner_id=%s", (owner,))
        }
        result = []
        for kind in KINDS:
            row = rows.get(kind)
            item: dict[str, Any] = {
                "kind": kind,
                "status": "unconfigured",
                "revision": 0,
                "config": {},
                "validated_at": None,
                "detail": None,
            }
            if row:
                item.update({k: row[k] for k in item if k in row})
                if row["status"] == "validated" and row["validated_at"] < datetime.now(
                    timezone.utc
                ) - timedelta(days=1):
                    item["status"] = "stale"
            if (
                row
                and row["status"] != "revoked"
                and row["config"].get("expires_at")
                and datetime.fromisoformat(row["config"]["expires_at"])
                <= datetime.now(timezone.utc)
            ):
                item["status"] = "expired"
            if row and row["status"] != "revoked" and not row["config"].get("enabled", True):
                item["status"] = "disabled"
            if kind == "nebius":
                from commander.preferences import resolve

                effective = resolve(self.db, self.settings, owner)
                item["config"] = {
                    **item["config"],
                    "model": effective.nebius_model,
                    "endpoint": effective.nebius_base_url,
                }
            if kind == "vultr" and not row:
                from commander.demo_grants import current

                grant = current(self.db, owner)
                if grant:
                    item.update(
                        status="validated",
                        revision=grant["connection_revision"],
                        config={"model": grant["model"], "delegated": True},
                        detail="Expiring operator-managed demo allowance; credentials are not shared",
                    )
            result.append(item)
        return result

    def save(self, owner, kind, data):
        if kind not in KINDS:
            raise DomainError("Unknown connection", 404)
        if kind == "github" and not data.repository:
            raise DomainError("Select exactly one owner/repository", 422)
        with owner_lock(self.db, owner):
            auth.require_active(self.db, owner)
            current = self.db.one(
                "SELECT * FROM connections WHERE owner_id=%s AND kind=%s", (owner, kind)
            )
            if data.revision != (current["revision"] if current else 0):
                raise DomainError(
                    "Connection changed; reload before saving", 409, "revision_conflict"
                )
            secret = data.secret
            if not secret and current and current["status"] != "revoked":
                secret = self.secret(current)
            if kind != "workspace" and not usable_secret(secret):
                raise DomainError("Enter a real provider credential", 422, "unconfigured")
            config = {
                "repository": data.repository,
                "domains": [domain.lower() for domain in data.domains],
                "enabled": data.enabled,
                "expires_at": data.expires_at.isoformat() if data.expires_at else None,
            }
            self.db.one(
                """INSERT INTO connections(owner_id,kind,secret,config) VALUES (%s,%s,%s,%s)
            ON CONFLICT(owner_id,kind) DO UPDATE SET secret=EXCLUDED.secret,config=EXCLUDED.config,status='configured',revision=connections.revision+1,validated_at=NULL,detail=NULL RETURNING kind""",
                (
                    owner,
                    kind,
                    self.cipher.encrypt(secret.encode()) if secret else None,
                    json(config),
                ),
            )
            self.invalidate(owner, kind)
        return self.list(owner)

    def invalidate(self, owner, kind):
        if kind == "github":
            affected = self.db.all(
                "SELECT DISTINCT run_id FROM actions WHERE owner_id=%s AND status IN ('pending','approved')",
                (owner,),
            )
            self.db.one(
                "UPDATE actions SET status='denied',error='Connection changed or revoked' WHERE owner_id=%s AND status IN ('pending','approved') RETURNING id",
                (owner,),
            )
            run_ids = [row["run_id"] for row in affected]
            if run_ids:
                self.db.one(
                    """UPDATE runs SET status='failed',error='Connection changed or revoked',updated_at=now()
                       WHERE owner_id=%s AND id = ANY(%s) AND status IN ('waiting_approval','queued')
                       AND NOT EXISTS(SELECT 1 FROM actions a WHERE a.run_id=runs.id AND a.status IN ('approved','executing','uncertain'))
                       RETURNING id""",
                    (owner, run_ids),
                )

    def revoke(self, owner, kind):
        with owner_lock(self.db, owner):
            auth.require_active(self.db, owner)
            self.db.one(
                "UPDATE connections SET status='revoked',secret=NULL,revision=revision+1,validated_at=NULL WHERE owner_id=%s AND kind=%s RETURNING kind",
                (owner, kind),
            )
            self.invalidate(owner, kind)
        return self.list(owner)

    def validate(self, owner, kind):
        with owner_lock(self.db, owner):
            return self._validate_locked(owner, kind)

    def _validate_locked(self, owner, kind):
        from commander.preferences import resolve

        effective = resolve(self.db, self.settings, owner)
        provider = Provider(effective, self.provider.transport)
        row = self.get(owner, kind)
        status, detail = "validated", "Connection checked successfully"
        try:
            secret = self.secret(row)
            if kind in ("nebius", "openai", "anthropic", "vultr"):
                from commander.inference import validate_model
                from commander.preferences import discover

                # An optional connection can be checked before selecting it, but
                # generation requires the owner to explicitly choose its model.
                selected = effective.model_copy(update={"inference_provider": kind})
                provider = Provider(selected, self.provider.transport)
                models = discover(provider, selected, secret)
                if kind != "nebius" and effective.inference_provider != kind:
                    if not models:
                        raise ProviderError(
                            "No supported models available", 502, "unavailable_model"
                        )
                    detail = "Account models discovered. Select and validate a model in settings before inference."
                else:
                    if inference_model(selected) not in models:
                        raise ProviderError(
                            "Configured model is unavailable to this account",
                            502,
                            "unavailable_model",
                        )
                    validate_model(self.db, selected, provider, owner, secret)
                    self.db.one(
                        "UPDATE connections SET config=config || %s WHERE owner_id=%s AND kind=%s RETURNING kind",
                        (
                            json(
                                {
                                    "validated_model": inference_model(selected),
                                    "validated_endpoint": inference_endpoint(selected),
                                }
                            ),
                            owner,
                            kind,
                        ),
                    )
                    detail = "Model listed and harmless inference completed"
            elif kind == "github":
                repository = provider.request(
                    "GET",
                    "https://api.github.com/repos/" + row["config"]["repository"],
                    secret,
                    retry=True,
                )
                if not isinstance(repository, dict) or not isinstance(
                    repository.get("full_name"), str
                ):
                    raise ProviderError(
                        "Provider returned malformed repository data", 502, "malformed_response"
                    )
                if repository["full_name"].lower() != row["config"]["repository"].lower():
                    raise ProviderError(
                        "Provider returned a different repository", 502, "unavailable_resource"
                    )
                self.db.one(
                    "UPDATE connections SET config=config || %s WHERE owner_id=%s AND kind=%s AND revision=%s RETURNING kind",
                    (
                        json({"repository": repository["full_name"]}),
                        owner,
                        kind,
                        row["revision"],
                    ),
                )
                detail = "Repository read verified. Issue-write permission is verified only when an approved issue succeeds."
            elif kind == "tavily":
                if not row["config"].get("domains"):
                    raise DomainError(
                        "Set approved research domains before testing Tavily",
                        409,
                        "source_scope_required",
                    )
                self.provider.search(
                    secret, "NVIDIA developer documentation", row["config"].get("domains", [])
                )
            else:
                from commander.notes import note_store

                note_store(self.db, self.settings, owner).check()
        except DomainError as exc:
            status, detail = exc.code, exc.message
        self.db.one(
            "UPDATE connections SET status=%s,detail=%s,validated_at=now() WHERE owner_id=%s AND kind=%s AND revision=%s RETURNING kind",
            (status, detail, owner, kind, row["revision"]),
        )
        return self.list(owner)

    def import_environment(self, owner):
        from commander.auth import require_operator
        from commander.contracts import ConnectionInput

        require_operator(self.db, owner)

        imported = []
        skipped = {}
        for kind, key in [
            ("nebius", self.settings.nebius_api_key),
            ("openai", self.settings.openai_api_key),
            ("anthropic", self.settings.anthropic_api_key),
            ("vultr", self.settings.vultr_api_key),
            ("github", self.settings.github_token),
            ("tavily", self.settings.tavily_api_key),
        ]:
            # Import only missing connections. Saved scopes, expiry and revocation
            # are owner decisions and must not be reset by a bulk import.
            if self.db.one(
                "SELECT 1 FROM connections WHERE owner_id=%s AND kind=%s", (owner, kind)
            ):
                continue
            if not key:
                continue
            if not usable_secret(key) or len(key) > 4096:
                skipped[kind] = (
                    "Check the server credential for placeholders, spaces or invalid characters and length."
                )
                continue
            repository = self.settings.github_repository if kind == "github" else ""
            try:
                data = ConnectionInput(secret=key, repository=repository)
            except ValidationError:
                # Never return Pydantic inputs, which can include credentials.
                skipped[kind] = "Check the server configuration."
                if kind == "github":
                    skipped[kind] = "Set GITHUB_REPOSITORY to owner/repository."
                continue
            if kind == "github" and not repository:
                skipped[kind] = "Set GITHUB_REPOSITORY to owner/repository."
                continue
            self.save(owner, kind, data)
            imported.append(kind)
        return {"imported": imported, "skipped": skipped, "connections": self.list(owner)}
