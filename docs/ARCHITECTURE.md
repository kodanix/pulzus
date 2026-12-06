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

## Configuration management: why no Ansible

The course names Ansible for configuration management. This project has no mutable hosts to
configure: every runtime component is an immutable container image, the only host
requirement is Docker, and the cluster is created from scratch by OpenTofu each time. The
capabilities Ansible would provide are covered as follows:

| Capability | How it is met here | Evidence |
|---|---|---|
| Declarative desired configuration | Helm values per environment in Git | `deploy/envs/*/values.yaml` |
| Idempotent application | `tofu plan` after `apply` reports no changes; Argo CD sync is idempotent | [gitops run](../evidence/ci/gitops-run.txt) |
| Drift detection and correction | Argo CD self-heal reverts manual changes | `./pulzus.sh k8s drift` |
| Secrets distribution | OpenTofu generates per-environment secrets in the cluster | `infra/main.tf` |

Adding Ansible would introduce a third tool without a responsibility of its own. It would be
the right choice if Pulzus ran on long-lived VMs (packages, users, systemd units).

## SLOs and error budget

| SLI | SLO | Budget (30 days) |
|---|---|---|
| API availability: share of non-5xx responses | 99 % | 432 minutes of full outage |
| API latency: share of requests under 250 ms | 95 % | 5 % of requests may be slower |
| Check freshness: seconds since the worker's last loop | < 30 s | alert after 1 minute above |

Recording rules use 5-minute windows so the lab shows effects quickly. The
[postmortem](POSTMORTEM.md) explains why multi-window burn-rate alerts are the next step.
