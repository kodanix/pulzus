# Plan against the grading table (60 points, minimum 30)

Deadline: **2026-12-13 23:59 Europe/Budapest**, submitted as one GitHub URL.
Mandatory, otherwise grade 1: clean-environment reproducibility, no real secrets,
at least one automated user-flow check.

| Area (points) | Done in this draft | Still to do |
|---|---|---|
| Meaningful one-person system, justified architecture (5) | API + worker + PostgreSQL, incident state machine, decisions table | – |
| Reproducible local env, clear repo (5) | `pulzus.sh` + Compose, host needs only Docker, generated secret | Fresh-clone evidence run on Dan's WSL machine |
| Automated tests and CI (9) | 11 unit tests, 4 e2e flows incl. error and recovery, `ci.yml` | First real CI run, a deliberately failing PR as control |
| Artifacts, security scan, SBOM, secrets (7) | Syft SBOM, Trivy image + secret scan gate, GHCR push by digest, file secrets | cosign keyless signing + SBOM attestation; pin actions by SHA |
| Declarative deploy, separate envs, rollout and rollback (9) | – | Helm chart (api, worker, PostgreSQL StatefulSet), `staging` and `production` namespaces with own values, probes, resources, NetworkPolicy; rollout by image digest; tested rollback |
| CD/GitOps (5) | – | Argo CD in kind; CI writes the new digest to `deploy/envs/staging` (automatic), production promoted by a PR that copies the digest |
| IaC and configuration management (5) | – | OpenTofu creates the kind cluster, namespaces and Argo CD install; Ansible (or justified alternative) for idempotent host/lab config; show second run = no changes |
| Metrics, logs, dashboard, SLI/SLO (7) | Prometheus metrics, 3 SLIs with recording rules and alerts, Grafana dashboard, JSON logs | Screenshots/queries as evidence during an induced outage; error-budget note |
| Reliability and recovery evidence (4) | DB outage drill, backup/restore commands | Restore drill with data-loss check; Helm/Argo rollback drill; short blameless postmortem |
| AI workflow review (4) | – | `docs/AI.md`: accepted/rejected suggestions with the check that decided each |

## Order of work (suggested)

1. Dan reviews this draft; create the private GitHub repo and push; get CI green.
2. Helm chart + kind + Argo CD (biggest point block, reuses C3/C4 tooling).
3. OpenTofu for the cluster, Ansible for configuration.
4. Evidence runs from a fresh clone, `evidence/` folder, `docs/AI.md`, final README.
