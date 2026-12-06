"""Outage of Pulzus itself: PostgreSQL is stopped by `pulzus.sh observe-db-outage` between
phases. Each phase drives traffic and prints one JSON line with SLIs and alert states."""
import json
import os

from outage import sample, traffic

PHASE = os.environ["PHASE"]
PLAN = {"baseline": (30, 1), "outage": (180, 6), "recovery": (120, 4)}

seconds, samples = PLAN[PHASE]
for n in range(samples):
    traffic(seconds / samples)
    print(json.dumps(sample(f"{PHASE} +{int((n + 1) * seconds / samples)}s")), flush=True)
