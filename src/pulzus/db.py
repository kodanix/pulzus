"""Database connection and idempotent schema setup."""

from importlib import resources

import psycopg

from . import config

MIGRATION_LOCK_ID = 7_310_001


def connect() -> psycopg.Connection:
    return psycopg.connect(config.database_dsn(), autocommit=True)


def migrate(conn: psycopg.Connection) -> None:
    # Advisory lock: api and worker may start together; only one applies the schema.
    sql = resources.files("pulzus").joinpath("schema.sql").read_text()
    with conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_lock(%s)", (MIGRATION_LOCK_ID,))
        try:
            cur.execute(sql)
        finally:
            cur.execute("SELECT pg_advisory_unlock(%s)", (MIGRATION_LOCK_ID,))
