# MuleTrace AI — Lightweight Cloud Demo Backend
# Build from repository root after running: python cloud/prepare.py
# DO NOT bundle the full 3.3 GB offline data/ directory.

FROM python:3.11-slim-bookworm AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /wheels
COPY cloud/requirements.txt ./requirements.txt
RUN pip wheel --wheel-dir=/wheels -r requirements.txt

FROM python:3.11-slim-bookworm AS runtime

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

RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core && rm -rf /var/lib/apt/lists/*

RUN groupadd --system --gid 10001 muletrace \
    && useradd --system --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin muletrace \
    && mkdir -p /app /srv/muletrace/state /tmp/muletrace-state /tmp/muletrace-spill \
    && chown -R muletrace:muletrace /srv/muletrace /tmp/muletrace-state /tmp/muletrace-spill

RUN --mount=type=bind,from=builder,source=/wheels,target=/wheels pip install --no-index --find-links=/wheels -r /wheels/requirements.txt
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
COPY cloud/serve.py /app/cloud/serve.py
COPY cloud/predeploy_backup.py /app/cloud/predeploy_backup.py

WORKDIR /app

# Application code & configs
COPY backend/__init__.py /app/backend/__init__.py
COPY backend/app /app/backend/app
COPY src /app/src
COPY configs /app/configs
COPY cloud/verify_bundle.py /app/cloud/verify_bundle.py
COPY cloud/backup_restore.py /app/cloud/backup_restore.py

# Lightweight verified synthetic cloud subset (~12.7 MiB)
COPY .cloud-data/data /app/data
COPY .cloud-data/artifacts /app/artifacts
COPY .cloud-data/reports /app/reports
COPY .cloud-data/docs /app/docs
COPY .cloud-data/subset.json /app/subset.json

RUN python /app/cloud/verify_bundle.py --root /app


EXPOSE 8000

VOLUME ["/srv/muletrace/state"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os,urllib.request; p=os.getenv('PORT','8000'); urllib.request.urlopen(f'http://127.0.0.1:{p}/api/v1/health', timeout=4).read()" || exit 1

CMD ["python", "/app/cloud/serve.py"]
