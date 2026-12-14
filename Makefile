.PHONY: check lint test format

check: lint test

lint:
	uv run ruff check src tests
	uv run ruff format --check src tests
	uv run mypy
	uv run lint-imports

test:
	uv run pytest --cov=htma --cov-report=term-missing --cov-fail-under=90

format:
	uv run ruff format src tests
	uv run ruff check --fix src tests
