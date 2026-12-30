# MuleTrace AI — Lightweight Cloud Demo Backend
# Build from repository root after running: python cloud/prepare.py
# DO NOT bundle the full 3.3 GB offline data/ directory.

FROM python:3.11-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /wheels
COPY cloud/requirements.txt ./requirements.txt
RUN pip wheel --wheel-dir=/wheels -r requirements.txt

FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MULE_MODE=cloud \
    MULE_DB=/srv/muletrace/state/cloud.sqlite \
    MULE_SUBSET_MANIFEST=/app/subset.json \
    MULE_DUCKDB_MEMORY_LIMIT=256MB \
    MULE_DUCKDB_THREADS=1 \
    MULE_DUCKDB_TEMP_DIR=/tmp/muletrace-spill \
    MULE_TRUST_PROXY=true \
    MULE_FORCE_HTTPS=true \
    MULE_COOKIE_SECURE=true \
    MULE_COOKIE_SAMESITE=lax \
    COPILOT_PROVIDER=local \
    COPILOT_ALLOW_CLOUD_LLM=false \
    PORT=8000

RUN groupadd --system --gid 10001 muletrace \
    && useradd --system --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin muletrace \
    && mkdir -p /app /srv/muletrace/state /tmp/muletrace-state /tmp/muletrace-spill \
    && chown -R muletrace:muletrace /srv/muletrace /tmp/muletrace-state /tmp/muletrace-spill

COPY --from=builder /wheels /wheels
COPY cloud/requirements.txt /tmp/requirements.txt
RUN pip install --no-index --find-links=/wheels -r /tmp/requirements.txt \
    && rm -rf /wheels /tmp/requirements.txt

WORKDIR /app

# Application code & configs
COPY --chown=muletrace:muletrace backend/__init__.py /app/backend/__init__.py
COPY --chown=muletrace:muletrace backend/app /app/backend/app
COPY --chown=muletrace:muletrace src /app/src
COPY --chown=muletrace:muletrace configs /app/configs
COPY --chown=muletrace:muletrace cloud/verify_bundle.py /app/cloud/verify_bundle.py
COPY --chown=muletrace:muletrace cloud/backup_restore.py /app/cloud/backup_restore.py

# Lightweight verified synthetic cloud subset (~12.7 MiB)
COPY --chown=muletrace:muletrace .cloud-data/data /app/data
COPY --chown=muletrace:muletrace .cloud-data/artifacts /app/artifacts
COPY --chown=muletrace:muletrace .cloud-data/reports /app/reports
COPY --chown=muletrace:muletrace .cloud-data/docs /app/docs
COPY --chown=muletrace:muletrace .cloud-data/subset.json /app/subset.json

RUN python /app/cloud/verify_bundle.py --root /app

USER muletrace
EXPOSE 8000

VOLUME ["/srv/muletrace/state"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os,urllib.request; p=os.getenv('PORT','8000'); urllib.request.urlopen(f'http://127.0.0.1:{p}/api/v1/health', timeout=4).read()" || exit 1

CMD ["sh", "-c", "exec uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --no-access-log --proxy-headers --forwarded-allow-ips=*"]
