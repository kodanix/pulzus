# One image, three roles (api, worker, demo target); the command selects the role.
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
# Apply Debian security updates at build time; the CI scan gate fails on fixable HIGH/CRITICAL.
RUN apt-get update && apt-get upgrade -y --no-install-recommends && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ ./src/
ENV PYTHONPATH=/app/src
RUN useradd --uid 10001 --no-create-home pulzus
USER 10001
EXPOSE 8080
CMD ["uvicorn", "pulzus.api:app", "--host", "0.0.0.0", "--port", "8080"]

FROM base AS test
USER root
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY tests/ ./tests/
COPY ruff.toml ./
USER 10001
CMD ["pytest", "-q", "-p", "no:cacheprovider", "tests/unit"]
