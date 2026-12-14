#!/usr/bin/env bash
set -euo pipefail
# Protecao: esta rotina cria e remove volumes SOMENTE no runner efemero do GitHub.
[[ "${GITHUB_ACTIONS:-}" == true && -n "${RUNNER_TEMP:-}" && -n "${GITHUB_RUN_ID:-}" ]] || {
  echo 'Execute apenas no GitHub Actions.' >&2; exit 1;
}
image="${1:?Informe a imagem}"
project="veltrix-ci-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}"
api="${project}-api"
worker="${project}-worker"
umask 077
envfile=$(mktemp "$RUNNER_TEMP/veltrix-env.XXXXXX")
compose() { docker compose --project-name "$project" --env-file "$envfile" -f compose.yaml "$@"; }
cleanup() {
  code=$?
  trap - EXIT
  if [[ $code != 0 ]]; then
    docker logs --tail 60 "$api" 2>&1 || true
    docker logs --tail 60 "$worker" 2>&1 || true
  fi
  docker rm -f "$api" "$worker" >/dev/null 2>&1 || true
  compose down --volumes --remove-orphans >/dev/null 2>&1 || true
  rm -f "$envfile"
  exit "$code"
}
trap cleanup EXIT
python3 - "$envfile" <<'PY'
from pathlib import Path
from secrets import token_hex
import sys
pg, rabbit = token_hex(24), token_hex(24)
print(f'::add-mask::{pg}')
print(f'::add-mask::{rabbit}')
Path(sys.argv[1]).write_text(f'POSTGRES_USER=veltrix\nPOSTGRES_DB=veltrix\nPOSTGRES_PASSWORD={pg}\nRABBITMQ_DEFAULT_USER=veltrix\nRABBITMQ_DEFAULT_PASS={rabbit}\n')
PY
compose up -d --wait --wait-timeout 180
args=(--network "${project}_default" --env-file "$envfile" -e POSTGRES_HOST=postgres -e POSTGRES_PORT=5432 -e RABBITMQ_HOST=rabbitmq -e RABBITMQ_PORT=5672)
docker run --rm "${args[@]}" "$image" python -m alembic upgrade head
docker run -d --name "$api" "${args[@]}" "$image"
docker run -d --name "$worker" "${args[@]}" "$image" python -m app.worker
for i in $(seq 1 45); do
  state=$(docker inspect --format '{{.State.Health.Status}}' "$api")
  if [[ "$state" == healthy ]]; then break; fi
  sleep 2
done
[[ "$(docker inspect --format '{{.State.Health.Status}}' "$api")" == healthy ]]
docker exec "$api" python -c "import os, httpx; assert os.getuid() != 0; assert httpx.get('http://127.0.0.1:8095/health').json() == {'status':'UP'}; r=httpx.get('http://127.0.0.1:8095/dashboard'); assert r.status_code == 200; print('OK: health, dashboard e usuario nao root')"
docker exec "$api" python -m scripts.testar_mensageria
echo 'OK: imagem validada com PostgreSQL, Alembic e RabbitMQ reais.'
