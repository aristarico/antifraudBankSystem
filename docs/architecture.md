# Architecture

## Request path

The REST API in `app/api/routes.py` validates incoming JSON with Pydantic models from `app/schemas.py`. A shared API key dependency protects the versioned routes. `app/services/transactions.py` performs account and card state checks, deduplicates processor event IDs, asks the detection engine to score an event, persists the result, creates a case when needed, executes the configured mitigation, and records each state-changing action in the audit table.

The rule engine is under `app/detection/`. Its output is an integer score from 0 to 100, a decision, a list of rule reasons, and a mitigation instruction. It is deterministic and explainable. The production integration point for a more advanced model is `evaluate()`; retain a reasoned fallback path and keep model decisions auditable.

## Data flow

```text
Processor / bank event source
          |
          v
   API key protected API
          |
          v
 account + card state checks -----> reject inactive or mismatched records
          |
          v
 recent event context + rules ----> score + reasons
          |
          +---- low risk -----------> approved transaction
          +---- medium risk --------> held transaction + open case
          +---- high risk -----------> declined transaction + case
                                         + optional card block
          |
          v
                  audit event
```

## Main records

- **Customer:** basic identity and contact reference. Keep identity data minimal; production identity verification should live in approved systems.
- **Account:** customer-owned account with an active/frozen state and profile-change marker.
- **Card:** account-linked processor token, last four digits, brand, debit/credit/prepaid type, and active/blocked state. Full PAN and security codes are not accepted.
- **Transaction:** idempotent source event plus evaluated decision, score, reasons, and processing status.
- **Case:** review work item linked to a transaction and account; analysts can assign it, update its state, and append notes.
- **Audit event:** actor, action, entity, timestamp, and small JSON details record.

## Persistence

SQLite is chosen to make local setup simple. `app/db.py` creates tables on application startup. The production migration path should move the schema to versioned migrations and use a managed relational database with encryption, backups, access monitoring, and tested disaster recovery. Do not use a shared SQLite file for horizontally scaled service instances.

## Trust boundaries

The request body is untrusted. An integration should authenticate its source, verify event signatures, enforce size limits and rate limits, constrain accepted IP metadata, and protect event IDs across retries. The example API key only authenticates a single local operator and is not authorization by role. A production service should separate ingestion, analyst review, and account-control permissions.
