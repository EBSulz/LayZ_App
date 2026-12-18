"""Exports the public website, the home page and the manuals, as plain files for GitHub Pages.

LayZ runs on each person's computer, so the website has no control panel: where the local
site opens the panel, the public one offers the downloads for Mac and Windows.

Usage: python -m layz.site_export OUT_DIR
"""

import re
import shutil
import sys
from pathlib import Path

from layz.ui.site import (
    DOCS_DIR,
    MANUALS,
    MANUALS_DIR,
    STATIC_DIR,
    NavLinks,
    manual_page,
    site_page,
)

REPO_URL = "https://github.com/EBSulz/LayZ_App"
MAC_DOWNLOAD_URL = f"{REPO_URL}/releases/latest/download/LayZ.dmg"
WINDOWS_DOWNLOAD_URL = f"{REPO_URL}/releases/latest/download/LayZ.exe"
# GitHub Pages serves a project's site under the project's name.
BASE_PATH = "/LayZ_App"

PUBLIC_NAV_LINKS: NavLinks = (
    ("home", "/", "Início"),
    ("manuals", "/manuais", "Manuais"),
    ("download", "/#baixar", "Baixar"),
)
PANEL_BUTTON = '<a class="button primary" href="/app">Abrir o Painel</a>'
DOWNLOAD_BUTTONS = (
    f'<a class="button primary" href="{MAC_DOWNLOAD_URL}">Baixar para Mac</a>\n'
    f'        <a class="button primary" href="{WINDOWS_DOWNLOAD_URL}">Baixar para Windows</a>'
)


def export_site(out_dir: Path, base_path: str = BASE_PATH) -> None:
    shutil.rmtree(out_dir, ignore_errors=True)
    pages = {
        "index.html": site_page("home.html", "home", PUBLIC_NAV_LINKS),
        "manuais/index.html": site_page("manuals.html", "manuals", PUBLIC_NAV_LINKS),
        **{
            f"manuais/{slug}.html": manual_page(manual, PUBLIC_NAV_LINKS)
            for slug, manual in MANUALS.items()
        },
    }
    for path, page in pages.items():
        target = out_dir / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(public_page(page, base_path), encoding="utf-8")

    shutil.copytree(STATIC_DIR, out_dir / "static")
    shutil.copy(MANUALS_DIR / "guide.css", out_dir / "manuais" / "guide.css")
    shutil.copytree(MANUALS_DIR / "images", out_dir / "manuais" / "images")
    for slug, manual in MANUALS.items():
        shutil.copy(DOCS_DIR / manual.pdf, out_dir / "manuais" / f"{slug}.pdf")


def public_page(page: str, base_path: str) -> str:
    page = page.replace(PANEL_BUTTON, DOWNLOAD_BUTTONS)
    if 'href="/app"' in page:
        raise ValueError("A link to the control panel would be broken on the public website.")
    page = page.replace(
        '<html lang="pt-BR" data-site="local">', '<html lang="pt-BR" data-site="public">'
    )
    # Static hosting has no routes: each manual is a file, and the manuals tab is a folder.
    for slug in MANUALS:
        page = page.replace(f'href="/manuais/{slug}"', f'href="/manuais/{slug}.html"')
    page = page.replace('href="/manuais"', 'href="/manuais/"')
    return re.sub(r'(href|src)="/(?!/)', rf'\1="{base_path}/', page)


if __name__ == "__main__":
    export_site(Path(sys.argv[1]))
    print(f"Public website written to {sys.argv[1]}.")
