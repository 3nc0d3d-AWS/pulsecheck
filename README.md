# pulsecheck

[![CI](https://github.com/3nc0d3d-AWS/pulsecheck/actions/workflows/ci.yml/badge.svg)](https://github.com/3nc0d3d-AWS/pulsecheck/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

A lightweight, self-hosted **service health monitor** — point it at a list of HTTP endpoints and it continuously checks whether they're up, how fast they respond, and exposes the results as a clean JSON API and a minimal status page.

Small, dependency-light, and container-ready. Built as much to be *useful* as to demonstrate a complete **CI/CD pipeline**: every push is linted, tested on two Python versions, and — on `main` — built into a Docker image and published to the GitHub Container Registry, automatically.

---

## Why it exists

Most uptime monitors are either heavyweight SaaS products or sprawling self-hosted stacks. `pulsecheck` is the opposite: a single small service you can drop on any box or into any cluster, configure with one YAML file, and scrape from your own dashboards. It's the kind of tool you reach for when you just need to know *"is it up, and is it slow?"* without standing up Prometheus.

## Features

- **Async health checks** — all targets polled concurrently with `httpx`, so 50 endpoints cost about the same as one.
- **Latency tracking** — every check records response time in milliseconds.
- **Config as data** — define targets in a single `checks.yaml`; no code changes to add a service.
- **Clean JSON API** — `/api/checks`, `/api/summary`, and per-check endpoints for your own dashboards.
- **Minimal status page** — a zero-dependency HTML view at `/`.
- **Container-native** — multi-arch-friendly Dockerfile, runs as a non-root user, ships with a built-in `HEALTHCHECK`.

## Architecture

```
            ┌─────────────────────────────────────────┐
            │                 FastAPI                   │
            │                                           │
  checks.yaml ──▶ config ──▶  background poller (async) │
            │                    │                      │
            │                    ▼                      │
            │              in-memory results            │
            │                    │                      │
            │     /api/checks  /api/summary  /  /health │
            └─────────────────────────────────────────┘
```

A background task polls every configured target on an interval, stores the latest `CheckResult` for each in memory, and the API serves those results. Stateless and cheap — restart it any time.

## Quickstart

### Local

```bash
make install          # install runtime + dev dependencies
cp checks.example.yaml checks.yaml
make run              # http://localhost:8000
```

### Docker

```bash
docker build -t pulsecheck .
docker run -p 8000:8000 -v "$PWD/checks.yaml:/app/checks.yaml" pulsecheck
```

### Or pull the published image

```bash
docker run -p 8000:8000 ghcr.io/3nc0d3d-aws/pulsecheck:latest
```

## API

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Minimal HTML status page |
| `GET` | `/health` | Liveness probe (`{"status":"ok"}`) |
| `GET` | `/api/checks` | Latest result for every monitored target |
| `GET` | `/api/checks/{name}` | Latest result for one target |
| `GET` | `/api/summary` | Totals: how many up / down |

Example:

```bash
curl localhost:8000/api/summary
# {"total": 3, "up": 3, "down": 0}
```

## Configuration

```yaml
# checks.yaml
interval: 60          # seconds between poll cycles
checks:
  - name: example-site
    url: https://example.com
    expected_status: 200
    timeout: 5
  - name: github-api
    url: https://api.github.com
    expected_status: 200
```

## How the CI/CD pipeline works

Defined in [`.github/workflows/ci.yml`](.github/workflows/ci.yml). On every push and pull request:

1. **Lint** — `ruff` enforces style and catches errors.
2. **Test** — `pytest` runs the suite on Python **3.11 and 3.12** in parallel (matrix build).
3. **Build & publish** — on `main` only, the Docker image is built and pushed to `ghcr.io` using the repository's own `GITHUB_TOKEN` (no secrets to manage).

The badge at the top of this file reflects the live status of that pipeline.

## Tech

Python 3.12 · FastAPI · httpx · Pydantic v2 · pytest · ruff · Docker · GitHub Actions

## Roadmap

- [ ] Persist history (SQLite) for uptime percentages over time
- [ ] Webhook / email alerting on state change
- [ ] Prometheus `/metrics` endpoint
- [ ] Per-check expected-body matching

## License

MIT © JC McGhee
