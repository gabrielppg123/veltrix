# Veltrix 0.2.0 — Mensageria com RabbitMQ

Requisitos: Python virtualenv existente, Docker Desktop, portas 5673, 15673 e 8095 livres. Execute na raiz. A execução local utiliza dados sintéticos para validação.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe scripts\configurar_local.py
docker compose up -d --wait
```

Em duas janelas separadas, execute respectivamente:

```powershell
.\.venv\Scripts\python.exe -m app.worker
```

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8095
```

Em uma terceira janela, execute ` .\.venv\Scripts\python.exe -m scripts.testar_mensageria` (sem o espaço inicial). Swagger: http://localhost:8095/docs. RabbitMQ Management: http://localhost:15673 (credenciais no .env; não compartilhar). Não executar `docker compose down -v` se quiser preservar as mensagens. Para parar o broker sem excluir dados: `docker compose stop`. API e worker: Ctrl+C em suas respectivas janelas.

POST /processamentos com `{"valores":[10000,20000,3050],"falhas_simuladas":0}` retorna um ID. GET /processamentos/{id} retorna estado e resultado. Valores em centavos. O smoke test demonstra sucesso, duplicidade, retry e DLQ. A DLQ permanece com mensagens para inspeção. O health check /health indica apenas processo HTTP ativo, não a saúde do broker.

Veja `docs/adr/0001-mensageria-local.md` para decisões e limitações. Mantenha a API restrita ao ambiente local enquanto não houver autenticação própria.
