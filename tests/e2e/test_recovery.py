"""Flow 4: database outage and recovery. Run in phases by `pulzus.sh drill`:
PHASE=down while the database is stopped, PHASE=up after it is started again."""
import os

import pytest

from test_flows import TARGET_PUBLIC, client, create, wait_for

PHASE = os.environ.get("PHASE")


@pytest.mark.skipif(PHASE != "down", reason="run by pulzus.sh drill")
def test_api_reports_not_ready_but_stays_alive():
    wait_for(lambda: client.get("/readyz").status_code == 503, "api not ready")
    assert client.get("/healthz").status_code == 200   # liveness stays up: no restart loop
    assert client.get("/monitors").status_code == 503  # clear error, not a hang or a 500


@pytest.mark.skipif(PHASE != "up", reason="run by pulzus.sh drill")
def test_service_recovers_without_restart():
    wait_for(lambda: client.get("/readyz").status_code == 200, "api ready again", timeout=60)
    mid = create(f"{TARGET_PUBLIC}/")
    wait_for(lambda: client.get(f"/monitors/{mid}").json()["status"] == "up", "worker recovered", timeout=60)
    client.delete(f"/monitors/{mid}")
