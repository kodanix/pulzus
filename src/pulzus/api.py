"""HTTP API: register monitors, read check history and incidents."""

import time
from contextlib import asynccontextmanager
from urllib.parse import urlparse

import psycopg
from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from psycopg.rows import dict_row
from pydantic import BaseModel, Field, field_validator

from . import config, db, logs

log = logs.setup("pulzus.api")

REQUESTS = Counter("pulzus_http_requests_total", "API requests", ["method", "route", "code"])
LATENCY = Histogram(
    "pulzus_http_request_duration_seconds",
    "API latency",
    ["route"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5),
)


class MonitorIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    url: str = Field(max_length=500)
    interval_s: int = Field(default=30, le=3600)

    @field_validator("url")
    @classmethod
    def http_url(cls, v: str) -> str:
        parsed = urlparse(v)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("url must be an absolute http(s) URL")
        return v

    @field_validator("interval_s")
    @classmethod
    def min_interval(cls, v: int) -> int:
        if v < config.MIN_INTERVAL_SECONDS:
            raise ValueError(f"interval_s must be >= {config.MIN_INTERVAL_SECONDS}")
        return v


def _conn() -> psycopg.Connection:
    try:
        conn = db.connect()
    except psycopg.OperationalError as exc:
        logs.event(log, "database unavailable", error=str(exc).splitlines()[0])
        raise HTTPException(status_code=503, detail="database unavailable") from exc
    conn.row_factory = dict_row
    return conn


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Retry so the API survives starting before Postgres is ready.
    for attempt in range(30):
        try:
            with db.connect() as conn:
                db.migrate(conn)
            logs.event(log, "schema ready", attempt=attempt)
            break
        except psycopg.OperationalError:
            time.sleep(1)
    yield


app = FastAPI(title="Pulzus", version="0.1.0", lifespan=lifespan)


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    route = request.scope.get("route")
    path = route.path if route else "unmatched"
    if path != "/metrics":
        LATENCY.labels(path).observe(time.perf_counter() - start)
        REQUESTS.labels(request.method, path, str(response.status_code)).inc()
    return response


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    with _conn() as conn:
        conn.execute("SELECT 1")
    return {"status": "ready"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/monitors", status_code=201)
def create_monitor(body: MonitorIn):
    with _conn() as conn:
        row = conn.execute(
            "INSERT INTO monitors (name, url, interval_s) VALUES (%s, %s, %s) "
            "RETURNING id, name, url, interval_s, status, created_at",
            (body.name, body.url, body.interval_s),
        ).fetchone()
    logs.event(log, "monitor created", monitor_id=row["id"], url=body.url)
    return row


@app.get("/monitors")
def list_monitors():
    with _conn() as conn:
        return conn.execute(
            "SELECT id, name, url, interval_s, status, consecutive_failures FROM monitors ORDER BY id"
        ).fetchall()


@app.get("/monitors/{monitor_id}")
def get_monitor(monitor_id: int):
    with _conn() as conn:
        row = conn.execute(
            "SELECT m.id, m.name, m.url, m.interval_s, m.status, m.consecutive_failures, "
            "  (SELECT count(*) FROM checks c WHERE c.monitor_id = m.id) AS total_checks, "
            "  (SELECT round(100.0 * avg(c.ok::int), 2) FROM checks c "
            "     WHERE c.monitor_id = m.id AND c.checked_at > now() - interval '24 hours') AS uptime_24h "
            "FROM monitors m WHERE m.id = %s",
            (monitor_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="monitor not found")
    return row


@app.delete("/monitors/{monitor_id}", status_code=204)
def delete_monitor(monitor_id: int):
    with _conn() as conn:
        deleted = conn.execute("DELETE FROM monitors WHERE id = %s", (monitor_id,)).rowcount
    if not deleted:
        raise HTTPException(status_code=404, detail="monitor not found")
    return Response(status_code=204)


@app.get("/monitors/{monitor_id}/checks")
def list_checks(monitor_id: int, limit: int = 20):
    limit = max(1, min(limit, 200))
    with _conn() as conn:
        return conn.execute(
            "SELECT checked_at, ok, status_code, latency_ms, error FROM checks "
            "WHERE monitor_id = %s ORDER BY checked_at DESC LIMIT %s",
            (monitor_id, limit),
        ).fetchall()


@app.get("/incidents")
def list_incidents(open_only: bool = False):
    query = "SELECT id, monitor_id, opened_at, resolved_at, cause FROM incidents"
    if open_only:
        query += " WHERE resolved_at IS NULL"
    with _conn() as conn:
        return conn.execute(query + " ORDER BY id").fetchall()
