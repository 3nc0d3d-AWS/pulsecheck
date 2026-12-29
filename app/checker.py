"""The core health-check logic — deliberately small and fully testable."""

from __future__ import annotations

import time
from datetime import datetime, timezone

import httpx

from .models import Check, CheckResult


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


async def run_check(check: Check, client: httpx.AsyncClient) -> CheckResult:
    """Perform one health check and return a structured result.

    A target is considered *up* only when the request succeeds and the status
    code matches ``check.expected_status``. Any exception (timeout, DNS, refused
    connection, ...) is captured and reported as *down* rather than raised.
    """
    started = time.perf_counter()
    try:
        response = await client.get(check.url, timeout=check.timeout)
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        up = response.status_code == check.expected_status
        return CheckResult(
            name=check.name,
            url=check.url,
            up=up,
            status_code=response.status_code,
            latency_ms=latency_ms,
            checked_at=_now(),
            error=None if up else f"expected {check.expected_status}, got {response.status_code}",
        )
    except Exception as exc:
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        return CheckResult(
            name=check.name,
            url=check.url,
            up=False,
            status_code=None,
            latency_ms=latency_ms,
            checked_at=_now(),
            error=str(exc) or exc.__class__.__name__,
        )
