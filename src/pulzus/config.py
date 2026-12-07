"""Runtime configuration from environment variables. No secret has a default."""

import os
from pathlib import Path


def _read_secret(name: str) -> str:
    # Prefer *_FILE (Docker/Kubernetes secret mount) over a plain variable.
    file_path = os.environ.get(f"{name}_FILE")
    if file_path:
        return Path(file_path).read_text().strip()
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"{name} or {name}_FILE must be set")
    return value


def database_dsn() -> str:
    return (
        f"host={os.environ.get('DB_HOST', 'db')} "
        f"port={os.environ.get('DB_PORT', '5432')} "
        f"dbname={os.environ.get('DB_NAME', 'pulzus')} "
        f"user={os.environ.get('DB_USER', 'pulzus')} "
        f"password={_read_secret('DB_PASSWORD')} "
        f"connect_timeout=3"
    )


FAILURE_THRESHOLD = int(os.environ.get("FAILURE_THRESHOLD", "3"))
CHECK_TIMEOUT_SECONDS = float(os.environ.get("CHECK_TIMEOUT_SECONDS", "2"))
WORKER_POLL_SECONDS = float(os.environ.get("WORKER_POLL_SECONDS", "1"))
WORKER_METRICS_PORT = int(os.environ.get("WORKER_METRICS_PORT", "9100"))
MIN_INTERVAL_SECONDS = int(os.environ.get("MIN_INTERVAL_SECONDS", "2"))
