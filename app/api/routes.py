"""Versioned REST API for fraud monitoring operations."""
import json
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.audit import now_iso, record
from app.db import session
from app.schemas import AccountCreate, CardCreate, CaseNoteCreate, CaseUpdate, CustomerCreate, TransactionCreate
from app.security import require_api_key
from app.services.transactions import Conflict, NotFound, get_transaction, ingest

router = APIRouter(prefix="/api/v1", dependencies=[Depends(require_api_key)])


def row_dict(row):
    return dict(row) if row else None


def missing(message: str):
    raise HTTPException(status_code=404, detail=message)


@router.post("/customers", status_code=status.HTTP_201_CREATED)
def create_customer(payload: CustomerCreate):
    customer_id, now = str(uuid4()), now_iso()
    try:
        with session() as db:
            db.execute("INSERT INTO customers(id,full_name,email,phone,country,created_at) VALUES(?,?,?,?,?,?)",
                       (customer_id, payload.full_name, str(payload.email).lower(), payload.phone,
                        payload.country.upper(), now))
            record(db, "api-key-operator", "customer.created", "customer", customer_id, {})
            return row_dict(db.execute("SELECT * FROM customers WHERE id=?", (customer_id,)).fetchone())
    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise HTTPException(409, "A customer with this email already exists") from exc
        raise


@router.get("/customers")
def list_customers(limit: int = Query(default=100, ge=1, le=500), offset: int = Query(default=0, ge=0)):
    with session() as db:
        return [row_dict(r) for r in db.execute("SELECT * FROM customers ORDER BY created_at DESC LIMIT ? OFFSET ?", (limit, offset))]


@router.get("/customers/{customer_id}")
def get_customer(customer_id: str):
    with session() as db:
        row = db.execute("SELECT * FROM customers WHERE id=?", (customer_id,)).fetchone()
        return row_dict(row) or missing("Customer not found")


@router.post("/accounts", status_code=status.HTTP_201_CREATED)
def create_account(payload: AccountCreate):
    account_id, now = str(uuid4()), now_iso()
    with session() as db:
        if not db.execute("SELECT 1 FROM customers WHERE id=?", (payload.customer_id,)).fetchone():
            missing("Customer not found")
        db.execute("INSERT INTO accounts(id,customer_id,account_type,currency,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                   (account_id, payload.customer_id, payload.account_type, payload.currency.upper(), "active", now, now))
        record(db, "api-key-operator", "account.created", "account", account_id, {})
        return row_dict(db.execute("SELECT * FROM accounts WHERE id=?", (account_id,)).fetchone())


@router.get("/accounts")
def list_accounts(limit: int = Query(default=100, ge=1, le=500), offset: int = Query(default=0, ge=0)):
    with session() as db:
        return [row_dict(r) for r in db.execute("SELECT * FROM accounts ORDER BY created_at DESC LIMIT ? OFFSET ?", (limit, offset))]


@router.get("/accounts/{account_id}")
def get_account(account_id: str):
    with session() as db:
        row = db.execute("SELECT * FROM accounts WHERE id=?", (account_id,)).fetchone()
        return row_dict(row) or missing("Account not found")


def change_account_status(account_id: str, state: str):
    with session() as db:
        row = db.execute("SELECT * FROM accounts WHERE id=?", (account_id,)).fetchone()
        if not row:
            missing("Account not found")
        now = now_iso()
        db.execute("UPDATE accounts SET status=?,updated_at=? WHERE id=?", (state, now, account_id))
        record(db, "api-key-operator", f"account.{state}", "account", account_id, {})
        return row_dict(db.execute("SELECT * FROM accounts WHERE id=?", (account_id,)).fetchone())


@router.post("/accounts/{account_id}/freeze")
def freeze_account(account_id: str):
    return change_account_status(account_id, "frozen")


@router.post("/accounts/{account_id}/unfreeze")
def unfreeze_account(account_id: str):
    return change_account_status(account_id, "active")


@router.post("/accounts/{account_id}/profile-change")
def record_profile_change(account_id: str, reason: str = Query(min_length=3, max_length=256)):
    with session() as db:
        if not db.execute("SELECT 1 FROM accounts WHERE id=?", (account_id,)).fetchone():
            missing("Account not found")
        now = now_iso()
        db.execute("UPDATE accounts SET last_profile_change_at=?,updated_at=? WHERE id=?", (now, now, account_id))
        record(db, "api-key-operator", "account.profile_changed", "account", account_id, {"reason": reason})
        return {"account_id": account_id, "last_profile_change_at": now}


@router.post("/cards", status_code=status.HTTP_201_CREATED)
def create_card(payload: CardCreate):
    card_id, now = str(uuid4()), now_iso()
    with session() as db:
        account = db.execute("SELECT status FROM accounts WHERE id=?", (payload.account_id,)).fetchone()
        if not account:
            missing("Account not found")
        if account["status"] != "active":
            raise HTTPException(409, "Cannot add card to an inactive account")
        try:
            db.execute("INSERT INTO cards(id,account_id,processor_token,last4,brand,card_type,status,created_at) VALUES(?,?,?,?,?,?,?,?)",
                       (card_id, payload.account_id, payload.processor_token, payload.last4, payload.brand,
                        payload.card_type, "active", now))
        except Exception as exc:
            if "UNIQUE constraint failed" in str(exc):
                raise HTTPException(409, "Processor token is already registered") from exc
            raise
        record(db, "api-key-operator", "card.created", "card", card_id, {"last4": payload.last4})
        row = row_dict(db.execute("SELECT * FROM cards WHERE id=?", (card_id,)).fetchone())
        row.pop("processor_token", None)
        return row


@router.get("/cards")
def list_cards(account_id: str | None = None, limit: int = Query(default=100, ge=1, le=500)):
    with session() as db:
        if account_id:
            rows = db.execute("SELECT * FROM cards WHERE account_id=? ORDER BY created_at DESC LIMIT ?", (account_id, limit))
        else:
            rows = db.execute("SELECT * FROM cards ORDER BY created_at DESC LIMIT ?", (limit,))
        result = [row_dict(r) for r in rows]
        for item in result:
            item.pop("processor_token", None)
        return result


def change_card_status(card_id: str, state: str):
    with session() as db:
        if not db.execute("SELECT 1 FROM cards WHERE id=?", (card_id,)).fetchone():
            missing("Card not found")
        db.execute("UPDATE cards SET status=? WHERE id=?", (state, card_id))
        record(db, "api-key-operator", f"card.{state}", "card", card_id, {})
        result = row_dict(db.execute("SELECT * FROM cards WHERE id=?", (card_id,)).fetchone())
        result.pop("processor_token", None)
        return result


@router.post("/cards/{card_id}/block")
def block_card(card_id: str):
    return change_card_status(card_id, "blocked")


@router.post("/cards/{card_id}/unblock")
def unblock_card(card_id: str):
    return change_card_status(card_id, "active")


@router.post("/transactions", status_code=status.HTTP_201_CREATED)
def create_transaction(payload: TransactionCreate):
    try:
        with session() as db:
            return ingest(db, payload.model_dump(), "api-key-operator")
    except NotFound as exc:
        raise HTTPException(404, str(exc)) from exc
    except Conflict as exc:
        raise HTTPException(409, str(exc)) from exc


@router.get("/transactions")
def list_transactions(account_id: str | None = None, decision: str | None = None,
                      limit: int = Query(default=100, ge=1, le=500), offset: int = Query(default=0, ge=0)):
    clauses, args = [], []
    if account_id:
        clauses.append("account_id=?")
        args.append(account_id)
    if decision:
        if decision not in {"approve", "review", "decline"}:
            raise HTTPException(400, "decision must be approve, review, or decline")
        clauses.append("decision=?")
        args.append(decision)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    with session() as db:
        rows = db.execute(f"SELECT * FROM transactions{where} ORDER BY occurred_at DESC LIMIT ? OFFSET ?", (*args, limit, offset))
        return [{**row_dict(r), "reasons": json.loads(r["reasons"])} for r in rows]


@router.get("/transactions/{transaction_id}")
def retrieve_transaction(transaction_id: str):
    with session() as db:
        try:
            return get_transaction(db, transaction_id)
        except NotFound as exc:
            raise HTTPException(404, str(exc)) from exc


@router.get("/cases")
def list_cases(case_status: str | None = None, limit: int = Query(default=100, ge=1, le=500), offset: int = Query(default=0, ge=0)):
    with session() as db:
        if case_status:
            rows = db.execute("SELECT * FROM cases WHERE status=? ORDER BY created_at DESC LIMIT ? OFFSET ?", (case_status, limit, offset))
        else:
            rows = db.execute("SELECT * FROM cases ORDER BY created_at DESC LIMIT ? OFFSET ?", (limit, offset))
        return [row_dict(r) for r in rows]


@router.get("/cases/{case_id}")
def get_case(case_id: str):
    with session() as db:
        case = db.execute("SELECT * FROM cases WHERE id=?", (case_id,)).fetchone()
        if not case:
            missing("Case not found")
        result = row_dict(case)
        result["transaction"] = get_transaction(db, result["transaction_id"])
        result["notes"] = [row_dict(r) for r in db.execute("SELECT * FROM case_notes WHERE case_id=? ORDER BY created_at", (case_id,))]
        return result


@router.patch("/cases/{case_id}")
def update_case(case_id: str, payload: CaseUpdate):
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(400, "At least one field is required")
    with session() as db:
        if not db.execute("SELECT 1 FROM cases WHERE id=?", (case_id,)).fetchone():
            missing("Case not found")
        assignments = [f"{key}=?" for key in changes]
        values = list(changes.values())
        assignments.append("updated_at=?")
        values.extend([now_iso(), case_id])
        db.execute(f"UPDATE cases SET {', '.join(assignments)} WHERE id=?", values)
        record(db, "api-key-operator", "case.updated", "case", case_id, changes)
        return row_dict(db.execute("SELECT * FROM cases WHERE id=?", (case_id,)).fetchone())


@router.post("/cases/{case_id}/notes", status_code=status.HTTP_201_CREATED)
def add_case_note(case_id: str, payload: CaseNoteCreate):
    with session() as db:
        if not db.execute("SELECT 1 FROM cases WHERE id=?", (case_id,)).fetchone():
            missing("Case not found")
        note_id, now = str(uuid4()), now_iso()
        db.execute("INSERT INTO case_notes(id,case_id,author,note,created_at) VALUES(?,?,?,?,?)",
                   (note_id, case_id, payload.author, payload.note, now))
        record(db, payload.author, "case.note_added", "case", case_id, {"note_id": note_id})
        return row_dict(db.execute("SELECT * FROM case_notes WHERE id=?", (note_id,)).fetchone())


@router.get("/audit")
def list_audit(entity_type: str | None = None, entity_id: str | None = None,
               limit: int = Query(default=100, ge=1, le=500), offset: int = Query(default=0, ge=0)):
    clauses, args = [], []
    if entity_type:
        clauses.append("entity_type=?")
        args.append(entity_type)
    if entity_id:
        clauses.append("entity_id=?")
        args.append(entity_id)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    with session() as db:
        rows = db.execute(f"SELECT * FROM audit_events{where} ORDER BY created_at DESC LIMIT ? OFFSET ?", (*args, limit, offset))
        return [{**row_dict(r), "details": json.loads(r["details"])} for r in rows]
