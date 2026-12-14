# Veltrix 0.4.0 — Dashboard Jinja2

A interface local em `/dashboard` utiliza templates Jinja2 com herança, CSS e JavaScript próprios (sem CDN). O contrato REST existente e `/docs` são preservados. O dashboard lê o PostgreSQL por SQLAlchemy; a importação usa o endpoint existente, com processamento assíncrono por RabbitMQ e consulta periódica do estado.

## Executar

1. Instale as dependências com `python -m pip install -r requirements.txt` no ambiente virtual.
2. Com PostgreSQL ativo e migrations aplicadas, execute `python -m uvicorn app.main:app --host 127.0.0.1 --port 8095`.
3. Abra `http://127.0.0.1:8095/dashboard`.
4. Para importar, também inicie o worker e a API Credora local já configurada. Não é necessário criar novas credenciais.
5. Execute `python -m pytest -v` no ambiente virtual.

## Escopo

Indicadores contam execuções, e não recebíveis únicos. Os valores financeiros são exibidos por execução para evitar dupla contagem de importações repetidas. A tabela é limitada a 50 registros por origem, ordenados por UUID (o modelo atual não tem data de criação). Não há nova migration. A V1 utiliza execução local. Autenticação própria e outbox transacional são pontos de evolução da arquitetura. Por segurança, mantenha a API restrita ao ambiente local.
