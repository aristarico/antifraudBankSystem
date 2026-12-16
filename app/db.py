"""Small SQLite persistence layer for local development."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.config import SETTINGS


SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS customers (
 id TEXT PRIMARY KEY, full_name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
 phone TEXT, country TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS accounts (
 id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id),
 account_type TEXT NOT NULL, currency TEXT NOT NULL, status TEXT NOT NULL,
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL, last_profile_change_at TEXT
);
CREATE TABLE IF NOT EXISTS cards (
 id TEXT PRIMARY KEY, account_id TEXT NOT NULL REFERENCES accounts(id),
 processor_token TEXT NOT NULL UNIQUE, last4 TEXT NOT NULL, brand TEXT NOT NULL,
 card_type TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS transactions (
 id TEXT PRIMARY KEY, event_id TEXT NOT NULL UNIQUE, account_id TEXT NOT NULL REFERENCES accounts(id),
 card_id TEXT REFERENCES cards(id), amount REAL NOT NULL, currency TEXT NOT NULL,
 channel TEXT NOT NULL, merchant_id TEXT, merchant_category TEXT, country TEXT NOT NULL,
 device_id TEXT, ip_address TEXT, occurred_at TEXT NOT NULL, received_at TEXT NOT NULL,
 score INTEGER NOT NULL, decision TEXT NOT NULL, reasons TEXT NOT NULL, status TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_transactions_account_time ON transactions(account_id, occurred_at);
CREATE TABLE IF NOT EXISTS cases (
 id TEXT PRIMARY KEY, transaction_id TEXT NOT NULL UNIQUE REFERENCES transactions(id),
 account_id TEXT NOT NULL REFERENCES accounts(id), status TEXT NOT NULL,
 priority TEXT NOT NULL, assigned_to TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS case_notes (
 id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(id), author TEXT NOT NULL,
 note TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_events (
 id TEXT PRIMARY KEY, actor TEXT NOT NULL, action TEXT NOT NULL,
 entity_type TEXT NOT NULL, entity_id TEXT NOT NULL, details TEXT NOT NULL, created_at TEXT NOT NULL
);
"""


def connect() -> sqlite3.Connection:
    path = SETTINGS.database_path
    if path != ":memory:":
        Path(path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize() -> None:
    with connect() as connection:
        connection.executescript(SCHEMA)


@contextmanager
def session() -> Iterator[sqlite3.Connection]:
    connection = connect()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
