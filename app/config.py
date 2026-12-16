"""Environment-backed configuration and fraud rule definitions."""
from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    database_path: str = os.getenv("SENTINEL_DATABASE_PATH", "./sentinelbank.db")
    api_key: str = os.getenv("SENTINEL_API_KEY", "change-this-development-key")
    environment: str = os.getenv("SENTINEL_ENV", "development")


@dataclass(frozen=True)
class Rule:
    code: str
    description: str
    score: int
    enabled: bool = True


SETTINGS = Settings()
RULES = {
    "large_transaction": Rule("large_transaction", "Amount exceeds the high-value review threshold", 35),
    "rapid_spend": Rule("rapid_spend", "Multiple transactions in a short period", 30),
    "new_device": Rule("new_device", "Device has not previously been seen on this account", 20),
    "unusual_country": Rule("unusual_country", "Country has not previously been seen on this account", 25),
    "card_not_present": Rule("card_not_present", "Card-not-present transaction", 8),
    "repeated_declines": Rule("repeated_declines", "Several recent transactions were declined", 25),
    "account_change": Rule("account_change", "Recent account profile change", 20),
}

LARGE_TRANSACTION_AMOUNT = 5_000.00
VELOCITY_WINDOW_MINUTES = 10
VELOCITY_TRANSACTION_LIMIT = 5
DECLINE_THRESHOLD = 70
REVIEW_THRESHOLD = 30
AUTO_BLOCK_CARD_THRESHOLD = 85
