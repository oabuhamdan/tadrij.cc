# syntax=docker/dockerfile:1
# The Tadrij API image (spec feature 4 "API image"): runtime dependencies only, non-root,
# no secret baked in (every setting comes from the environment at start).

FROM python:3.12-slim AS build
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /src
COPY pyproject.toml ./
COPY app ./app
# A non-editable install of the package and its runtime dependencies (no dev extras).
RUN python -m venv /opt/venv && /opt/venv/bin/pip install .

FROM python:3.12-slim
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production \
    WEB_CONCURRENCY=2 \
    FORWARDED_ALLOW_IPS=*
# Arabic shaping for share previews (Pillow's RAQM layout loads FriBiDi) and the font file.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libfribidi0 fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
RUN groupadd --system --gid 10001 tadrij \
    && useradd --system --uid 10001 --gid tadrij --no-create-home --shell /usr/sbin/nologin tadrij
WORKDIR /srv
COPY --from=build /opt/venv /opt/venv
# Migrations run from here (`alembic upgrade head`, the compose `migrate` service).
COPY alembic.ini ./
COPY migrations ./migrations
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=4s --start-period=10s --retries=3 \
  CMD ["python", "-c", "import urllib.request,sys; sys.exit(urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3).status != 200)"]
# Workers from WEB_CONCURRENCY; client address and scheme from the web proxy's headers
# (FORWARDED_ALLOW_IPS: the API has no published port, only the web proxy reaches it).
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--no-access-log", "--no-server-header"]
