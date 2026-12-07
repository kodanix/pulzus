# Evidence

All evidence is produced by commands in this repository. CI logs are public and kept by
GitHub; the excerpts below quote their decisive lines.

| What it proves | Where | How to reproduce |
|---|---|---|
| Unit tests, user flows 1–3 (Compose), database-outage recovery, restore drill | [ci/ci-run.txt](ci/ci-run.txt), [CI run](https://github.com/kodanix/pulzus/actions/runs/47595295727) | `./pulzus.sh unit`, `e2e`, `drill`, `restore-drill` |
| Helm deploy to kind; same user flows against the cluster; failed rollout held back by readiness, old pods keep serving, rollback | [ci/k8s-deploy-and-rollback.txt](ci/k8s-deploy-and-rollback.txt) | `./pulzus.sh k8s smoke`, `k8s helm-rollback-drill` |
| Image pushed by digest, signed (Rekor tlog entries), SBOM attested; scan gate passed after the base-image fix | [ci/ci-run.txt](ci/ci-run.txt) | `ci.yml` job `image` |
| GitOps: CI commits the new digest to `deploy/envs/staging` | [ci/ci-run.txt](ci/ci-run.txt), commit `f8277cd` | `ci.yml` job `promote-staging` |
| OpenTofu builds kind, namespaces, secrets and Argo CD; Ansible configures quotas and Argo CD apps; Argo CD deploys from Git; flows pass against the Argo CD deployment; manual scaling self-healed; second `tofu plan` and second Ansible run change nothing | [ci/gitops-run.txt](ci/gitops-run.txt), [gitops run](https://github.com/kodanix/pulzus/actions/runs/47595775991) | `./pulzus.sh k8s up`, `k8s plan`, `k8s e2e`, `k8s drift` |
| Outage of Pulzus itself (PostgreSQL stopped 3 min under traffic): availability SLI drops, both paging alerts fire, automatic recovery | [observability/db-outage-scenario.jsonl](observability/db-outage-scenario.jsonl), [postmortem](../docs/POSTMORTEM.md) | `./pulzus.sh observe-db-outage` |
| Alert rules: burn-rate alerts fire on a 10-minute outage, stay quiet on a 2-minute blip; health checks cannot hide errors | [rules_test.yml](../observability/prometheus/rules_test.yml), CI job `manifests` | `promtool test rules rules_test.yml` |
| Load test: 20 clients for 60 s, 10 % writes: 177 req/s, p95 194 ms, 0 errors, latency SLO met | [reliability/load-test.json](reliability/load-test.json) | `./pulzus.sh load` |
| Signature and SBOM attestation verified with cosign; SBOM has 116 packages | [CI run, image job](https://github.com/kodanix/pulzus/actions/runs/47595295727) | `ci.yml` step "Verify signature and SBOM attestation" |
| Production release through GitOps: PR #5 copied the staging-verified digest to `deploy/envs/production`; Argo CD synced production to 2 API and 2 worker replicas, Healthy | [ci/production-release.txt](ci/production-release.txt), [PR #5](https://github.com/kodanix/pulzus/pull/5) | `promote.yml`, merge the PR |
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

## Notes

- The database-outage file starts at the outage phase; its baseline is in
  `outage-scenario.json` (100 % availability). The wrapper now records the baseline too.
- Rollback in production is a revert of the release PR; the same mechanism (digest change
  in Git, Argo CD sync) is exercised on every staging promotion.
