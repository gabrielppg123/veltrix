# ADR 0002 — PostgreSQL e integração Credora

## Decisão
PostgreSQL 17 com SQLAlchemy Core e Psycopg 3. Alembic aplica a primeira migração de schema. SQLite fica restrito aos testes isolados e ao arquivo histórico da versão 0.2.0, que não é importado nem removido. A transação de consumo usa SELECT FOR UPDATE no PostgreSQL para serializar alterações do mesmo identificador; SQLite usa BEGIN IMMEDIATE nos testes.

A integração chama GET /api/recebiveis da Credora em 127.0.0.1:8094 com Basic Auth e o usuário consulta. A resposta é validada e apenas saldos em centavos são encaminhados ao fluxo existente de mensageria. Não são armazenados nomes, identificadores de clientes ou credenciais nas tarefas. Os indicadores representam todos os recebíveis devolvidos pela API, incluindo parcelas com saldo zero; não representam apenas parcelas vencidas. O limite local é de 1000 parcelas; listas vazias e duplicadas são recusadas.

## Limitações
Sem outbox transacional; uma falha entre commit e confirmação de publicação ainda pode deixar tarefa pendente ou incerta. Os cenários de retry utilizam falhas simuladas. API sem autenticação, execução restrita a localhost e dados fictícios; Basic Auth sobre HTTP limitado ao loopback local. Não há migração automática de tarefas antigas, scheduler, importação incremental ou snapshot consistente entre chamadas distintas. A migração Alembic é aplicada explicitamente antes de subir API e worker.
