# Veltrix — Data Intelligence & Integration Platform

**Software engineering | Python back end | Java–Python integration | Messaging | CI/CD**

[Português](README.md) · [Architecture](docs/architecture.md) · [Evidence](docs/evidence.md) · [Changelog](CHANGELOG.md)

[![CI/CD](https://github.com/gabrielppg123/veltrix/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/gabrielppg123/veltrix/actions/workflows/ci-cd.yml)

Veltrix is a system integration and receivables intelligence platform featuring asynchronous processing and automated software delivery. It uses synthetic financial data for functional validation. It reads the Credora Java/Spring Boot API using a read-only account, validates monetary values and exposes processing results in an operations dashboard.

![Veltrix dashboard in a local Docker container](docs/evidence/dashboard-container.webp)

## Technical highlights

- Python 3.15.2, FastAPI, OpenAPI, Uvicorn and HTTPX; REST API and contract validation.
- Integer-cent arithmetic with Decimal-based conversion; no customer personal information is stored in tasks.
- RabbitMQ 4.2 and Pika: direct exchange, persistent messages, publisher confirms, ACK/NACK, TTL-based retries, dead-letter queue and idempotent result handling.
- PostgreSQL 17, SQLAlchemy Core, Psycopg 3 and Alembic: transactions, row locking and migrations.
- Jinja2 templates, HTML, CSS and JavaScript: operational dashboard and source filters.
- Docker, non-root runtime, HTTP health check, Pytest, Ruff, Gitleaks, GitHub Actions and GHCR.

## Local setup (Windows PowerShell)

Requirements: Python 3.15, Docker Desktop with Compose, Git, and available ports 5433, 5673, 15673 and 8095. Run from the repository root.

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
.\.venv\Scripts\python.exe scripts\configurar_local.py
docker compose up -d --wait
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Run the worker and the API in separate terminals:

```powershell
.\.venv\Scripts\python.exe -m app.worker
```

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8095
```

Dashboard: http://127.0.0.1:8095/dashboard. Swagger: http://127.0.0.1:8095/docs. Health: http://127.0.0.1:8095/health.

For Credora integration, run its API on the host at `127.0.0.1:8094` and use the existing read-only account `consulta`. Run `.\.venv\Scripts\python.exe scripts\configurar_credora.py` and enter its existing password at the hidden prompt. The adapter uses a fixed loopback address: this integration is demonstrated with the Veltrix API running on the host, not from inside its container. Manual processing does not require Credora. Stop the API and worker with Ctrl+C and the infrastructure with `docker compose stop`; preserve existing `.env` and volumes.

## Verification

```powershell
.\.venv\Scripts\python.exe -m ruff check app tests scripts migrations
$pytestTemp = Join-Path $PWD ".venv\pytest-temp-$([guid]::NewGuid())"
.\.venv\Scripts\python.exe -m pytest -v --basetemp "$pytestTemp" -p no:cacheprovider
```

With the local API and worker running, use `python -m scripts.testar_mensageria` from the virtual environment to exercise real messaging, and `python -m scripts.testar_credora` with Credora available to exercise local integration.

Validation results: 23 passing local automated tests, four real messaging scenarios, 51 synthetic receivables totaling BRL 75,663.76 in a local integration run, and a [successful main-branch CI/CD job](https://github.com/gabrielppg123/veltrix/actions/runs/49300938856) in 1m57s, including publishing and pulling the delivered image. The GHCR image uses a commit SHA tag. See [CI/CD notes](README-ci-cd.md).

## Technical scope and evolution

V1 targets local execution and delivery of versioned images through GHCR. Evolution toward permanent deployment includes API authentication, a transactional outbox and high availability. Messaging does not provide an exactly-once guarantee. HTTP health is a liveness check, not a full dependency check. Import snapshots contain up to 1,000 installments; the dashboard counts executions rather than unique receivables and lists up to 50 records per source ordered by UUID, not timestamp. The remote runner does not access local Credora; pull-request execution still needs separate validation. Direct dependencies are pinned, but there is no full transitive lockfile. **Security:** the API does not yet implement its own authentication; restrict access to the local environment and use synthetic data only. Local credentials are excluded from Git and Docker build context; CI credentials are ephemeral. Architectural decisions are recorded in [ADRs](docs/adr/).
