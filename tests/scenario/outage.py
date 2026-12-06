"""Observability scenario: steady traffic, a 60 s outage of the monitored target, recovery.
Prints one JSON document with SLI values, alerts and incident data sampled from Prometheus
and the API, so the result can be stored as evidence. Run by `pulzus.sh observe`."""
import json
import time

import httpx

API, PROM, TARGET = "http://api:8080", "http://prometheus:9090", "http://target:8080"
api = httpx.Client(base_url=API, timeout=5)
QUERIES = {
    "api_availability": "pulzus:api_availability:ratio_rate5m",
    "api_latency_good": "pulzus:api_latency_good:ratio_rate5m",
    "worker_staleness_s": "pulzus:worker_staleness_seconds",
    "check_failure_ratio": "pulzus:check_failure:ratio_rate5m",
    "open_incidents": "pulzus_open_incidents",
    "checks_total": "sum by (result) (pulzus_checks_total)",
}


def prom(q):
    r = httpx.get(f"{PROM}/api/v1/query", params={"query": q}, timeout=5).json()
    return [{"labels": s["metric"], "value": float(s["value"][1])} for s in r["data"]["result"]]


def sample(label):
    alerts = httpx.get(f"{PROM}/api/v1/alerts", timeout=5).json()["data"]["alerts"]
    return {
        "phase": label,
        "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sli": {k: prom(q) for k, q in QUERIES.items()},
        "alerts": [{"name": a["labels"]["alertname"], "state": a["state"]} for a in alerts],
    }


def traffic(seconds):
    end = time.time() + seconds
    while time.time() < end:
        for path in ("/monitors", "/incidents"):
            try:
                api.get(path)
            except httpx.HTTPError:
                pass  # failures are what the SLIs must show
        time.sleep(0.2)


def main():
    httpx.post(f"{TARGET}/admin/recover", timeout=5)
    mid = api.post("/monitors", json={"name": "observe-demo", "url": f"{TARGET}/", "interval_s": 2}).json()["id"]
    out = {"monitor_id": mid, "samples": []}
    traffic(30)
    out["samples"].append(sample("baseline"))
    httpx.post(f"{TARGET}/admin/fail", timeout=5)
    traffic(60)
    out["samples"].append(sample("target outage (60 s)"))
    httpx.post(f"{TARGET}/admin/recover", timeout=5)
    traffic(30)
    out["samples"].append(sample("after recovery"))
    out["incidents"] = [i for i in api.get("/incidents").json() if i["monitor_id"] == mid]
    out["monitor"] = api.get(f"/monitors/{mid}").json()
    print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    main()
