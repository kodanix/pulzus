# AI-assisted workflow (draft)

To be completed with concrete, verified examples. Entries so far:

| Suggestion | Decision | Check that decided it |
|---|---|---|
| Use `aquasecurity/trivy-action` for scanning | Rejected | Advisory CVE-2026-33634: action tags before 0.35.0 were compromised; switched to a pinned Trivy container image |
| Compose secret file with mode 0600 | Rejected | Containers run as non-root (uid 10001, postgres uid 70) and failed with `PermissionError`; file is 0644 inside a 0700 `.local/` directory |
| `apt-get upgrade` fixes the scan findings | Accepted, not yet verified | Must re-run the Trivy gate on a machine with Debian mirror access |
