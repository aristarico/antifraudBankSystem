"""Rule evaluation against event context and recent account activity."""
from datetime import datetime, timedelta, timezone
import sqlite3
from app.config import (
    AUTO_BLOCK_CARD_THRESHOLD, DECLINE_THRESHOLD, LARGE_TRANSACTION_AMOUNT,
    REVIEW_THRESHOLD, RULES, VELOCITY_TRANSACTION_LIMIT, VELOCITY_WINDOW_MINUTES,
)


def evaluate(connection: sqlite3.Connection, event: dict, occurred_at: datetime) -> dict:
    score = 0
    reasons: list[dict] = []

    def add(code: str) -> None:
        nonlocal score
        rule = RULES[code]
        if rule.enabled:
            score += rule.score
            reasons.append({"code": rule.code, "description": rule.description, "score": rule.score})

    account_id = event["account_id"]
    if event["amount"] >= LARGE_TRANSACTION_AMOUNT:
        add("large_transaction")

    since = (occurred_at - timedelta(minutes=VELOCITY_WINDOW_MINUTES)).isoformat()
    recent = connection.execute(
        "SELECT country,device_id,decision FROM transactions WHERE account_id=? AND occurred_at>=? ORDER BY occurred_at DESC LIMIT 100",
        (account_id, since),
    ).fetchall()
    if len(recent) >= VELOCITY_TRANSACTION_LIMIT - 1:
        add("rapid_spend")
    if recent and event.get("country") and all(row["country"] != event["country"] for row in recent):
        add("unusual_country")
    if event.get("device_id"):
        known = connection.execute(
            "SELECT 1 FROM transactions WHERE account_id=? AND device_id=? LIMIT 1",
            (account_id, event["device_id"]),
        ).fetchone()
        if not known:
            add("new_device")
    if event["channel"] == "card_not_present":
        add("card_not_present")

    declined = connection.execute(
        "SELECT COUNT(*) AS n FROM transactions WHERE account_id=? AND decision='decline' AND occurred_at>=?",
        (account_id, (occurred_at - timedelta(hours=24)).isoformat()),
    ).fetchone()["n"]
    if declined >= 2:
        add("repeated_declines")

    account = connection.execute("SELECT last_profile_change_at FROM accounts WHERE id=?", (account_id,)).fetchone()
    if account and account["last_profile_change_at"]:
        try:
            changed = datetime.fromisoformat(account["last_profile_change_at"])
            if changed.tzinfo is None:
                changed = changed.replace(tzinfo=timezone.utc)
            if occurred_at - changed <= timedelta(hours=24):
                add("account_change")
        except ValueError:
            pass

    score = min(score, 100)
    decision = "decline" if score >= DECLINE_THRESHOLD else "review" if score >= REVIEW_THRESHOLD else "approve"
    mitigation = "none"
    if decision == "review":
        mitigation = "hold_for_review"
    if decision == "decline" and score >= AUTO_BLOCK_CARD_THRESHOLD and event.get("card_id"):
        mitigation = "block_card"
    return {"score": score, "decision": decision, "reasons": reasons, "mitigation": mitigation}
