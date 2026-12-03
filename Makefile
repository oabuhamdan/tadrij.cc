SHELL := /bin/bash
.SHELLFLAGS := -o pipefail -ec
.DEFAULT_GOAL := help

# Slot 0..4 isolates test and e2e databases and ports between parallel pipelines (CLAUDE.md).
SLOT ?= 0
ifeq ($(filter $(SLOT),0 1 2 3 4),)
$(error SLOT must be 0 to 4, got '$(SLOT)')
endif

VENV := backend/.venv
PY := $(CURDIR)/$(VENV)/bin
# The design's sample instant (ADR 0004); check-backend and e2e freeze the app clock here.
FROZEN_NOW := 2026-10-20T17:00:00+03:00
FROZEN_TZ := Asia/Amman
TEST_DB := masar_test_$(SLOT)
TEST_DB_PREFIX := masar_test_
E2E_DB_PREFIX := masar_e2e_
FE_BIN := $(CURDIR)/frontend/node_modules/.bin
API_SCHEMA := src/api/schema.ts
# e2e runs on slot-local ports and database, independent of `make dev` (CLAUDE.md "Parallel work").
E2E_DB := masar_e2e_$(SLOT)
E2E_API_PORT := 820$(SLOT)
E2E_WEB_PORT := 530$(SLOT)
# Extra Playwright arguments, e.g. `make e2e SLOT=1 E2E_ARGS="e2e/home.spec.ts"`.
E2E_ARGS ?=

# Export .env into a recipe without overriding variables already set in the environment.
load_env = [ -f .env ] || cp .env.example .env; \
  while IFS= read -r line || [ -n "$$line" ]; do \
    case "$$line" in ''|[\#]*) continue;; esac; key=$${line%%=*}; \
    [ -n "$${!key+x}" ] || export "$$line"; \
  done < .env;

.PHONY: help env db-up setup migrate seed db-reset check-backend gen-api check-frontend e2e dev \
  check audit deploy-check load-check backup-check

help:
	@echo "Targets: env db-up setup dev migrate seed db-reset check-backend gen-api check-frontend e2e check audit deploy-check load-check backup-check (SLOT=$(SLOT)); see CLAUDE.md"

# Append keys that .env.example gained since .env was copied (never edits a value).
env:
	@[ -f .env ] || { cp .env.example .env; echo "created .env from .env.example"; }
	@[ -z "$$(tail -c1 .env)" ] || echo >> .env
	@grep -E '^[A-Z_][A-Z0-9_]*=' .env.example | while IFS= read -r line; do \
	  key=$${line%%=*}; grep -q "^$$key=" .env || { echo "$$line" >> .env; echo "added $$key to .env"; }; \
	done

# Start the shared dev Postgres container (127.0.0.1:5434) and wait until it is healthy.
db-up: env
	@docker compose --env-file .env up -d --wait db

# Bring a clean checkout to a migrated, seeded, installed state. Idempotent.
setup: env db-up
	@[ -x $(VENV)/bin/python ] || python3.12 -m venv $(VENV)
	@$(PY)/pip install -q --upgrade pip
	@$(PY)/pip install -q -e "backend[dev]"
	@$(load_env) cd backend && $(PY)/python -m app.core.db_admin ensure \
	  --refuse-prefix $(TEST_DB_PREFIX) --refuse-prefix $(E2E_DB_PREFIX)
	@[ frontend/node_modules/.package-lock.json -nt frontend/package-lock.json ] \
	  || (cd frontend && npm ci --no-audit --no-fund)
	@$(MAKE) --no-print-directory migrate seed

migrate: env
	@$(load_env) cd backend && $(PY)/alembic upgrade head

seed: env
	@$(load_env) cd backend && $(PY)/python -m app.seed

# Drop, recreate, migrate and re-seed the dev database (refuses test and e2e database names).
db-reset: env db-up
	@$(load_env) cd backend && $(PY)/python -m app.core.db_admin recreate \
	  --refuse-prefix $(TEST_DB_PREFIX) --refuse-prefix $(E2E_DB_PREFIX)
	@$(MAKE) --no-print-directory migrate seed

# Lint, format check, strict types, tests on the throw-away database masar_test_$(SLOT).
check-backend: env db-up
	@$(load_env) export MASAR_ENV=test MASAR_NOW=$(FROZEN_NOW) MASAR_TZ=$(FROZEN_TZ) MAIL_BACKEND=memory \
	  WEB_SHELL_URL=http://127.0.0.1:9/index.html \
	  MASAR_TEST_DATABASE_URL="$${DATABASE_URL%/*}/$(TEST_DB)"; \
	cd backend && $(PY)/ruff check . && $(PY)/ruff format --check . && $(PY)/mypy && $(PY)/pytest

# Migrate and seed the dev database, then the API on API_PORT (reload) and Vite on WEB_PORT
# proxying /api, with the design preview (/design-system) on; Ctrl-C stops both. Real clock.
dev: migrate seed
	@$(load_env) trap 'kill 0' EXIT; \
	(cd backend && $(PY)/uvicorn app.main:app --reload --host 127.0.0.1 --port "$$API_PORT") & \
	(cd frontend && VITE_DESIGN_PREVIEW=1 $(FE_BIN)/vite) & \
	wait

# Regenerate the frontend API types from the backend's OpenAPI document (no server needed).
gen-api: env
	@$(load_env) tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; \
	(cd backend && $(PY)/python -m app.core.openapi "$$tmp/openapi.json"); \
	cd frontend && $(FE_BIN)/openapi-typescript "$$tmp/openapi.json" -o $(API_SCHEMA) --alphabetize >/dev/null; \
	echo "wrote frontend/$(API_SCHEMA)"

# ESLint, Stylelint, tsc, Vitest, vite build, then the API-types drift check.
check-frontend: env
	@cd frontend && $(FE_BIN)/eslint . --max-warnings 0 && $(FE_BIN)/stylelint "src/**/*.css" \
	  && $(FE_BIN)/tsc --noEmit -p tsconfig.json && $(FE_BIN)/vitest run && $(FE_BIN)/vite build
	@$(load_env) tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; \
	(cd backend && $(PY)/python -m app.core.openapi "$$tmp/openapi.json"); \
	cd frontend && $(FE_BIN)/openapi-typescript "$$tmp/openapi.json" -o "$$tmp/schema.ts" --alphabetize >/dev/null; \
	cmp -s "$$tmp/schema.ts" $(API_SCHEMA) \
	  || { echo "frontend/$(API_SCHEMA) is out of date with the backend API: run make gen-api"; exit 1; }

# Playwright on the installed Chrome against a fresh masar_e2e_$(SLOT), a frozen clock, the API on
# $(E2E_API_PORT) and the production build (vite preview, real CSP) on $(E2E_WEB_PORT), built with
# the design preview (/design-system) on so journeys can drive the shared components.
# Auth and write throttling are lifted: the frozen clock keeps every request in one minute, so
# the limits would count the whole run (pytest tests them).
e2e: env db-up
	@$(load_env) export DATABASE_URL="$${DATABASE_URL%/*}/$(E2E_DB)" MASAR_ENV=test MAIL_BACKEND=memory \
	  MASAR_NOW=$(FROZEN_NOW) MASAR_TZ=$(FROZEN_TZ) API_PORT=$(E2E_API_PORT) WEB_PORT=$(E2E_WEB_PORT) \
	  CORS_ORIGINS=http://127.0.0.1:$(E2E_WEB_PORT) \
	  WEB_SHELL_URL=http://127.0.0.1:$(E2E_WEB_PORT)/index.html \
	  AUTH_ATTEMPTS_PER_MINUTE=1000 SIGN_IN_PER_EMAIL_PER_MINUTE=1000 RATE_LIMIT_WRITES_PER_MINUTE=1000 RATE_LIMIT_ACCOUNT_WRITES_PER_MINUTE=1000; \
	cd backend && $(PY)/python -m app.core.db_admin recreate --require-prefix $(E2E_DB_PREFIX) \
	  && $(PY)/alembic upgrade head && $(PY)/python -m app.seed \
	  && cd ../frontend && VITE_DESIGN_PREVIEW=1 $(FE_BIN)/vite build --logLevel warn \
	  && $(FE_BIN)/playwright test $(E2E_ARGS)

# check-backend, check-frontend and e2e in order on slot $(SLOT), stopping at the first failure.
check:
	@$(MAKE) --no-print-directory check-backend SLOT=$(SLOT)
	@$(MAKE) --no-print-directory check-frontend SLOT=$(SLOT)
	@$(MAKE) --no-print-directory e2e SLOT=$(SLOT)

# Dependency audit: pip-audit on the backend environment (any known vulnerability fails), then
# npm audit (high or critical fails; a dev-only advisory passes only while it is a reviewed,
# unexpired entry of frontend/audit-exceptions.json, see frontend/scripts/audit-gate.ts).
audit:
	@$(PY)/pip-audit --skip-editable --progress-spinner off
	@cd frontend && node scripts/npm-audit.ts

DEPLOY_COMPOSE := docker compose -f deploy/docker-compose.yml --env-file deploy/.env.example
# Validate the production compose file, build both images, and test the web image's rendered
# nginx config (on the image compose resolved, so MASAR_WEB_IMAGE is honoured). Run by CI; pipelines skip it (slow, needs Docker builds).
deploy-check:
	@$(DEPLOY_COMPOSE) config --quiet
	@$(DEPLOY_COMPOSE) build --quiet
	@docker run --rm --read-only --tmpfs /tmp --env-file deploy/.env.example \
	  "$$($(DEPLOY_COMPOSE) config --format json | python3 -c 'import json,sys; print(json.load(sys.stdin)["services"]["web"]["image"])')" \
	  nginx -t -q -c /tmp/nginx/nginx.conf
	@echo "deploy-check: compose file valid, images built, nginx config valid"

# 20 concurrent clients for 10 s over the public and student reads against a throw-away API on
# $(E2E_API_PORT) and database $(E2E_DB) (frozen clock, same recipe as e2e); fails on any 5xx, 429
# or p95 above LOAD_P95_MS (default 500). Stops the API afterwards.
load-check: env db-up
	@$(load_env) export DATABASE_URL="$${DATABASE_URL%/*}/$(E2E_DB)" MASAR_ENV=test MAIL_BACKEND=memory \
	  MASAR_NOW=$(FROZEN_NOW) MASAR_TZ=$(FROZEN_TZ) API_PORT=$(E2E_API_PORT) \
	  AUTH_ATTEMPTS_PER_MINUTE=1000 SIGN_IN_PER_EMAIL_PER_MINUTE=1000; \
	cd backend && $(PY)/python -m app.core.db_admin recreate --require-prefix $(E2E_DB_PREFIX) \
	  && $(PY)/alembic upgrade head && $(PY)/python -m app.seed \
	  && { $(PY)/uvicorn app.main:app --host 127.0.0.1 --port $(E2E_API_PORT) --no-access-log >/dev/null 2>&1 & \
	  api=$$!; trap 'kill $$api 2>/dev/null; wait $$api 2>/dev/null || true' EXIT; \
	  for _ in $$(seq 60); do curl -fs http://127.0.0.1:$(E2E_API_PORT)/api/health >/dev/null && break; sleep 0.5; done; \
	  $(PY)/python -m tools.load_check http://127.0.0.1:$(E2E_API_PORT); }

# Round trip on the dev Postgres container using databases masar_test_$(SLOT) and its _restore
# scratch twin only: seed, dump, restore, compare row counts and the alembic head, clean up.
backup-check: env db-up
	@$(load_env) export DATABASE_URL="$${DATABASE_URL%/*}/$(TEST_DB)" MASAR_ENV=test MAIL_BACKEND=memory \
	  MASAR_NOW=$(FROZEN_NOW) MASAR_TZ=$(FROZEN_TZ); \
	cd backend && $(PY)/python -m app.core.db_admin recreate --require-prefix $(TEST_DB_PREFIX) \
	  && $(PY)/alembic upgrade head > /dev/null 2>&1 && $(PY)/python -m app.seed > /dev/null \
	  && cd .. && MASAR_COMPOSE_FILE=docker-compose.yml MASAR_COMPOSE_ENV_FILE=.env MASAR_DB_NAME=$(TEST_DB) \
	  deploy/backup-check.sh
