"""Background checker: probes due monitors, records results, opens/resolves incidents."""
import time

import httpx
import psycopg
from prometheus_client import Counter, Gauge, Histogram, start_http_server

from . import config, db, logs
from .incidents import decide

log = logs.setup("pulzus.worker")

CHECKS = Counter("pulzus_checks_total", "Checks performed", ["result"])
CHECK_LATENCY = Histogram("pulzus_check_duration_seconds", "Probe latency")
OPEN_INCIDENTS = Gauge("pulzus_open_incidents", "Currently open incidents")
LAST_CYCLE = Gauge("pulzus_worker_last_cycle_timestamp_seconds", "Last successful loop")
DB_ERRORS = Counter("pulzus_worker_db_errors_total", "Database errors in the worker loop")

CLAIM_SQL = """
UPDATE monitors SET next_check_at = now() + make_interval(secs => interval_s)
WHERE id IN (
    SELECT id FROM monitors WHERE next_check_at <= now()
    ORDER BY next_check_at LIMIT 20 FOR UPDATE SKIP LOCKED
)
RETURNING id, url, status, consecutive_failures
"""


def probe(client: httpx.Client, url: str) -> tuple[bool, int | None, int, str | None]:
    start = time.perf_counter()
    try:
        resp = client.get(url)
        ok, code, err = resp.status_code < 500, resp.status_code, None
        if not ok:
            err = f"HTTP {resp.status_code}"
    except httpx.HTTPError as exc:
        ok, code, err = False, None, type(exc).__name__
    elapsed = time.perf_counter() - start
    CHECK_LATENCY.observe(elapsed)
    return ok, code, int(elapsed * 1000), err


def run_cycle(conn: psycopg.Connection, client: httpx.Client) -> int:
    with conn.transaction():
        due = conn.execute(CLAIM_SQL).fetchall()
    for monitor_id, url, status, failures in due:
        ok, code, latency_ms, err = probe(client, url)
        CHECKS.labels("ok" if ok else "fail").inc()
        d = decide(ok, status, failures, config.FAILURE_THRESHOLD)
        with conn.transaction():
            conn.execute(
                "INSERT INTO checks (monitor_id, ok, status_code, latency_ms, error) "
                "VALUES (%s, %s, %s, %s, %s)",
                (monitor_id, ok, code, latency_ms, err),
            )
            conn.execute(
                "UPDATE monitors SET status = %s, consecutive_failures = %s WHERE id = %s",
                (d.status, d.consecutive_failures, monitor_id),
            )
            if d.open_incident:
                conn.execute(
                    "INSERT INTO incidents (monitor_id, cause) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                    (monitor_id, err or "unknown"),
                )
                logs.event(log, "incident opened", monitor_id=monitor_id, cause=err)
            if d.resolve_incident:
                conn.execute(
                    "UPDATE incidents SET resolved_at = now() WHERE monitor_id = %s AND resolved_at IS NULL",
                    (monitor_id,),
                )
                logs.event(log, "incident resolved", monitor_id=monitor_id)
    OPEN_INCIDENTS.set(conn.execute("SELECT count(*) FROM incidents WHERE resolved_at IS NULL").fetchone()[0])
    return len(due)


def main() -> None:
    start_http_server(config.WORKER_METRICS_PORT)
    client = httpx.Client(timeout=config.CHECK_TIMEOUT_SECONDS, follow_redirects=True)
    conn = None
    while True:
        try:
            if conn is None or conn.closed:
                conn = db.connect()
                db.migrate(conn)
                logs.event(log, "worker connected")
            run_cycle(conn, client)
            LAST_CYCLE.set_to_current_time()
        except psycopg.OperationalError as exc:
            # Recovery path: drop the connection, back off, reconnect on next loop.
            DB_ERRORS.inc()
            logs.event(log, "database error, reconnecting", error=str(exc).splitlines()[0] if str(exc) else "")
            if conn is not None:
                conn.close()
            conn = None
            time.sleep(2)
        time.sleep(config.WORKER_POLL_SECONDS)


if __name__ == "__main__":
    main()
