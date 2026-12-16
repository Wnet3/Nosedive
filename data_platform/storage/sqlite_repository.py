"""SQLite persistence adapters for local and integration deployments."""

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from threading import local

from data_platform.audit import AuditEvent

class SQLiteStore:
    def __init__(self, database_path):
        self.database_path = str(database_path)
        self._local = local()
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS source_registry (
                    registry_id TEXT PRIMARY KEY,
                    source_id TEXT NOT NULL UNIQUE,
                    entry_json TEXT NOT NULL
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS audit_events (
                    event_id TEXT PRIMARY KEY,
                    aggregate_id TEXT NOT NULL,
                    occurred_at TEXT NOT NULL,
                    event_json TEXT NOT NULL
                )
            """)
            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_audit_aggregate
                ON audit_events (aggregate_id, occurred_at)
            """)

    @contextmanager
    def connection(self):
        active = getattr(self._local, "connection", None)
        if active is not None:
            yield active
            return

        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    @contextmanager
    def transaction(self):
        active = getattr(self._local, "connection", None)
        if active is not None:
            yield active
            return

        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        self._local.connection = connection
        try:
            with connection:
                yield connection
        finally:
            del self._local.connection
            connection.close()

class SQLiteRegistryRepository:
    def __init__(self, store):
        self.store = store

    def get(self, registry_id):
        with self.store.connection() as connection:
            row = connection.execute(
                "SELECT entry_json FROM source_registry WHERE registry_id = ?",
                (registry_id,),
            ).fetchone()
        return json.loads(row["entry_json"]) if row else None

    def save(self, entry):
        payload = json.dumps(entry, sort_keys=True)
        with self.store.connection() as connection:
            connection.execute("""
                INSERT INTO source_registry (registry_id, source_id, entry_json)
                VALUES (?, ?, ?)
                ON CONFLICT(registry_id) DO UPDATE SET
                    source_id = excluded.source_id,
                    entry_json = excluded.entry_json
            """, (entry["registry_id"], entry["source_id"], payload))

    def all(self):
        with self.store.connection() as connection:
            rows = connection.execute(
                "SELECT entry_json FROM source_registry ORDER BY registry_id"
            ).fetchall()
        return [json.loads(row["entry_json"]) for row in rows]

class SQLiteAuditRepository:
    def __init__(self, store):
        self.store = store

    def append(self, event):
        payload = {
            "event_id": event.event_id,
            "aggregate_id": event.aggregate_id,
            "action": event.action,
            "actor": event.actor,
            "occurred_at": event.occurred_at,
            "reason": event.reason,
            "policy_version": event.policy_version,
            "previous_state": event.previous_state,
            "new_state": event.new_state,
        }
        with self.store.connection() as connection:
            connection.execute("""
                INSERT INTO audit_events
                (event_id, aggregate_id, occurred_at, event_json)
                VALUES (?, ?, ?, ?)
            """, (
                event.event_id,
                event.aggregate_id,
                event.occurred_at,
                json.dumps(payload, sort_keys=True),
            ))

    def list_for(self, aggregate_id):
        with self.store.connection() as connection:
            rows = connection.execute("""
                SELECT event_json FROM audit_events
                WHERE aggregate_id = ?
                ORDER BY occurred_at, rowid
            """, (aggregate_id,)).fetchall()
        return [self._to_event(row["event_json"]) for row in rows]

    def all(self):
        with self.store.connection() as connection:
            rows = connection.execute("""
                SELECT event_json FROM audit_events
                ORDER BY occurred_at, rowid
            """).fetchall()
        return [self._to_event(row["event_json"]) for row in rows]

    @staticmethod
    def _to_event(payload):
        data = json.loads(payload)
        return AuditEvent(**data)
