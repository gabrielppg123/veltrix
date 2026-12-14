# Veltrix 0.3.0 — Integração Credora / PostgreSQL

Atualização sobre 0.2.0. Preserve `.git`, `.venv`, `.env`, SQLite anterior e volumes. Não use `docker compose down -v`.

1. Confira que a fila principal e a de retry não contêm mensagens pendentes ou sem ACK antes de parar API e worker antigos. A DLQ anterior pode permanecer: contém IDs do SQLite antigo e não deve ser reenviada ao novo banco.
2. Extraia os arquivos sobre o projeto. Instale `python -m pip install -r requirements-dev.txt` no ambiente virtual.
3. Execute `python -m pytest -v` (19 testes esperados; usam SQLite isolado e mocks, não PostgreSQL ou RabbitMQ reais).
4. Execute `python scripts/configurar_local.py` para acrescentar credenciais PostgreSQL ao `.env`, preservando as do RabbitMQ. `docker compose up -d --wait` inicia PostgreSQL e RabbitMQ. Porta PostgreSQL local 5433; confirme disponibilidade.
5. Execute `python -m alembic upgrade head` e `python -m alembic current`.
6. Confirme Credora disponível localmente em 8094 (Compose ou port-forward Kubernetes), com usuário de leitura `consulta`. Execute `python scripts/configurar_credora.py` e informe a senha existente, sem compartilhar o valor. Não exponha nenhuma das APIs externamente.
7. Em janelas separadas, inicie `python -m app.worker` e `python -m uvicorn app.main:app --host 127.0.0.1 --port 8095 --reload`.
8. Execute `python -m scripts.testar_mensageria` para regressão e `python -m scripts.testar_credora` para integração real. O teste compara duas leituras da Credora: não altere a base fonte durante sua execução.

As dependências diretas foram fixadas; o lockfile completo será tratado na fase de CI/CD. A integração local utiliza HTTP Basic sobre loopback e dados sintéticos. Os resultados anteriores em SQLite não são migrados. Veja ADR 0002 para limitações.
