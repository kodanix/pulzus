"""Load test of the read and write paths; reports throughput, latency and errors against the SLO."""

import json
import os
import statistics
import threading
import time

import httpx

API = os.environ.get("API_URL", "http://api:8080")
CLIENTS = int(os.environ.get("LOAD_CLIENTS", "20"))
SECONDS = int(os.environ.get("LOAD_SECONDS", "60"))
lat, errors, lock = [], [], threading.Lock()


def worker(i: int) -> None:
    c = httpx.Client(base_url=API, timeout=5)
    end, n = time.time() + SECONDS, 0
    while time.time() < end:
        n += 1
        start = time.perf_counter()
        try:
            if n % 10 == 0:  # 10 % writes
                body = {"name": f"load-{i}-{n}", "url": "http://target:8080/", "interval_s": 3600}
                r = c.post("/monitors", json=body)
            else:
                r = c.get("/monitors" if n % 2 else "/incidents")
            ok = r.status_code < 500
        except httpx.HTTPError:
            ok = False
        with lock:
            lat.append(time.perf_counter() - start)
            if not ok:
                errors.append(1)


threads = [threading.Thread(target=worker, args=(i,)) for i in range(CLIENTS)]
[t.start() for t in threads]
[t.join() for t in threads]
q = statistics.quantiles(lat, n=100)
print(
    json.dumps(
        {
            "clients": CLIENTS,
            "seconds": SECONDS,
            "requests": len(lat),
            "throughput_rps": round(len(lat) / SECONDS, 1),
            "error_rate": round(len(errors) / len(lat), 4),
            "latency_ms": {"p50": round(q[49] * 1000, 1), "p95": round(q[94] * 1000, 1), "p99": round(q[98] * 1000, 1)},
            "share_under_250ms": round(sum(1 for x in lat if x < 0.25) / len(lat), 4),
            "slo_latency_95pct_under_250ms_met": sum(1 for x in lat if x < 0.25) / len(lat) >= 0.95,
        },
        indent=2,
    )
)
