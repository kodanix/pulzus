"""Demo site whose outage can be toggled; used locally and in staging only."""

from fastapi import FastAPI, Response

app = FastAPI(title="Pulzus demo target")
state = {"healthy": True}


@app.get("/")
def root():
    if not state["healthy"]:
        return Response("simulated outage", status_code=503)
    return {"ok": True}


@app.post("/admin/fail")
def fail():
    state["healthy"] = False
    return state


@app.post("/admin/recover")
def recover():
    state["healthy"] = True
    return state
