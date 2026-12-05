# Plan against the grading table (60 points, minimum 30)

Deadline: **2026-12-13 23:59 Europe/Budapest**, submitted as one GitHub URL.
Mandatory, otherwise grade 1: clean-environment reproducibility, no real secrets,
at least one automated user-flow check.

| Area (points) | Done in this draft | Still to do |
|---|---|---|
| Meaningful one-person system, justified architecture (5) | API + worker + PostgreSQL, incident state machine, decisions table | – |
| Reproducible local env, clear repo (5) | `pulzus.sh` + Compose, host needs only Docker, generated secret, fresh-checkout runs in CI | Fresh-clone run on Dan's WSL machine (optional) |
| Automated tests and CI (9) | 11 unit tests, user flows incl. error, recovery and restore drills, run in Compose, kind and Argo CD deployments | A deliberately failing PR as control |
| Artifacts, security scan, SBOM, secrets (7) | Syft SBOM, Trivy image + secret scan gate, GHCR push by digest, cosign keyless sign + SBOM attestation, file secrets, OpenTofu-generated cluster secrets | Pin actions by SHA; verify signature in evidence |
| Declarative deploy, separate envs, rollout and rollback (9) | Helm chart, staging/production namespaces and values, digest-based rollout, failed rollout held back and rolled back in CI | Production release via merged PR, rollback by revert |
| CD/GitOps (5) | Argo CD deploys from Git (verified in `gitops` run), CI commits staging digests, self-heal verified | Production promotion PR (needs repo setting) |
| IaC and configuration management (5) | OpenTofu cluster, namespaces, secrets, Argo CD; second plan = no changes; Ansible alternative documented | – |
| Metrics, logs, dashboard, SLI/SLO (7) | 3 SLIs, recording rules, alerts, Grafana dashboard, JSON logs, outage scenario evidence | Outage of Pulzus itself firing the SLO alert |
| Reliability and recovery evidence (4) | DB outage drill, restore drill with data-loss check, rollback drill | Short blameless postmortem |
| AI workflow review (4) | `docs/AI.md` with 8 verified decisions | – |

## Remaining order of work

1. Production release through the promotion PR, with a revert as rollback evidence.
2. SLO alert evidence for an outage of Pulzus itself; short postmortem.
3. Final pass: README, pin action SHAs, confirm image versions.
