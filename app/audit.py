"""Append-only application audit event helpers."""
import json
from datetime import datetime, timezone
from uuid import uuid4
import sqlite3


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def record(connection: sqlite3.Connection, actor: str, action: str,
           entity_type: str, entity_id: str, details: dict) -> None:
    connection.execute(
        "INSERT INTO audit_events(id,actor,action,entity_type,entity_id,details,created_at) VALUES(?,?,?,?,?,?,?)",
        (str(uuid4()), actor, action, entity_type, entity_id,
         json.dumps(details, separators=(",", ":")), now_iso()),
    )
