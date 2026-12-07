"""Database outage scenario: SLIs and alerts as one JSON line per phase (`pulzus.sh observe-db-outage`)."""

import json
import os

from outage import sample, traffic

PHASE = os.environ["PHASE"]
PLAN = {"baseline": (30, 1), "outage": (180, 6), "recovery": (120, 4)}

seconds, samples = PLAN[PHASE]
for n in range(samples):
    traffic(seconds / samples)
    print(json.dumps(sample(f"{PHASE} +{int((n + 1) * seconds / samples)}s")), flush=True)
