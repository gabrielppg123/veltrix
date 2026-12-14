# Arquitetura / Architecture

## Execução local / Local runtime

```mermaid
flowchart LR
    U[Browser / Swagger] --> A[FastAPI + Jinja2]
    A -->|HTTP Basic: leitura| C[Credora / Java Spring Boot]
    C -->|Saldos validados e convertidos| A
    A -->|Cria tarefa / consulta| P[(PostgreSQL 17)]
    A -->|ID + tentativa / publisher confirm| E[RabbitMQ direct exchange]
    E --> Q[Fila principal]
    Q --> W[Worker Python]
    W -->|Transação e bloqueio de linha| P
    W -->|ACK ou NACK| Q
    W -->|Publicação confirmada de retry| E
    E --> R[Fila retry / TTL 3s]
    R -->|Dead-letter para nova tentativa| E
    Q -->|NACK sem requeue| D[DLQ via exchange]
```

A API persiste a solicitação antes de publicar seu identificador. O worker valida a mensagem, processa a tarefa com bloqueio de linha e confirma somente após persistência; na falha simulada recuperável, publica o retry antes do ACK. Reentregas de uma tarefa concluída não recalculam o resultado. Não há atomicidade entre a gravação e publicação (outbox pendente) nem garantia de exactly-once. SQLite é usado em testes isolados; migrations são aplicadas explicitamente ao PostgreSQL.

The API persists a request before publishing its ID. The worker validates the message, processes it in a database transaction and acknowledges after persistence; retries are published before acknowledgement. Completed tasks are not recomputed on redelivery. Database writes and broker publication are not atomic. SQLite is used in isolated tests; PostgreSQL migrations are applied explicitly.

## Entrega / Delivery

```mermaid
flowchart TD
    G[Push main / PR / manual] --> V[Gitleaks + Ruff + Pytest]
    V --> B[Docker build]
    B --> S[Ephemeral PostgreSQL + RabbitMQ smoke]
    S --> M{Non-PR on main?}
    M -->|Yes| P[Push SHA-tagged image to GHCR]
    P --> L[Pull and verify image ID]
    L --> R[Repeat integrated smoke test]
    M -->|No| F[CI only]
```

O runner usa credenciais aleatórias temporárias e `GITHUB_TOKEN` para a entrega. A imagem executa como usuário `veltrix`. O smoke testa migrations, dashboard, health e mensageria, mas não a Credora local. A execução do runner é temporária; a imagem versionada permanece disponível no GHCR.

See [CI/CD notes](../README-ci-cd.md) and [ADR 0002](adr/0002-postgresql-integracao-credora.md).
