CREATE TABLE IF NOT EXISTS monitors (
    id            BIGSERIAL PRIMARY KEY,
    name          TEXT NOT NULL,
    url           TEXT NOT NULL,
    interval_s    INTEGER NOT NULL CHECK (interval_s >= 1),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    next_check_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    consecutive_failures INTEGER NOT NULL DEFAULT 0,
    status        TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','up','down'))
);

CREATE TABLE IF NOT EXISTS checks (
    id          BIGSERIAL PRIMARY KEY,
    monitor_id  BIGINT NOT NULL REFERENCES monitors(id) ON DELETE CASCADE,
    checked_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    ok          BOOLEAN NOT NULL,
    status_code INTEGER,
    latency_ms  INTEGER,
    error       TEXT
);
CREATE INDEX IF NOT EXISTS checks_monitor_time ON checks (monitor_id, checked_at DESC);

CREATE TABLE IF NOT EXISTS incidents (
    id          BIGSERIAL PRIMARY KEY,
    monitor_id  BIGINT NOT NULL REFERENCES monitors(id) ON DELETE CASCADE,
    opened_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    resolved_at TIMESTAMPTZ,
    cause       TEXT NOT NULL
);
-- At most one open incident per monitor, enforced by the database, not by code.
CREATE UNIQUE INDEX IF NOT EXISTS incidents_one_open
    ON incidents (monitor_id) WHERE resolved_at IS NULL;
