"""Data models for configured checks and their results."""

from __future__ import annotations

from pydantic import BaseModel, Field


class Check(BaseModel):
    """A single endpoint to monitor."""

    name: str
    url: str
    timeout: float = 5.0
    expected_status: int = 200


class CheckResult(BaseModel):
    """The outcome of running a :class:`Check`."""

    name: str
    url: str
    up: bool
    status_code: int | None = None
    latency_ms: float | None = None
    checked_at: str
    error: str | None = None


class Config(BaseModel):
    """Loaded application configuration."""

    interval: int = Field(default=60, ge=1)
    checks: list[Check] = Field(default_factory=list)
