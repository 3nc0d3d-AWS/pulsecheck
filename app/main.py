"""FastAPI application: background poller + JSON API + minimal status page."""

from __future__ import annotations

import asyncio
import html
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from .checker import run_check
from .config import load_config
from .models import CheckResult


class State:
    """In-memory application state (latest result per check)."""

    def __init__(self) -> None:
        self.interval: int = 60
        self.checks: list = []
        self.results: dict[str, CheckResult] = {}


state = State()


async def _run_all(client: httpx.AsyncClient) -> None:
    if not state.checks:
        return
    results = await asyncio.gather(*(run_check(c, client) for c in state.checks))
    for result in results:
        state.results[result.name] = result


async def _poll_loop() -> None:
    async with httpx.AsyncClient() as client:
        while True:
            await _run_all(client)
            await asyncio.sleep(state.interval)


@asynccontextmanager
async def lifespan(app: FastAPI):
    config = load_config()
    state.interval = config.interval
    state.checks = config.checks
    task = asyncio.create_task(_poll_loop()) if state.checks else None
    try:
        yield
    finally:
        if task:
            task.cancel()


app = FastAPI(title="pulsecheck", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness probe for load balancers and orchestrators."""
    return {"status": "ok"}


@app.get("/api/checks")
def list_checks() -> dict[str, list[dict]]:
    """Latest result for every monitored target."""
    return {"checks": [r.model_dump() for r in state.results.values()]}


@app.get("/api/checks/{name}")
def get_check(name: str) -> dict:
    """Latest result for a single target by name."""
    result = state.results.get(name)
    if result is None:
        raise HTTPException(status_code=404, detail=f"unknown check: {name}")
    return result.model_dump()


@app.get("/api/summary")
def summary() -> dict[str, int]:
    """Up / down totals across all targets."""
    total = len(state.results)
    up = sum(1 for r in state.results.values() if r.up)
    return {"total": total, "up": up, "down": total - up}


@app.get("/", response_class=HTMLResponse)
def status_page() -> str:
    """A tiny, dependency-free HTML status page."""
    if not state.results:
        rows = '<tr><td colspan="3">No checks configured yet.</td></tr>'
    else:
        rows = "".join(
            "<tr>"
            f"<td>{'🟢' if r.up else '🔴'} {html.escape(r.name)}</td>"
            f"<td>{r.status_code if r.status_code is not None else '—'}</td>"
            f"<td>{f'{r.latency_ms:.0f} ms' if r.latency_ms is not None else '—'}</td>"
            "</tr>"
            for r in state.results.values()
        )
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>pulsecheck</title>"
        "<style>body{font-family:system-ui,sans-serif;max-width:640px;margin:48px auto;padding:0 16px}"
        "h1{font-size:22px}table{width:100%;border-collapse:collapse}"
        "td{padding:10px 8px;border-bottom:1px solid #eee}</style></head>"
        "<body><h1>pulsecheck</h1><table><thead><tr>"
        "<th align='left'>Service</th><th align='left'>Status</th><th align='left'>Latency</th>"
        f"</tr></thead><tbody>{rows}</tbody></table></body></html>"
    )
