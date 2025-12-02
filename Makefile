.PHONY: install install-dev test coverage lint format run clean help

help:
	@echo "Available commands:"
	@echo "  make install      - Install runtime dependencies"
	@echo "  make install-dev  - Install dev dependencies (includes test tools)"
	@echo "  make test         - Run tests"
	@echo "  make coverage     - Run tests with coverage report"
	@echo "  make lint         - Run linter (ruff)"
	@echo "  make format       - Format code (ruff)"
	@echo "  make run          - Run the Streamlit app"
	@echo "  make clean        - Remove build artifacts and cache files"

install:
	uv sync

install-dev:
	uv sync --extra dev

test:
	uv run pytest

coverage:
	uv run pytest --cov=src/book_binding_tool --cov-report=term-missing --cov-report=html

lint:
	uv run ruff check src tests

format:
	uv run ruff format src tests
	uv run ruff check --fix src tests

run:
	uv run streamlit run src/book_binding_tool/app.py

clean:
	rm -rf __pycache__ .pytest_cache .coverage htmlcov .ruff_cache
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true

