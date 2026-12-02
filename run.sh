#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

image=pgvector/pgvector:0.8.7-pg17-bookworm
container=$(docker run -d --rm --network none \
  -e POSTGRES_PASSWORD=local-only "$image")
trap 'docker stop "$container" >/dev/null' EXIT

attempt=1
until docker exec "$container" pg_isready -h 127.0.0.1 -U postgres >/dev/null; do
  if ((attempt >= 60)); then
    docker logs "$container" >&2
    exit 1
  fi
  attempt=$((attempt + 1))
  sleep 1
done

docker exec -e PGPASSWORD=local-only -i "$container" \
  psql -X -h 127.0.0.1 -U postgres -v ON_ERROR_STOP=1 < schema.sql
python3 experiment.py "$container"
python3 verify.py results/measurements.json
