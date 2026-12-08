SHELL := /bin/bash
export PV_DB_PORT ?= 5434
export PV_DB_USER ?= prontovoila
# Test-only key: real deployments must set PV_SECRET_KEY themselves.
export PV_SECRET_KEY ?= test-only-key-never-used-in-production
.SHELLFLAGS := -euo pipefail -c

.PHONY: check lint types test migrate-check

check:
	set -euo pipefail; $(MAKE) lint
	set -euo pipefail; $(MAKE) types
	set -euo pipefail; $(MAKE) test

lint:
	set -euo pipefail; uv run ruff check .
	set -euo pipefail; uv run ruff format --check .

types:
	set -euo pipefail; uv run mypy config accounts

test:
	set -euo pipefail; uv run pytest
