"""Restore drill, run in phases by `pulzus.sh restore-drill`:
seed -> (backup) -> lose -> (restore) -> verify. Proves a backup brings lost data back."""
import os

import pytest

from test_flows import client

PHASE = os.environ.get("PHASE")
MARK = "restore-drill-monitor"


def _mine():
    return [m for m in client.get("/monitors").json() if m["name"] == MARK]


@pytest.mark.skipif(PHASE != "seed", reason="run by pulzus.sh restore-drill")
def test_seed():
    for m in _mine():
        client.delete(f"/monitors/{m['id']}")
    r = client.post("/monitors", json={"name": MARK, "url": "http://target:8080/", "interval_s": 60})
    assert r.status_code == 201


@pytest.mark.skipif(PHASE != "lose", reason="run by pulzus.sh restore-drill")
def test_simulated_data_loss():
    for m in _mine():
        assert client.delete(f"/monitors/{m['id']}").status_code == 204
    assert _mine() == []


@pytest.mark.skipif(PHASE != "verify", reason="run by pulzus.sh restore-drill")
def test_data_is_back_after_restore():
    restored = _mine()
    assert len(restored) == 1 and restored[0]["url"] == "http://target:8080/"
