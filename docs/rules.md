# Detection rules and decisions

Rules are configured in `app/config.py`. Each triggered rule adds points to the risk score, and the combined score is capped at 100. The transaction response returns the rule codes and point contributions so analysts can understand the decision.

| Rule | Default points | Trigger |
|---|---:|---|
| `large_transaction` | 35 | Amount is at or above 5,000 (in the event currency; currency conversion is not implemented) |
| `rapid_spend` | 30 | At least four earlier transactions for this account occurred within the preceding ten minutes |
| `new_device` | 20 | Device ID has not previously appeared on the account |
| `unusual_country` | 25 | Recent activity exists, but none of the recent transactions used this event's country |
| `card_not_present` | 8 | Channel is `card_not_present` |
| `repeated_declines` | 25 | At least two earlier declined transactions exist in the preceding 24 hours |
| `account_change` | 20 | An account profile change was marked within the preceding 24 hours |
| `amount_spike` | 20 | At least five earlier transactions in the same currency exist and the event is at least four times their average amount |
| `new_merchant` | 10 | Merchant ID has never appeared on the account |
| `new_ip` | 15 | IP address has never appeared on the account |
| `high_velocity_value` | 25 | This transaction and same-currency transactions in the preceding velocity window total at least 3,000 |
| `night_activity` | 8 | Event time is between 00:00 and 04:59 UTC |

The default cutoffs are configured as `REVIEW_THRESHOLD=30`, `DECLINE_THRESHOLD=70`, and `AUTO_BLOCK_CARD_THRESHOLD=85`. All new signals are enabled by default and have fixed illustrative settings in `app/config.py`; transaction amounts are compared only within the same currency. Times for the overnight signal are evaluated in UTC because event timestamps are normalized before scoring.

| Score | Decision | Transaction status | System action |
|---:|---|---|---|
| 0–29 | approve | `approved` | Record transaction and audit event |
| 30–69 | review | `held` | Create open high-priority case |
| 70–100 | decline | `declined` | Create open critical case |

When a declined transaction scores at least 85 and includes a registered card, the local card record is blocked. This only changes SentinelBank's local state; it does not contact a card processor. The integration must send and reconcile a corresponding processor control command.

## Calibration guidance

These values are illustrative. They must be calibrated on institution-specific, labeled data and reviewed across customer segments and transaction channels. Track alert rate, confirmed-fraud yield, false-positive rate, time-to-review, customer impact, and rule overlap. Version changes, document approvals, run shadow evaluations, roll back safely, and monitor for drift. A score is a prioritization aid, not a fraud finding.

## Current limits

The example uses a single high-value threshold without currency conversion, account-level history rather than linked identity graphs, and exact device/country matches. It does not perform sanctions screening, money-laundering detection, account takeover biometrics, merchant reputation lookup, IP intelligence enrichment, or machine-learning inference. Add controls based on the institution's threat model and legal obligations.
