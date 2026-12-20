# Short names for the checks. Run from the repo root, e.g. `make lint`.
.PHONY: lint test e2e check

# Backend: Ruff (missing types) and mypy (type check)
lint:
	docker compose run --rm --build backend sh -c "ruff check . && mypy ."

# Backend: unit tests
test:
	docker compose run --rm --build backend pytest

# Frontend and backend together, in a browser (see the README for one-time setup)
e2e:
	cd frontend && npm run test:e2e

# Lint, then unit tests
check: lint test
