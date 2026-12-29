"""Load monitoring configuration from a YAML file."""

from __future__ import annotations

import os
from pathlib import Path

import yaml

from .models import Check, Config

DEFAULT_PATH = "checks.yaml"
DEFAULT_INTERVAL = 60


def load_config(path: str | None = None) -> Config:
    """Read checks and interval from a YAML file.

    Returns an empty config (no checks) if the file does not exist, so the
    service can start cleanly before any targets are configured.
    """
    path = path or os.environ.get("PULSECHECK_CONFIG", DEFAULT_PATH)
    file = Path(path)
    if not file.exists():
        return Config(interval=DEFAULT_INTERVAL, checks=[])

    data = yaml.safe_load(file.read_text()) or {}
    checks = [
        Check(
            name=item["name"],
            url=item["url"],
            timeout=float(item.get("timeout", 5.0)),
            expected_status=int(item.get("expected_status", 200)),
        )
        for item in data.get("checks", [])
    ]
    return Config(interval=int(data.get("interval", DEFAULT_INTERVAL)), checks=checks)
