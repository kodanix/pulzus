# Architecture and decisions

```text
user ──HTTP──▶ api (FastAPI) ──SQL──▶ PostgreSQL ◀──SQL── worker ──HTTP probes──▶ monitored URLs
                 │ /metrics                                  │ :9100/metrics
                 └──────────────▶ Prometheus ◀───────────────┘
                                     │ recording rules (SLIs), alerts
                                     ▼
                                  Grafana
```

One container image, three roles selected by command: `api`, `worker`, and the demo `target`.

## Decisions

| Decision | Reason | Alternative considered |
|----------|--------|------------------------|
| Separate worker process instead of probing inside the API | Probes are periodic and slow; API latency and availability must not depend on them. Each can be scaled and observed on its own. | Background task inside the API: simpler, but one crash takes both down and replicas would duplicate probes. |
| PostgreSQL as the only stateful component, no message queue | The database already holds the schedule (`next_check_at`); `FOR UPDATE SKIP LOCKED` lets several workers share work without double probing. One less component to secure and back up. | Redis/RabbitMQ queue: extra moving part with no benefit at this scale. |
| "One open incident per monitor" enforced by a partial unique index | Correctness survives races between worker replicas, not just in code paths. | Application-level check only. |
| Incident logic as a pure function (`incidents.decide`) | Unit-testable without a database; the threshold behaviour is the core business rule. | Logic inline in SQL/worker loop. |
| `/healthz` (liveness) independent of the database, `/readyz` checks it | A database outage must stop traffic to the API, not restart-loop it. Verified by flow 4. | Single health endpoint. |
| Secrets only via `*_FILE`, no defaults | Same code path for Compose file secrets and Kubernetes Secret volumes; a missing secret fails loudly. | Environment variable with a dev default: easy to leak into production. |
| Scanners (Trivy, Syft) run as pinned container images, not marketplace actions | The trivy-action tags were hijacked in a 2026 supply-chain incident (CVE-2026-33634); pinned images give the same command locally and in CI. | `aquasecurity/trivy-action` pinned by SHA. |
| Three layers: OpenTofu (cluster, namespaces, secrets, Argo CD) → Argo CD → Helm chart | Each layer has one owner. OpenTofu holds things with a lifecycle longer than a release; Argo CD owns everything that changes per release, so drift is corrected from Git. | Everything in OpenTofu (`helm_release` for the app): no drift correction, CI would need cluster credentials. |
| CI writes digests to Git instead of deploying | CI never holds cluster credentials; every deployed version is a reviewable commit, and rollback is `git revert`. | `kubectl`/`helm` from CI (push-based CD). |
| Deploy by digest, not tag | Tags are mutable; the digest is what was scanned and signed. | `sha-<commit>` tag only. |
| PostgreSQL as a StatefulSet in the chart | Free, local, reproducible; good enough for a lab. A managed database would be the production choice. | Managed cloud database (paid, against course guidance). |
| Debian security updates applied at build time | The first scan of `python:3.12-slim` found 7 fixable HIGH/CRITICAL OS findings (OpenSSL, zstd). | Wait for a new upstream base image. |

## Infrastructure layers: OpenTofu, Ansible, Argo CD

| Layer | Tool | Owns | Why this tool |
|---|---|---|---|
| 1. Provisioning | OpenTofu (`infra/`) | kind cluster, namespaces, per-environment DB secrets, Argo CD installation | Resources with a lifecycle longer than any release; state and plan show exactly what will change |
| 2. Configuration | Ansible (`ansible/`) | Guardrails inside each namespace (ResourceQuota, LimitRange), Argo CD AppProject and one Application per environment | Configuration of a running system from one variable file (`group_vars/all.yml`); modules are idempotent and report `changed` per object |
| 3. Application delivery | Argo CD + Helm (`deploy/`) | Everything that changes per release | Pull-based GitOps with drift correction; CI never needs cluster credentials |

Each object has exactly one owner, so the layers never fight over the same field.
Idempotency is checked for both lower layers on every `gitops` run: a second `tofu plan`
must report no changes and a second `ansible-playbook` run must report `changed=0`.

Ansible talks to the Kubernetes API (`kubernetes.core.k8s`) instead of SSH hosts because the
lab has no mutable machines: every runtime component is an immutable container image.

## SLOs and error budget

| SLI | SLO | Budget (30 days) |
|---|---|---|
| API availability: share of non-5xx responses | 99 % | 432 minutes of full outage |
| API latency: share of requests under 250 ms | 95 % | 5 % of requests may be slower |
| Check freshness: seconds since the worker's last loop | < 30 s | alert after 1 minute above |

Paging uses multi-window burn-rate alerts (SRE workbook): **fast burn** when the 1 h and 5 m
error ratios both exceed 14.4 × the budget rate (2 % of the monthly budget per hour), **slow
burn** for 6 h and 30 m above 6 ×. The long window prevents paging on short blips, the short
window lets the alert resolve soon after recovery, the problem found in the
[postmortem](POSTMORTEM.md). Health and metrics endpoints are excluded from the SLIs. The
rules are unit-tested with `promtool test rules` in CI
([rules_test.yml](../observability/prometheus/rules_test.yml)).
