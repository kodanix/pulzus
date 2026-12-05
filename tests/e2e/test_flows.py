"""End-to-end user flows against a running stack (Compose or Kubernetes).

Flow 1: register a monitor and see successful checks.
Flow 2 (error + recovery): the target fails -> incident opens -> target recovers -> incident resolves.
Flow 3: invalid input is rejected and nothing is stored.
Flow 4 (recovery) lives in test_recovery.py; `pulzus.sh drill` stops and starts the database around it.
"""
import os
import time
import uuid

import httpx
import pytest

API = os.environ.get("API_URL", "http://api:8080")
TARGET_PUBLIC = os.environ.get("TARGET_URL", "http://target:8080")
TARGET_ADMIN = os.environ.get("TARGET_ADMIN_URL", TARGET_PUBLIC)
TIMEOUT = float(os.environ.get("E2E_TIMEOUT", "40"))

client = httpx.Client(base_url=API, timeout=5)


def wait_for(predicate, what, timeout=TIMEOUT):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            last = predicate()
            if last:
                return last
        except httpx.HTTPError as exc:
            last = exc
        time.sleep(0.5)
    pytest.fail(f"timed out waiting for {what}; last={last!r}")


def create(url, interval=2):
    r = client.post("/monitors", json={"name": f"e2e-{uuid.uuid4().hex[:6]}", "url": url, "interval_s": interval})
    assert r.status_code == 201, r.text
    return r.json()["id"]


@pytest.fixture(autouse=True)
def target_healthy():
    httpx.post(f"{TARGET_ADMIN}/admin/recover", timeout=5)
    yield
    httpx.post(f"{TARGET_ADMIN}/admin/recover", timeout=5)


def test_flow1_register_and_observe_checks():
    wait_for(lambda: client.get("/readyz").status_code == 200, "api ready")
    mid = create(f"{TARGET_PUBLIC}/")
    wait_for(lambda: client.get(f"/monitors/{mid}").json()["status"] == "up", "monitor up")
    checks = client.get(f"/monitors/{mid}/checks").json()
    assert checks and checks[0]["ok"] is True and checks[0]["status_code"] == 200
    assert client.get(f"/monitors/{mid}").json()["uptime_24h"] is not None
    client.delete(f"/monitors/{mid}")


def test_flow2_outage_opens_and_recovery_resolves_incident():
    mid = create(f"{TARGET_PUBLIC}/")
    wait_for(lambda: client.get(f"/monitors/{mid}").json()["status"] == "up", "monitor up")

    httpx.post(f"{TARGET_ADMIN}/admin/fail", timeout=5)
    incident = wait_for(
        lambda: [i for i in client.get("/incidents", params={"open_only": True}).json() if i["monitor_id"] == mid],
        "incident opened",
    )
    assert incident[0]["cause"] == "HTTP 503"
    assert client.get(f"/monitors/{mid}").json()["status"] == "down"

    httpx.post(f"{TARGET_ADMIN}/admin/recover", timeout=5)
    wait_for(lambda: client.get(f"/monitors/{mid}").json()["status"] == "up", "monitor back up")
    mine = [i for i in client.get("/incidents").json() if i["monitor_id"] == mid]
    assert len(mine) == 1 and mine[0]["resolved_at"] is not None
    client.delete(f"/monitors/{mid}")


def test_flow3_invalid_input_rejected_and_not_stored():
    before = len(client.get("/monitors").json())
    for bad in ({"name": "x", "url": "ftp://nope"}, {"name": "", "url": "http://a.b"},
                {"name": "x", "url": "http://a.b", "interval_s": 1}):
        assert client.post("/monitors", json=bad).status_code == 422
    assert client.get("/monitors/999999").status_code == 404
    assert len(client.get("/monitors").json()) == before
