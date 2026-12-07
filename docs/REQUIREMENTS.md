# Course requirements coverage

Course: *Felhő és DevOps alapok gyak.* (IML644L, 2026/27/1), individual project, 60 points.
Deadline 2026-12-13 23:59 Europe/Budapest, submitted as this repository's URL.

## Mandatory conditions (missing any one means grade 1)

| Condition | Met by | Evidence |
|---|---|---|
| Reproducible from a clean environment | Host needs only Docker; every tool runs in pinned containers. CI and the `gitops` workflow build everything on fresh GitHub runners. | [ci run](https://github.com/kodanix/pulzus/actions/runs/47595295727), [gitops run](https://github.com/kodanix/pulzus/actions/runs/47595775991) |
| No real access secrets | DB passwords generated per run (`.local/`, OpenTofu `random_password`); CI uses the short-lived workflow token and keyless signing; Trivy secret scan gate in CI | `ci.yml` step "Secret scan of the repository" |
| At least one user flow verified automatically | Four flows plus a restore drill, run in Compose, in kind and against the Argo CD deployment | [evidence/ci](../evidence/ci/) |

## System requirements

| Requirement | Met by |
|---|---|
| User or API entry point | FastAPI REST API (`/docs`) |
| Persistent storage | PostgreSQL (Compose volume, StatefulSet PVC in Kubernetes) |
| Meaningful extra processing or integration | Worker probes external HTTP endpoints, keeps history and runs the incident state machine |
| Not static, not a tutorial, not plain CRUD | Scheduling with `SKIP LOCKED`, incident detection and resolution, SLIs |
| At least 3 documented user flows incl. an error or recovery path | README "User flows": 4 flows, 2 of them error/recovery |

## Deliverables

| Deliverable | Where |
|---|---|
| Source and deployment configuration | `src/`, `compose.yaml`, `deploy/`, `infra/`, `.github/workflows/` |
| README showing operation and reproduction | [README.md](../README.md) |
| Architecture and important decisions | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Evidence of automated checks | [evidence/README.md](../evidence/README.md), public CI logs |
| Observability results | [evidence/observability/](../evidence/observability/) |
| A tried recovery procedure | Restore drill (`./pulzus.sh restore-drill`, in CI), database outage drill, Helm rollback drill, [POSTMORTEM.md](POSTMORTEM.md) |
| Short professional AI documentation | [AI.md](AI.md) |

## Grading table

| Area (points) | What covers it |
|---|---|
| One-person system, justified architecture (5) | API + worker + PostgreSQL; decisions table with alternatives in ARCHITECTURE.md |
| Reproducible local env, clear repo (5) | `pulzus.sh` single entry point, Compose, generated secrets, layout table in README |
| Automated tests and CI (9) | ruff lint (incl. security rules), 11 unit tests, alert-rule unit tests, e2e flows, recovery and restore drills; CI runs them in Compose, in kind and against Argo CD |
| Artifacts, security scan, SBOM, secrets (7) | GHCR image by digest, Trivy vulnerability + secret gates (blocked Dependabot PR #3), Syft SBOM, cosign keyless signature + SBOM attestation verified in CI, actions pinned to commit SHAs, third-party images pinned by digest, Dependabot |
| Declarative deploy, separate envs, versioning and rollback (9) | Helm chart; `staging` and `production` namespaces with own values; digest-based rollouts; failed rollout held back by readiness and rolled back (CI) |
| CD/GitOps (5) | Argo CD Applications read `deploy/envs/*` from Git; CI commits staging digests; production released by merged PR ([PR #5](https://github.com/kodanix/pulzus/pull/5), [evidence](../evidence/ci/production-release.txt)); self-heal verified |
| IaC and configuration management (5) | OpenTofu provisions (kind, namespaces, secrets, Argo CD); Ansible configures (quotas, limit ranges, Argo CD apps); both idempotency-checked on every gitops run; layering explained in ARCHITECTURE.md |
| Metrics, logging, dashboard, SLI/SLO (7) | Prometheus metrics, 3 SLIs, error budget, multi-window burn-rate alerts unit-tested with promtool, Grafana dashboard, JSON logs, two outage scenarios with results |
| Reliability and recovery evidence (4) | DB outage drill, restore drill, rollback drill, load test, blameless postmortem |
| AI-assisted workflow review (4) | AI.md: 11 suggestions, each accepted or rejected with the check that decided it |

## Known limitations

- PostgreSQL runs as a single in-cluster instance (lab scope; a managed or replicated
  database would be the production choice).
- The kind cluster exists only during a workflow run or a local `k8s up`; there is no
  permanently running environment, by design of a free, local course project.
