# Local operations and response guide

## Start the service

Create and activate a virtual environment, install the project, set a local API key, and run Uvicorn:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
$env:SENTINEL_API_KEY = "local-development-key"
uvicorn app.main:app --reload
```

Use `GET /health` for a process-level health check. `/docs` and `/openapi.json` expose the API specification. A protected route requires the `X-API-Key` header.

## Review a suspicious event

1. Open `GET /api/v1/cases?case_status=open` and prioritize critical cases.
2. Inspect `GET /api/v1/cases/{case_id}` for the transaction and rule explanations.
3. Add a concise note with `POST /api/v1/cases/{case_id}/notes`.
4. Assign the case and move it to `investigating` with `PATCH /api/v1/cases/{case_id}`.
5. Follow institution policy before freezing an account or blocking a card using the corresponding endpoint.
6. Record the resolution as `confirmed_fraud`, `false_positive`, or `closed`; check related audit entries.

## Incident handling

If an integration is sending duplicate events, pause or rate-limit the source and inspect repeated `event_id` conflicts. If decisions appear wrong, preserve the event, rule reasons, configuration version, and audit trail; route impacted cases to manual review while rules are reviewed. If a token or API key is exposed, rotate it at the source and review access logs. This starter project has no built-in key rotation, alert delivery, or external audit export.

## Before a live deployment

- Use a production identity provider or mutually authenticated service identity, role based access, short-lived credentials, and secret management.
- Terminate TLS at a controlled ingress; add rate limits, request size limits, network policy, and security monitoring.
- Use a managed database with migrations, encryption, backups, retention/deletion controls, and tested recovery.
- Send audit and security events to tamper-resistant monitoring; this local audit table is not tamper proof.
- Integrate processor holds and blocks with idempotent commands and reconciliation; handle timeouts and reversals explicitly.
- Define service-level objectives and alert delivery, case queues, escalation coverage, and customer support procedures.
- Complete privacy, payment security, accessibility, and jurisdiction-specific compliance reviews.
