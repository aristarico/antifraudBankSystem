"""Simple development API-key guard; replace with institutional identity in production."""
import hmac
from fastapi import Header, HTTPException, status
from app.config import SETTINGS


def require_api_key(x_api_key: str | None = Header(default=None)) -> str:
    configured = SETTINGS.api_key
    if not x_api_key or not hmac.compare_digest(x_api_key, configured):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")
    return "api-key-operator"
