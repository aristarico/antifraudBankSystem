"""Validated API request and response models."""
from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


def ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class CustomerCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=32)
    country: str = Field(min_length=2, max_length=2)


class AccountCreate(BaseModel):
    customer_id: str
    account_type: Literal["checking", "savings", "business"] = "checking"
    currency: str = Field(default="USD", min_length=3, max_length=3)


class CardCreate(BaseModel):
    account_id: str
    processor_token: str = Field(min_length=8, max_length=256)
    last4: str = Field(pattern=r"^\d{4}$")
    brand: Literal["visa", "mastercard", "amex", "discover", "other"]
    card_type: Literal["debit", "credit", "prepaid"] = "debit"


class TransactionCreate(BaseModel):
    event_id: str = Field(min_length=1, max_length=128)
    account_id: str
    card_id: str | None = None
    amount: float = Field(gt=0, le=10_000_000)
    currency: str = Field(min_length=3, max_length=3)
    channel: Literal["card_present", "card_not_present", "ach", "wire", "online", "atm"]
    merchant_id: str | None = Field(default=None, max_length=128)
    merchant_category: str | None = Field(default=None, max_length=64)
    country: str = Field(min_length=2, max_length=2)
    device_id: str | None = Field(default=None, max_length=256)
    ip_address: str | None = Field(default=None, max_length=64)
    occurred_at: datetime | None = None

    @field_validator("occurred_at")
    @classmethod
    def normalize_time(cls, value: datetime | None) -> datetime | None:
        return ensure_utc(value) if value else None


class CaseUpdate(BaseModel):
    status: Literal["open", "investigating", "confirmed_fraud", "false_positive", "closed"] | None = None
    assigned_to: str | None = Field(default=None, max_length=128)


class CaseNoteCreate(BaseModel):
    author: str = Field(min_length=1, max_length=128)
    note: str = Field(min_length=1, max_length=4000)


class EntityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

