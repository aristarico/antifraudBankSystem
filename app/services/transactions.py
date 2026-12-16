"""Transaction ingestion, scoring, and mitigation orchestration."""
import json
from datetime import datetime, timezone
from uuid import uuid4
import sqlite3

from app.audit import now_iso, record
from app.detection.rules import evaluate


class NotFound(Exception):
    pass


class Conflict(Exception):
    pass


def ingest(connection: sqlite3.Connection, payload: dict, actor: str) -> dict:
    duplicate = connection.execute("SELECT * FROM transactions WHERE event_id=?", (payload["event_id"],)).fetchone()
    if duplicate:
        raise Conflict("event_id has already been processed")
    account = connection.execute("SELECT * FROM accounts WHERE id=?", (payload["account_id"],)).fetchone()
    if not account:
        raise NotFound("Account not found")
    if account["status"] != "active":
        raise Conflict("Account is not active")
    card_id = payload.get("card_id")
    if card_id:
        card = connection.execute("SELECT * FROM cards WHERE id=? AND account_id=?", (card_id, payload["account_id"])).fetchone()
        if not card:
            raise NotFound("Card not found for account")
        if card["status"] != "active":
            raise Conflict("Card is not active")
    occurred = payload.get("occurred_at") or datetime.now(timezone.utc)
    if occurred.tzinfo is None:
        occurred = occurred.replace(tzinfo=timezone.utc)
    occurred = occurred.astimezone(timezone.utc)
    outcome = evaluate(connection, payload, occurred)
    transaction_id = str(uuid4())
    received = now_iso()
    state = {"approve": "approved", "review": "held", "decline": "declined"}[outcome["decision"]]
    connection.execute(
        """INSERT INTO transactions(id,event_id,account_id,card_id,amount,currency,channel,merchant_id,
        merchant_category,country,device_id,ip_address,occurred_at,received_at,score,decision,reasons,status)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (transaction_id, payload["event_id"], payload["account_id"], card_id, payload["amount"],
         payload["currency"].upper(), payload["channel"], payload.get("merchant_id"),
         payload.get("merchant_category"), payload["country"].upper(), payload.get("device_id"),
         payload.get("ip_address"), occurred.isoformat(), received, outcome["score"],
         outcome["decision"], json.dumps(outcome["reasons"]), state),
    )
    if outcome["decision"] in ("review", "decline"):
        case_id = str(uuid4())
        priority = "critical" if outcome["decision"] == "decline" else "high"
        connection.execute(
            "INSERT INTO cases(id,transaction_id,account_id,status,priority,created_at,updated_at) VALUES(?,?,?,'open',?,?,?)",
            (case_id, transaction_id, payload["account_id"], priority, received, received),
        )
        record(connection, "system", "case.created", "case", case_id, {"transaction_id": transaction_id, "priority": priority})
    if outcome["mitigation"] == "block_card" and card_id:
        connection.execute("UPDATE cards SET status='blocked' WHERE id=?", (card_id,))
        record(connection, "system", "card.blocked", "card", card_id, {"reason": "high transaction risk", "transaction_id": transaction_id})
    record(connection, actor, "transaction.scored", "transaction", transaction_id,
           {"event_id": payload["event_id"], "score": outcome["score"], "decision": outcome["decision"], "mitigation": outcome["mitigation"]})
    return get_transaction(connection, transaction_id)


def get_transaction(connection: sqlite3.Connection, transaction_id: str) -> dict:
    row = connection.execute("SELECT * FROM transactions WHERE id=?", (transaction_id,)).fetchone()
    if not row:
        raise NotFound("Transaction not found")
    result = dict(row)
    result["reasons"] = json.loads(result["reasons"])
    return result
