.PHONY: install run ui chat-id docs-pdf app dmg site format format-check lint test

install:
	uv sync

run:
	uv run --env-file .env python -m layz

ui:
	uv run python -m layz.ui

chat-id:
	uv run --env-file .env python -m layz.chat_id

# Renders the manuals to PDF with Google Chrome, which macOS has no default for. The site
# serves the same files (see MANUALS in layz/ui/site.py).
CHROME ?= /Applications/Google Chrome.app/Contents/MacOS/Google Chrome
MANUALS_DIR = docs/manuals
PRINT_PDF = "$(CHROME)" --headless=new --disable-gpu --no-pdf-header-footer

docs-pdf:
	$(PRINT_PDF) --print-to-pdf=docs/LayZ-Install-PT.pdf "file://$(CURDIR)/$(MANUALS_DIR)/install.html"
	$(PRINT_PDF) --print-to-pdf=docs/LayZ-Install-Windows-PT.pdf "file://$(CURDIR)/$(MANUALS_DIR)/install-windows.html"
	$(PRINT_PDF) --print-to-pdf=docs/LayZ-Getting-started-PT.pdf "file://$(CURDIR)/$(MANUALS_DIR)/getting-started.html"
	$(PRINT_PDF) --print-to-pdf=docs/LayZ-Telegram-setup-PT.pdf "file://$(CURDIR)/$(MANUALS_DIR)/telegram-pt.html"
	$(PRINT_PDF) --print-to-pdf=docs/LayZ-Telegram-setup-EN.pdf "file://$(CURDIR)/$(MANUALS_DIR)/telegram-en.html"
	$(PRINT_PDF) --print-to-pdf=docs/LayZ-Clicks-PT.pdf "file://$(CURDIR)/$(MANUALS_DIR)/clicks.html"
	$(PRINT_PDF) --print-to-pdf=docs/LayZ-FAQ-PT.pdf "file://$(CURDIR)/$(MANUALS_DIR)/faq.html"

# LayZ.app for Macs with Apple silicon, with Python and every package inside.
app:
	uv run pyinstaller packaging/LayZ-mac.spec --noconfirm --clean --distpath dist --workpath build/pyinstaller

# The download: a disk image with LayZ.app and a shortcut to Applications to drag it into.
dmg: app
	rm -rf build/dmg dist/LayZ.dmg
	mkdir -p build/dmg
	cp -R dist/LayZ.app build/dmg/
	ln -s /Applications build/dmg/Applications
	hdiutil create -volname LayZ -srcfolder build/dmg -format UDZO dist/LayZ.dmg

# The public website (home page and manuals) for GitHub Pages, in build/site.
site:
	uv run python -m layz.site_export build/site

format:
	uv run ruff format .

format-check:
	uv run ruff format --check .

lint:
	uv run ruff check .

test:
	uv run pytest
