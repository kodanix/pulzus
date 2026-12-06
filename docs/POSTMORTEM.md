# Postmortem: PostgreSQL outage drill (blameless)

**Date:** 2026-12-06, 00:22:51–00:25:51 UTC (3 minutes), local Compose environment
**Type:** planned drill (`./pulzus.sh observe-db-outage`), run under synthetic traffic
**Evidence:** [db-outage-scenario.jsonl](../evidence/observability/db-outage-scenario.jsonl)

## Summary

PostgreSQL was stopped for three minutes while clients kept calling the API. Data endpoints
answered `503 database unavailable` immediately instead of hanging, liveness stayed healthy,
and both API and worker recovered on their own within seconds of the database returning.
No data was lost. Both paging alerts fired as designed.

## Timeline (UTC)

| Time | Event |
|---|---|
| 00:22:51 | Database stopped |
| 00:23:21 | API availability SLI (5 m window) at 3 %; `PulzusApiAvailabilityBelowSLO` pending |
| 00:23:51 | Worker staleness 58 s; `PulzusWorkerStalled` pending |
| 00:24:51 | `PulzusWorkerStalled` **firing** (staleness > 30 s for 1 m) |
| 00:25:21 | `PulzusApiAvailabilityBelowSLO` **firing** (availability < 99 % for 2 m) |
| 00:25:51 | Database started |
| 00:26:23 | Worker staleness back to 1.1 s; `PulzusWorkerStalled` resolved |
| 00:27:53 | Availability SLI recovering (40 %); alert still firing while the 5 m window still contains the outage |

## What went well

- Fail-fast: the API returned 503 within the connect timeout; no request hung.
- `/healthz` does not touch the database, so no container was restarted during the outage
  (this is what the recovery drill in CI asserts).
- The worker's reconnect loop resumed checks without a restart.
- Detection: the worker alert fired 2 minutes after the outage began, the availability alert
  2.5 minutes after.

## What went less well

- **Slow alert resolution.** The availability alert kept firing for minutes after recovery,
  because a 5-minute rate window still contains the outage. On-call would see a "still
  broken" signal for a healthy system.
- **Healthchecks inflate the SLI.** About 3 % of requests during the outage were Compose
  healthchecks to `/healthz` that succeeded, so the SLI never reached 0 %.
- **Single database instance.** There is no failover; the outage is total for writes and reads.

## Error budget

SLO 99 % availability over 30 days = 432 minutes of budget. This drill consumed about
3 minutes (≈ 0.7 %).

## Action items

| Action | Type | Status |
|---|---|---|
| Replace the single-window alert with multi-window burn-rate alerts (e.g. 5 m and 1 h) so alerts resolve soon after recovery | Detection | Done: `PulzusErrorBudgetFastBurn` / `SlowBurn`, unit-tested with promtool |
| Exclude `/healthz` and `/readyz` from the availability SLI | SLI accuracy | Done: tested in `rules_test.yml` |
| Document the restore procedure and test it automatically | Recovery | Done: `restore-drill` in CI |
| Managed or replicated PostgreSQL if this ran for real users | Resilience | Out of scope (lab) |
