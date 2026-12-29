"""Unit tests for the health-check logic (no real network calls)."""

from __future__ import annotations

import httpx

from app.checker import run_check
from app.models import Check


async def _check_with_handler(check: Check, handler) -> object:
    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        return await run_check(check, client)


async def test_up_when_status_matches():
    result = await _check_with_handler(
        Check(name="ok", url="https://ok.test"),
        lambda request: httpx.Response(200, text="fine"),
    )
    assert result.up is True
    assert result.status_code == 200
    assert result.latency_ms is not None
    assert result.error is None


async def test_down_on_unexpected_status():
    result = await _check_with_handler(
        Check(name="bad", url="https://bad.test"),
        lambda request: httpx.Response(503),
    )
    assert result.up is False
    assert result.status_code == 503
    assert "expected 200" in result.error


async def test_custom_expected_status():
    result = await _check_with_handler(
        Check(name="teapot", url="https://teapot.test", expected_status=418),
        lambda request: httpx.Response(418),
    )
    assert result.up is True


async def test_down_on_transport_error():
    def boom(request):
        raise httpx.ConnectError("connection refused")

    result = await _check_with_handler(Check(name="dead", url="https://dead.test"), boom)
    assert result.up is False
    assert result.status_code is None
    assert "connection refused" in result.error
