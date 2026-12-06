#!/bin/sh
# Single entry point. Host needs only Docker with Compose v2 and a POSIX shell.
set -eu
cd "$(dirname "$0")"
command -v docker >/dev/null 2>&1 || { echo "Docker is required." >&2; exit 2; }
DC="docker compose"

ensure_secret() {
  # Random local-only password; real deployments get theirs from a secret store.
  mkdir -p .local
  [ -s .local/db_password ] || od -An -N24 -tx1 /dev/urandom | tr -d ' \n' > .local/db_password
  # 0644: Compose file secrets are bind mounts and the containers run as non-root users.
  # The .local directory itself is 0700, so other host users still cannot read it.
  chmod 700 .local; chmod 644 .local/db_password
}

case "${1:-help}" in
  up)        ensure_secret; $DC up -d --build --wait db api worker target; echo "READY: http://127.0.0.1:8080/docs" ;;
  obs)       ensure_secret; $DC --profile observability up -d --wait; echo "Grafana: http://127.0.0.1:3000" ;;
  unit)      docker build -q --target test -t pulzus:test . >/dev/null; docker run --rm pulzus:test ;;
  lint)      docker build -q --target test -t pulzus:test . >/dev/null
             docker run --rm pulzus:test ruff check --no-cache src tests ;;
  e2e)
    ensure_secret
    $DC up -d --build --wait db api worker target
    $DC --profile test run --rm --build e2e ;;
  drill)
    # Recovery drill: stop the database, check graceful degradation, start it, check recovery.
    ensure_secret
    $DC up -d --build --wait db api worker target
    $DC stop db
    $DC --profile test run --rm --build -e PHASE=down e2e pytest -q -p no:cacheprovider tests/e2e/test_recovery.py || { $DC start db; exit 1; }
    $DC start db
    $DC --profile test run --rm -e PHASE=up e2e pytest -q -p no:cacheprovider tests/e2e/test_recovery.py ;;
  observe)
    # Runs the outage scenario with Prometheus and stores SLIs, alerts and logs as evidence.
    ensure_secret
    $DC --profile observability up -d --build --wait
    mkdir -p evidence/observability
    $DC --profile test build -q e2e
    $DC --profile test run --rm -T e2e python tests/scenario/outage.py > evidence/observability/outage-scenario.json
    $DC logs --no-color --no-log-prefix --since 3m worker | grep -E '"incident (opened|resolved)"' > evidence/observability/worker-incident-logs.txt || true
    echo "evidence/observability/ written" ;;
  observe-db-outage)
    # Outage of Pulzus itself: stop PostgreSQL for 3 minutes under traffic, record SLIs and alerts.
    ensure_secret
    $DC --profile observability up -d --build --wait
    $DC --profile test build -q e2e
    mkdir -p evidence/observability
    f=evidence/observability/db-outage-scenario.jsonl
    $DC --profile test run --rm -T -e PHASE=baseline e2e python tests/scenario/db_outage.py > "$f"
    $DC stop db
    $DC --profile test run --rm -T -e PHASE=outage e2e python tests/scenario/db_outage.py >> "$f"
    $DC start db
    $DC --profile test run --rm -T -e PHASE=recovery e2e python tests/scenario/db_outage.py >> "$f"
    echo "$f written" ;;
  load)
    ensure_secret
    $DC up -d --build --wait db api worker target
    $DC --profile test build -q e2e
    mkdir -p evidence/reliability
    $DC --profile test run --rm -T -e LOAD_CLIENTS="${LOAD_CLIENTS:-20}" -e LOAD_SECONDS="${LOAD_SECONDS:-60}" \
      e2e python tests/scenario/load.py | tee evidence/reliability/load-test.json ;;
  restore-drill)
    # Backup -> simulated data loss -> restore -> verify, all automated.
    ensure_secret
    $DC up -d --build --wait db api worker target
    T="$DC --profile test run --rm --build"
    $T -e PHASE=seed e2e pytest -q -p no:cacheprovider tests/e2e/test_restore.py
    f=$("$0" backup); echo "backup: $f ($(wc -c < "$f") bytes)"
    $T -e PHASE=lose e2e pytest -q -p no:cacheprovider tests/e2e/test_restore.py
    "$0" restore "$f"
    $T -e PHASE=verify e2e pytest -q -p no:cacheprovider tests/e2e/test_restore.py ;;
  backup)    ensure_secret; mkdir -p .local/backups
             f=".local/backups/pulzus-$(date -u +%Y%m%dT%H%M%SZ).dump"
             $DC exec -T db pg_dump -U pulzus -d pulzus -Fc > "$f"; echo "$f" ;;
  restore)   [ -f "${2:-}" ] || { echo "usage: $0 restore FILE" >&2; exit 2; }
             $DC exec -T db pg_restore -U pulzus -d pulzus --clean --if-exists < "$2"; echo "restored $2" ;;
  k8s)
    # Kubernetes, OpenTofu and Argo CD tools run in a pinned toolbox container.
    shift
    mkdir -p .local
    docker build -q -t pulzus-toolbox:1 tooling >/dev/null \
      || { echo "toolbox build failed; full log:" >&2; docker build --progress=plain -t pulzus-toolbox:1 tooling; exit 1; }
    docker run --rm --network host -v /var/run/docker.sock:/var/run/docker.sock \
      -v "$PWD:$PWD" -w "$PWD" pulzus-toolbox:1 tooling/lab.sh "$@" ;;
  logs)      $DC logs -f "${2:-api}" ;;
  down)      $DC --profile observability --profile test down ;;
  clean)     $DC --profile observability --profile test down -v --remove-orphans; rm -rf .local ;;
  *)         echo "usage: $0 {up|obs|observe|observe-db-outage|load|lint|unit|e2e|drill|restore-drill|k8s CMD|backup|restore FILE|logs [svc]|down|clean}" ;;
esac
