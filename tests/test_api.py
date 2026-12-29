"""API tests using FastAPI's TestClient."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app, state
from app.models import CheckResult


def _seed() -> None:
    state.results.clear()
    state.results["alpha"] = CheckResult(
        name="alpha", url="https://alpha.test", up=True,
        status_code=200, latency_ms=12.3, checked_at="2026-01-01T00:00:00+00:00",
    )
    state.results["beta"] = CheckResult(
        name="beta", url="https://beta.test", up=False,
        status_code=500, latency_ms=40.0, checked_at="2026-01-01T00:00:00+00:00",
        error="expected 200, got 500",
    )


def test_health():
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}


def test_summary_counts():
    _seed()
    with TestClient(app) as client:
        assert client.get("/api/summary").json() == {"total": 2, "up": 1, "down": 1}


def test_list_and_get_checks():
    _seed()
    with TestClient(app) as client:
        checks = client.get("/api/checks").json()["checks"]
        assert len(checks) == 2
        assert client.get("/api/checks/alpha").json()["up"] is True
        assert client.get("/api/checks/missing").status_code == 404


def test_status_page_renders():
    _seed()
    with TestClient(app) as client:
        resp = client.get("/")
        assert resp.status_code == 200
        assert "alpha" in resp.text
        assert "pulsecheck" in resp.text
