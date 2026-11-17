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

# Export .env into a recipe without overriding variables already set in the environment.
load_env = [ -f .env ] || cp .env.example .env; \
  while IFS= read -r line || [ -n "$$line" ]; do \
    case "$$line" in ''|[\#]*) continue;; esac; key=$${line%%=*}; \
    [ -n "$${!key+x}" ] || export "$$line"; \
  done < .env;

.PHONY: help env db-up setup migrate seed db-reset check-backend

help:
	@echo "Targets: env db-up setup migrate seed db-reset check-backend (SLOT=$(SLOT)); see CLAUDE.md"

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
	@$(load_env) export MASAR_ENV=test MASAR_NOW=$(FROZEN_NOW) MASAR_TZ=$(FROZEN_TZ) \
	  MASAR_TEST_DATABASE_URL="$${DATABASE_URL%/*}/$(TEST_DB)"; \
	cd backend && $(PY)/ruff check . && $(PY)/ruff format --check . && $(PY)/mypy && $(PY)/pytest
