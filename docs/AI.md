# AI-assisted workflow

An AI coding assistant drafted parts of the code, configuration and documentation. Every
suggestion below was accepted or rejected on the basis of a concrete check, not on trust.
No real credentials were shared with the assistant; the repository contains none.

| # | Suggestion | Decision | Check that decided it |
|---|---|---|---|
| 1 | Use `aquasecurity/trivy-action` in CI | Rejected | Advisory CVE-2026-33634: action tags before 0.35.0 were hijacked in a supply-chain attack. Trivy and Syft now run as pinned container images, the same command locally and in CI. |
| 2 | Compose file secret with mode 0600 | Rejected | The API container (uid 10001) failed at start with `PermissionError: /run/secrets/db_password`. File secrets are bind mounts, so the file is 0644 inside a 0700 `.local/` directory. |
| 3 | `apt-get upgrade` in the Dockerfile fixes the 7 fixable HIGH/CRITICAL OS findings | Accepted after verification | The CI scan gate (`--exit-code 1 --ignore-unfixed --severity HIGH,CRITICAL`) passed on the rebuilt image, run 47575769262. |
| 4 | OpenTofu provider constraints `~> x.y` | Changed | `tofu init` in CI resolved kind 0.13.0, kubernetes 2.38.0, helm 3.3.0, random 3.9.1; pinned to these exact validated versions. |
| 5 | Liveness probe on `/readyz` (database check) | Rejected | Would restart healthy API pods during a database outage. The recovery drill shows `/healthz` stays 200 while `/readyz` and data endpoints return 503, and the service recovers without restarts. |
| 6 | The workflow token can open the production release PR | Rejected by the platform | `GitHub Actions is not permitted to create or approve pull requests`. The workflow now prints the compare link and the required repository setting instead of failing silently. |
| 7 | Check incident threshold logic only through end-to-end tests | Rejected | Moved the rule into a pure function (`incidents.decide`) with unit tests for the threshold, repeated failures and recovery; the e2e flow confirms the wiring. |
| 8 | Readiness keeps a broken release from taking traffic | Accepted after verification | `helm-rollback-drill`: pods with a missing image stayed `ErrImageNeverPull`, `/readyz` kept answering from the old pods, rollback restored revision 1. |
| 9 | Skip Ansible and document the alternative | Reversed | The course syllabus names Ansible. Gave it a responsibility no other layer owns (namespace guardrails, Argo CD apps) and added a `changed=0` second-run check to the gitops workflow. |
| 10 | Single 5-minute availability alert | Replaced | The database-outage drill showed it kept firing for minutes after recovery. Replaced by multi-window burn-rate alerts; `promtool test rules` proves they fire on a 10-minute outage and stay quiet on a 2-minute blip. |
| 11 | Accept the Dependabot base-image bump to python:3.15-slim | Rejected (by the CI gate) | PR #3 failed the Trivy gate (fixable HIGH/CRITICAL findings); closed. |

## How the assistant was used

- Drafting: application skeleton, Helm templates, workflows, documentation structure.
- Not delegated: the choice of project, accepting each change, and anything involving
  credentials or repository settings (visibility, package visibility).
- Every claim in `evidence/` comes from a command in this repository or a public CI log.
