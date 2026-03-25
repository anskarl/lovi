.PHONY: help install run lint format format-check typecheck test test-unit test-integration test-coverage check

help:
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-20s %s\n", $$1, $$2}'

install: ## Install all workspace dependencies
	uv sync --all-packages

run: ## Run the application
	uv run lovi

lint: ## Lint with ruff
	uv run ruff check .

format: ## Format code with ruff
	uv run ruff format .

format-check: ## Check formatting without writing changes
	uv run ruff format --check .

typecheck: ## Run mypy type checks
	uv run mypy .

test: ## Run the full test suite
	uv run pytest

test-unit: ## Run only unit tests
	uv run pytest tests/unit/ -v

test-integration: ## Run only integration tests
	uv run pytest tests/integration/ -v

test-coverage: ## Run tests with coverage report
	uv run pytest --cov --cov-report=term-missing

check: lint format-check typecheck ## Run lint, format check, and type check (pre-commit gate)
