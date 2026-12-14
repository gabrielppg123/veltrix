# Changelog

## 1.0.0

- Consolidação do escopo V1, README bilíngue, arquitetura e evidências.
- Atualização da versão da API, do rodapé e da expectativa do teste de contrato.

## 0.5.0 — CI/CD

- Dockerfile, usuário não root, health check e contexto de build restrito.
- Ruff e GitHub Actions com Gitleaks, Pytest, build e smoke tests.
- Entrega no GHCR por SHA e validação após download.
- Execução main comprovada no commit `019de6d`.

## 0.4.0 — Dashboard

- Jinja2, filtros, indicadores e importação pela interface.
- 23 testes automatizados. Commit `8365a91`.

## 0.3.0 — Persistência e integração

- PostgreSQL, SQLAlchemy, Psycopg e Alembic.
- Integração Credora em perfil de leitura. Commit `6f6911d`.

## 0.2.0 — Mensageria

- RabbitMQ, publisher confirms, ACK/NACK, retry com TTL, DLQ e idempotência.
- Commit `cdada67`.

## 0.1.0 — API inicial

- FastAPI, OpenAPI e Pytest.
