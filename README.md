# SentinelBank fraud monitoring system

SentinelBank is a runnable Python starter system for monitoring customer accounts, payment cards, and financial transactions. It combines configurable rules, risk scoring, case management, mitigation actions, and an audit trail behind a REST API.

This is a development reference implementation, not a production banking control. No ruleset catches all fraud. Before production use, have your security, compliance, legal, payments, and operations teams validate controls, threat models, access management, retention, availability, and regulatory obligations. The included SQLite database and API key authentication are for local development only.

## Safety and scope

- Never submit full card numbers, CVV/CVC, PINs, passwords, or online banking credentials. This system stores only a processor-issued card token and last four digits.
- Use a PCI-compliant payment processor/token vault for card data. SentinelBank should receive tokenized events.
- Risk scores are explainable rule scores, not proof of fraud. A human review path is included.
- Mitigation is deliberately limited to placing a transaction on hold, freezing an account, or blocking a card. Integrate those commands with an authoritative core banking/card processor only after approval and reconciliation controls are in place.

## Features

- Customer, account, and tokenized card registry
- Transaction event ingestion with idempotency keys
- Rules for large value, rapid spending, new device, unusual geography, first-seen merchant/IP, amount spikes, overnight activity, card-not-present activity, and repeated declines
- Weighted risk score and decision thresholds (`approve`, `review`, `decline`)
- Automatic review case creation and configurable high-risk mitigation
- Case queue, assignment, status updates, and analyst notes
- Account/card status controls and full audit event log
- OpenAPI documentation and health endpoint

## Run locally

Requires Python 3.11 or newer.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
$env:SENTINEL_API_KEY = "local-development-key"
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`. Include the API key as `X-API-Key` for protected routes. The default local database is `sentinelbank.db`; set `SENTINEL_DATABASE_PATH` to change it.

## Quick-start flow

1. Create a customer at `POST /api/v1/customers`.
2. Create an account at `POST /api/v1/accounts` using the returned customer ID.
3. Register a tokenized card at `POST /api/v1/cards` (optional).
4. Submit events to `POST /api/v1/transactions` with unique `event_id` values.
5. Inspect `GET /api/v1/cases` and `GET /api/v1/audit`.

Example transaction:

```json
{
  "event_id": "processor-event-1001",
  "account_id": "ACCOUNT_ID",
  "card_id": "CARD_ID",
  "amount": 1250.00,
  "currency": "USD",
  "channel": "card_present",
  "merchant_id": "merchant-42",
  "merchant_category": "grocery",
  "country": "US",
  "device_id": "trusted-device-8",
  "ip_address": "203.0.113.10",
  "occurred_at": "2026-12-16T10:30:00Z"
}
```

## API overview

All API routes are versioned under `/api/v1`. Protected routes require `X-API-Key`.

| Area | Routes |
|---|---|
| Customers | `POST/GET /customers`, `GET /customers/{id}` |
| Accounts | `POST/GET /accounts`, `GET /accounts/{id}`, `POST /accounts/{id}/freeze`, `POST /accounts/{id}/unfreeze` |
| Cards | `POST/GET /cards`, `POST /cards/{id}/block`, `POST /cards/{id}/unblock` |
| Transactions | `POST /transactions`, `GET /transactions`, `GET /transactions/{id}` |
| Cases | `GET /cases`, `GET /cases/{id}`, `PATCH /cases/{id}`, `POST /cases/{id}/notes` |
| Audit | `GET /audit` |

See `/docs` for exact request and response schemas.

## Detection and mitigation flow

For every transaction, SentinelBank verifies the account/card state, evaluates enabled rules against recent transaction history, produces a score and reason list, stores the decision, and writes an audit event. High-scoring events are held for review; events above the configured decline threshold are declined and may trigger a card block when the corresponding rule is enabled. Rules and thresholds are in `app/config.py` and should be calibrated to the institution's data and false-positive tolerance.

## Production work still required

- Replace the local API key with OIDC or mTLS, per-user roles, key rotation, and secret storage.
- Replace SQLite with a highly available database, migrations, encrypted backups, and tested recovery.
- Add signed event verification, replay protection across services, queues, retries, and reconciliation with payment processors.
- Establish rule governance, monitoring, drift analysis, alert SLAs, analyst controls, and customer appeal paths.
- Obtain jurisdiction-specific compliance and privacy reviews; define retention and deletion policies.
- Add load, security, failover, and integration testing before handling live money.
