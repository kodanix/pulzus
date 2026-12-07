# Pulzus – URL uptime monitor with a reproducible delivery pipeline

Individual project for *Felhő és DevOps alapok gyak.* (IML644L, 2026/27/1).

Pulzus lets a user register HTTP(S) endpoints. A background worker probes each one on its own
interval, stores every result in PostgreSQL, opens an incident after repeated failures and
resolves it automatically when the endpoint recovers. The API exposes history, 24 h uptime and
incidents; Prometheus and Grafana show SLIs against stated SLOs.

**For grading:** [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md) maps every course requirement to
the code and evidence; [evidence/README.md](evidence/README.md) indexes the results.

## Requirements

Docker Engine (or Docker Desktop with Linux containers, WSL2 on Windows) with Compose v2 and a
POSIX shell. Nothing else on the host: tests, scanners and tools run in containers.
The first run needs internet access to pull pinned images and Python packages.

## Quick start from a clean checkout

```sh
./pulzus.sh up        # builds the image, generates a local DB password, starts db/api/worker/target
./pulzus.sh e2e       # automated user flows 1–3 against the running stack
./pulzus.sh drill     # recovery flow 4: stops and restarts PostgreSQL, checks degradation and recovery
./pulzus.sh restore-drill  # backup, simulated data loss, restore, verify
./pulzus.sh obs       # adds Prometheus + Grafana (http://127.0.0.1:3000, dashboard "Pulzus – SLI/SLO")
./pulzus.sh observe   # monitored-endpoint outage; writes SLIs, alerts and logs to evidence/observability/
./pulzus.sh observe-db-outage  # outage of Pulzus itself (3 min); SLO alerts fire and resolve
./pulzus.sh load      # 20 clients for 60 s; throughput, latency percentiles, error rate
./pulzus.sh lint      # ruff lint (incl. security rules) and format check
./pulzus.sh clean     # removes containers, volumes and the generated .local/ directory
```

API docs: http://127.0.0.1:8080/docs. Only `127.0.0.1` ports are published.

## User flows

| # | Flow | Automated check |
|---|------|-----------------|
| 1 | Register a monitor, see successful checks and 24 h uptime | `tests/e2e/test_flows.py::test_flow1_…` |
| 2 | **Error path:** the target starts returning 503 → after 3 failures the monitor goes `down` and an incident opens → the target recovers → the incident is resolved | `test_flow2_…` |
| 3 | Invalid input (bad URL scheme, empty name, too short interval, unknown id) is rejected with 422/404 and nothing is stored | `test_flow3_…` |
| 4 | **Recovery path:** PostgreSQL goes down → `/readyz` returns 503 and data endpoints return 503 while `/healthz` stays 200 (no restart loop) → the database returns → API and worker recover without a restart | `tests/e2e/test_recovery.py` via `./pulzus.sh drill` |

The `target` service is a demo endpoint whose outage can be switched on (`POST /admin/fail`)
and off (`POST /admin/recover`). It exists only in local and test environments.

## Example

```sh
curl -s -X POST localhost:8080/monitors -H 'content-type: application/json' \
  -d '{"name":"demo","url":"http://target:8080/","interval_s":5}'
curl -s localhost:8080/monitors/1
curl -s localhost:8080/incidents?open_only=true
```

## Kubernetes, GitOps and IaC

```sh
./pulzus.sh k8s up        # OpenTofu: kind cluster, staging/production namespaces, DB secrets, Argo CD;
                          # Ansible: quotas, limit ranges, Argo CD project and applications;
                          # then Argo CD deploys both environments from deploy/envs/* in Git
./pulzus.sh k8s configure-check  # second Ansible run must report changed=0
./pulzus.sh k8s plan      # second OpenTofu plan must report no changes
./pulzus.sh k8s status    # Argo CD sync/health, revision and running image per environment
./pulzus.sh k8s e2e       # the same user-flow tests, against staging
./pulzus.sh k8s drift     # scale by hand and watch Argo CD restore the Git state
./pulzus.sh k8s down      # destroy everything OpenTofu created
```

The `gitops` workflow runs exactly these steps on a clean GitHub runner after every green
`ci` run on `main`, plus the two idempotency checks.

Release flow: a green build on `main` pushes `ghcr.io/kodanix/pulzus` by digest, signs it,
attaches the SBOM, and commits that digest to `deploy/envs/staging/values.yaml`. Argo CD
syncs staging. The `promote-production` workflow opens a PR that copies the staging digest to
production; merging it is the release, reverting it is the rollback.

Opening the production release PR from the workflow requires *Settings → Actions → General →
Allow GitHub Actions to create and approve pull requests* (enabled for this repository).

## Backup and restore

```sh
./pulzus.sh backup                 # pg_dump custom format into .local/backups/
./pulzus.sh restore .local/backups/pulzus-<timestamp>.dump
```

## Repository layout

| Path | Content |
|------|---------|
| `src/pulzus/` | API (`api.py`), worker (`worker.py`), incident logic (`incidents.py`), schema, demo target |
| `tests/unit/`, `tests/e2e/` | Unit tests; end-to-end user flows that run against any deployed stack via `API_URL` |
| `compose.yaml`, `pulzus.sh` | Local environment and single entry point |
| `deploy/chart/pulzus/` | Helm chart: api, worker, PostgreSQL StatefulSet, NetworkPolicy, demo target |
| `deploy/envs/{staging,production}/` | Desired state per environment (Git is the source of truth) |
| `infra/` | OpenTofu: kind cluster, namespaces, per-environment DB secrets, Argo CD |
| `ansible/` | Ansible: namespace guardrails, Argo CD AppProject and Applications (one per environment) |
| `tooling/` | Pinned, checksum-verified toolbox image (kind, kubectl, helm, tofu, ansible, kubeconform) |
| `observability/` | Prometheus scrape config, SLI recording rules, burn-rate alerts with unit tests, Grafana dashboard |
| `.github/workflows/` | `ci.yml`: tests, manifests, kind deploy, image, SBOM, scans, sign, staging promotion; `promote.yml`: production release PR; `gitops.yml`: OpenTofu + Argo CD reproduction on a clean runner |
| `docs/` | [Architecture and decisions](docs/ARCHITECTURE.md), [requirements coverage](docs/REQUIREMENTS.md), [postmortem](docs/POSTMORTEM.md), [AI usage](docs/AI.md) |
| `evidence/` | CI excerpts, observability and reliability results |

## Secrets

The repository contains no credentials. `pulzus.sh` generates a random database password into
the git-ignored `.local/db_password`, which Compose mounts as a file secret
(`DB_PASSWORD_FILE`). CI pushes to GHCR with the short-lived workflow token.
