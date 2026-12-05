# Evidence

All evidence is produced by commands in this repository. CI logs are public and kept by
GitHub; the excerpts below quote their decisive lines.

| What it proves | Where | How to reproduce |
|---|---|---|
| Unit tests, user flows 1–3 (Compose), database-outage recovery, restore drill | [ci/ci-run.txt](ci/ci-run.txt), [CI run](https://github.com/kodanix/pulzus/actions/runs/47575769262) | `./pulzus.sh unit`, `e2e`, `drill`, `restore-drill` |
| Helm deploy to kind; same user flows against the cluster; failed rollout held back by readiness, old pods keep serving, rollback | [ci/k8s-deploy-and-rollback.txt](ci/k8s-deploy-and-rollback.txt) | `./pulzus.sh k8s smoke`, `k8s helm-rollback-drill` |
| Image pushed by digest, signed (Rekor tlog entries), SBOM attested; scan gate passed after the base-image fix | [ci/ci-run.txt](ci/ci-run.txt) | `ci.yml` job `image` |
| GitOps: CI commits the new digest to `deploy/envs/staging` | [ci/ci-run.txt](ci/ci-run.txt), commit `c5124d3` | `ci.yml` job `promote-staging` |
| OpenTofu builds kind, namespaces, secrets and Argo CD; Argo CD deploys staging from Git; flows pass against the Argo CD deployment; manual scaling self-healed; second `tofu plan` shows no changes | [ci/gitops-run.txt](ci/gitops-run.txt), [gitops run](https://github.com/kodanix/pulzus/actions/runs/47576388127) | `./pulzus.sh k8s up`, `k8s plan`, `k8s e2e`, `k8s drift` |
| SLIs during a 60 s outage of a monitored endpoint: incident opened and resolved, check failure ratio rises, API SLOs unaffected | [observability/outage-scenario.json](observability/outage-scenario.json), [worker logs](observability/worker-incident-logs.txt), [dashboard](observability/grafana-dashboard.png) | `./pulzus.sh observe` |

## Observability result (2026-12-05, local Compose run)

| Phase | API availability | Requests < 250 ms | Worker staleness | Check failure ratio | Open incidents |
|---|---|---|---|---|---|
| Baseline | 100 % | 100 % | 2.5 s | 0 % | 0 |
| Monitored target down for 60 s | 100 % | 100 % | 2.3 s | 65.5 % | 1 |
| 30 s after recovery | 100 % | 100 % | 2.2 s | 52 % (5 m window) | 0 |

The incident opened at 22:31:09 and was resolved at 22:32:05 UTC with cause `HTTP 503`.
The failure of a *monitored* site does not consume Pulzus' own error budget, which is the
intended separation between the product's SLIs and the data it reports.

## Not yet covered

- Production promotion through a merged release PR (the workflow's branch exists; opening
  the PR needs the repository setting described in the README).
- An outage of Pulzus itself long enough to fire `PulzusApiAvailabilityBelowSLO` (2 min).
