"""Durable note storage abstraction: filesystem locally, PostgreSQL when enabled."""

from __future__ import annotations

import hashlib

from commander.errors import DomainError
from commander.workspace import Workspace


class DatabaseNotes:
    def __init__(self, db, owner):
        self.db = db
        self.owner = owner

    def list(self):
        return self.db.all(
            "SELECT name FROM notes WHERE owner_id=%s ORDER BY created_at DESC, name", (self.owner,)
        )

    def read(self, name):
        row = self.db.one(
            "SELECT content FROM notes WHERE owner_id=%s AND name=%s", (self.owner, name)
        )
        if not row:
            raise DomainError("Note not found", 404)
        return row["content"]

    def write(self, name, content):
        digest = hashlib.sha256(content.encode()).hexdigest()
        row = self.db.one(
            """INSERT INTO notes(owner_id,name,content,sha256) VALUES (%s,%s,%s,%s)
               ON CONFLICT(owner_id,name) DO NOTHING RETURNING name,octet_length(content) AS bytes""",
            (self.owner, name, content, digest),
        )
        if not row:
            raise DomainError("Note already exists", 409, "conflict")
        return {"name": row["name"], "bytes": row["bytes"], "verified": True}

    def check(self):
        self.db.one("SELECT 1")
        return True


def note_store(db, settings, owner):
    if settings.database_notes:
        return DatabaseNotes(db, owner)
    return Workspace(settings.workspace_root, owner)
