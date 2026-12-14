# Veltrix — Data Intelligence & Integration Platform

**Engenharia de software | Back-end Python | Integração Java–Python | Mensageria | CI/CD**

[English version](README.en.md) · [Arquitetura](docs/architecture.md) · [Evidências](docs/evidence.md) · [Histórico](CHANGELOG.md)

[![CI/CD](https://github.com/gabrielppg123/veltrix/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/gabrielppg123/veltrix/actions/workflows/ci-cd.yml)

Veltrix é uma plataforma de integração de sistemas e inteligência de recebíveis, com processamento assíncrono e entrega automatizada de software. O projeto utiliza dados financeiros sintéticos para validação funcional. A plataforma consome a API da Credora (Java/Spring Boot) com acesso de leitura, valida o contrato financeiro e apresenta resultados em um dashboard operacional.

![Dashboard Veltrix — demonstração local, imagem Docker](docs/evidence/dashboard-container.webp)

## Capacidades

- API REST com FastAPI, documentação OpenAPI/Swagger e validação de entrada.
- Integração HTTP autenticada com a Credora; conversão de saldos para centavos inteiros com `Decimal`, sem armazenar dados pessoais de clientes nas tarefas.
- RabbitMQ: exchange direct, mensagens persistentes, publisher confirms, ACK/NACK, retry com TTL, DLQ e tratamento idempotente de reentregas por identificador.
- PostgreSQL com SQLAlchemy Core, transações, bloqueio de linha e migrations Alembic.
- Dashboard Jinja2 com filtros por origem, indicadores de estado e consulta de processamentos.
- Docker com usuário não root e health check HTTP; CI/CD com GitHub Actions e imagem publicada no GHCR por SHA do commit.

## Tecnologias

| Camada | Stack |
|---|---|
| API e integração | Python 3.15.2, FastAPI, Pydantic, HTTPX, Uvicorn |
| Interface | Jinja2, HTML, CSS, JavaScript |
| Mensageria | RabbitMQ 4.2, Pika |
| Persistência | PostgreSQL 17, SQLAlchemy Core, Psycopg 3, Alembic |
| Qualidade | Pytest, Ruff, Gitleaks |
| Entrega | Docker, Docker Compose, GitHub Actions, GHCR |

## Executar localmente (Windows PowerShell)

Pré-requisitos: Python 3.15, Docker Desktop com Compose, Git, portas 5433, 5673, 15673 e 8095 livres. Execute na raiz de uma cópia do repositório.

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
.\.venv\Scripts\python.exe scripts\configurar_local.py
docker compose up -d --wait
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Em duas janelas separadas, na raiz:

```powershell
.\.venv\Scripts\python.exe -m app.worker
```

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8095
```

- Dashboard: http://127.0.0.1:8095/dashboard
- Swagger: http://127.0.0.1:8095/docs
- Health: http://127.0.0.1:8095/health

Para importar da Credora, disponibilize sua API local em `127.0.0.1:8094`, com o usuário de leitura `consulta`. Execute `.\.venv\Scripts\python.exe scripts\configurar_credora.py` e informe a credencial existente apenas no prompt oculto. O adapter da V1 usa loopback fixo: a integração é demonstrada com a API Veltrix executando no host; não se pressupõe que a Credora seja acessível de dentro do container Veltrix. O modo manual funciona sem a Credora.

Exemplo de processamento manual no Swagger (`POST /processamentos`):

```json
{"valores": [10000, 20000, 3050], "falhas_simuladas": 0}
```

Consulte o identificador retornado em `GET /processamentos/{identificador}`. O total esperado é 33050 centavos. Para encerrar, use Ctrl+C nas janelas da API/worker e `docker compose stop`. Preserve o `.env` e os volumes existentes; não use `down -v` para uma parada normal.

## Qualidade e entrega

```powershell
.\.venv\Scripts\python.exe -m ruff check app tests scripts migrations
$pytestTemp = Join-Path $PWD ".venv\pytest-temp-$([guid]::NewGuid())"
.\.venv\Scripts\python.exe -m pytest -v --basetemp "$pytestTemp" -p no:cacheprovider
```

Com a API e o worker locais ativos, `python -m scripts.testar_mensageria` (no ambiente virtual) executa quatro cenários reais; `python -m scripts.testar_credora` verifica a integração local com a Credora disponível. Veja [CI/CD](README-ci-cd.md) para o pipeline remoto. O GHCR usa tags `sha-<commit>`; uma release Git não equivale a uma tag semântica de imagem.

## Resultados de validação

- 23 testes automatizados aprovados localmente após a análise Ruff.
- Quatro cenários reais de mensageria: sucesso, duplicidade, retry e falha terminal/DLQ.
- Integração local: 51 recebíveis fictícios e R$ 75.663,76 consolidados em uma execução integrada.
- [Pipeline bem-sucedido na main](https://github.com/gabrielppg123/veltrix/actions/runs/49300938856), job em 1m57s, com publicação e validação da imagem entregue.

## Escopo técnico e evolução

A V1 utiliza execução local e entrega de imagens versionadas no GHCR. A evolução para implantação permanente inclui autenticação própria da API, outbox transacional e alta disponibilidade. A mensageria não oferece garantia exactly-once. O health check HTTP não verifica todas as dependências. A importação é um snapshot de até 1000 parcelas, não incremental; indicadores contam execuções e a tabela lista até 50 registros por origem, ordenados por UUID, sem coluna temporal. Não somar importações repetidas como se fossem recebíveis únicos. O pipeline remoto não acessa a Credora local; o gatilho de PR ainda requer demonstração separada. Dependências diretas estão fixadas, não há lockfile transitivo completo. **Segurança:** a API ainda não possui autenticação própria; mantenha o acesso restrito ao ambiente local e utilize somente dados sintéticos. Credenciais locais ficam em `.env` excluído do Git e do build; o CI usa credenciais temporárias e o token nativo do workflow. Consulte os [ADRs](docs/adr/) para decisões e limitações históricas.
