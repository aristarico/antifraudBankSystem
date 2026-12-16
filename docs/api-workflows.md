# API workflows

All examples use the local API root `http://127.0.0.1:8000/api/v1`. Send `X-API-Key: local-development-key` with each `/api/v1` request. JSON responses include generated UUIDs that later requests reference.

## Register a customer and account

```http
POST /customers
Content-Type: application/json

{"full_name":"Amina Example","email":"amina@example.test","country":"KE"}
```

Use the returned customer `id` to create an account:

```http
POST /accounts
Content-Type: application/json

{"customer_id":"CUSTOMER_ID","account_type":"checking","currency":"KES"}
```

## Register a tokenized card

```http
POST /cards
Content-Type: application/json

{"account_id":"ACCOUNT_ID","processor_token":"processor-token-reference-123","last4":"4242","brand":"visa","card_type":"debit"}
```

The API response omits the processor token. Do not put PAN, CVV/CVC, or PIN values in this request.

## Submit a transaction

```http
POST /transactions
Content-Type: application/json

{
  "event_id":"processor-event-1001",
  "account_id":"ACCOUNT_ID",
  "card_id":"CARD_ID",
  "amount":1250.00,
  "currency":"KES",
  "channel":"card_present",
  "merchant_id":"merchant-42",
  "merchant_category":"grocery",
  "country":"KE",
  "device_id":"terminal-18",
  "occurred_at":"2026-12-16T10:30:00Z"
}
```

The response includes `score`, `decision`, `reasons`, and `status`. A repeated event ID returns HTTP 409 so that the caller can reconcile its retry. This sample does not return the earlier result for duplicate requests.

## Work a case

Fetch an open queue with `GET /cases?case_status=open`, inspect an item, then assign it:

```http
PATCH /cases/CASE_ID
Content-Type: application/json

{"assigned_to":"analyst@example.test","status":"investigating"}
```

Append a case note with `POST /cases/CASE_ID/notes` and resolve it with a final status through `PATCH /cases/CASE_ID`.
