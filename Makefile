.PHONY: install run chat-id format format-check lint test

install:
	uv sync

run:
	uv run --env-file .env python -m layz

chat-id:
	uv run --env-file .env python -m layz.chat_id

format:
	uv run ruff format .

format-check:
	uv run ruff format --check .

lint:
	uv run ruff check .

test:
	uv run pytest
