.PHONY: install run ui chat-id docs-pdf format format-check lint test

install:
	uv sync

run:
	uv run --env-file .env python -m layz

ui:
	uv run python -m layz.ui

chat-id:
	uv run --env-file .env python -m layz.chat_id

# Renders the Telegram setup guides to PDF with Google Chrome, which macOS has no default for.
CHROME ?= /Applications/Google Chrome.app/Contents/MacOS/Google Chrome
GUIDE_DIR = docs/telegram-setup

docs-pdf:
	"$(CHROME)" --headless=new --disable-gpu --no-pdf-header-footer \
		--print-to-pdf=docs/LayZ-Telegram-setup-EN.pdf "file://$(CURDIR)/$(GUIDE_DIR)/en.html"
	"$(CHROME)" --headless=new --disable-gpu --no-pdf-header-footer \
		--print-to-pdf=docs/LayZ-Telegram-setup-PT.pdf "file://$(CURDIR)/$(GUIDE_DIR)/pt.html"

format:
	uv run ruff format .

format-check:
	uv run ruff format --check .

lint:
	uv run ruff check .

test:
	uv run pytest
