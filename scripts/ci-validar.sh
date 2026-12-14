#!/usr/bin/env bash
set -euo pipefail
# Sem credenciais do checkout no container de testes; checkout com persist-credentials=false.
docker run --rm \
  -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0=/repo \
  -v "$PWD:/repo:ro" ghcr.io/gitleaks/gitleaks:v8.30.1 git --redact --no-banner /repo

docker run --rm -e PYTHONDONTWRITEBYTECODE=1 -v "$PWD:/work:ro" -w /work \
  python:3.15.2-slim sh -ec '
    python -m pip install --no-cache-dir -r requirements.txt -r requirements-dev.txt
    python -m ruff check --no-cache app tests scripts migrations
    python -m pytest -v --basetemp /tmp/veltrix-pytest -p no:cacheprovider
  '
