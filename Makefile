check:
	uv run ruff check src tests
	uv run pytest -q

test:
	uv run pytest -q

lint:
	uv run ruff check src tests
