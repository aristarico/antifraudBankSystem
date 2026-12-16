"""SentinelBank FastAPI application."""
from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.api.routes import router
from app.db import initialize


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize()
    yield


app = FastAPI(
    title="SentinelBank Fraud Monitoring API",
    version="0.1.0",
    description="Explainable account and tokenized card transaction monitoring starter system.",
    lifespan=lifespan,
)
app.include_router(router)


@app.get("/health", tags=["operations"])
def health():
    return {"status": "ok", "service": "sentinelbank", "version": app.version}
