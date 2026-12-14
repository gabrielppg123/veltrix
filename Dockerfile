FROM python:3.15.2-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /opt/veltrix
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && groupadd --system veltrix \
    && useradd --system --gid veltrix --no-create-home veltrix

COPY app/ ./app/
COPY alembic.ini ./
COPY migrations/ ./migrations/
COPY scripts/testar_mensageria.py ./scripts/testar_mensageria.py

USER veltrix
EXPOSE 8095
HEALTHCHECK --interval=10s --timeout=5s --start-period=10s --retries=5 CMD ["python", "-c", "from urllib.request import urlopen; assert urlopen('http://127.0.0.1:8095/health', timeout=3).status == 200"]
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8095"]
