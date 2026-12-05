# Plan against the grading table (60 points, minimum 30)

Deadline: **2026-12-13 23:59 Europe/Budapest**, submitted as one GitHub URL.
Mandatory, otherwise grade 1: clean-environment reproducibility, no real secrets,
at least one automated user-flow check.

| Area (points) | Done in this draft | Still to do |
|---|---|---|
| Meaningful one-person system, justified architecture (5) | API + worker + PostgreSQL, incident state machine, decisions table | – |
| Reproducible local env, clear repo (5) | `pulzus.sh` + Compose, host needs only Docker, generated secret | Fresh-clone evidence run on Dan's WSL machine |
| Automated tests and CI (9) | 11 unit tests, 4 e2e flows incl. error and recovery, `ci.yml` | First real CI run, a deliberately failing PR as control |
| Artifacts, security scan, SBOM, secrets (7) | Syft SBOM, Trivy image + secret scan gate, GHCR push by digest, cosign keyless sign + SBOM attestation, file secrets, OpenTofu-generated cluster secrets | Pin actions by SHA; verify signature in evidence |
| Declarative deploy, separate envs, rollout and rollback (9) | Helm chart (validated), staging/production values, probes, resources, NetworkPolicy, digest-based rollout, `k8s smoke` and `helm-rollback-drill` in CI | First real run; GitOps rollback by reverting a release PR, with evidence |
| CD/GitOps (5) | Argo CD apps with self-heal, CI commits staging digest, `promote.yml` opens production PR, `k8s drift` check | Repo and GHCR package must be public (or Argo needs read credentials); first live run |
| IaC and configuration management (5) | OpenTofu for cluster, namespaces, secrets, Argo CD (not yet run: provider versions are guesses) | Commit lock file; show second `apply` = no changes; decide Ansible vs documented alternative |
| Metrics, logs, dashboard, SLI/SLO (7) | Prometheus metrics, 3 SLIs with recording rules and alerts, Grafana dashboard, JSON logs | Screenshots/queries as evidence during an induced outage; error-budget note |
| Reliability and recovery evidence (4) | DB outage drill, backup/restore commands | Restore drill with data-loss check; Helm/Argo rollback drill; short blameless postmortem |
| AI workflow review (4) | – | `docs/AI.md`: accepted/rejected suggestions with the check that decided each |

## Order of work (suggested)

1. Dan reviews this draft; create the private GitHub repo and push; get CI green.
2. Fix whatever the first CI runs reveal in the kind, OpenTofu and Argo CD parts (none could run in Claude's sandbox).
3. Ansible decision, Argo CD live run on Dan's machine or in CI.
4. Evidence runs from a fresh clone, `evidence/` folder, `docs/AI.md`, final README.
