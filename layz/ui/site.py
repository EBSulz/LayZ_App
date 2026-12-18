"""The pages of the LayZ site: the top bar they share, and where each manual lives."""

from dataclasses import dataclass
from html import escape
from pathlib import Path

PAGES_DIR = Path(__file__).with_name("pages")
STATIC_DIR = Path(__file__).with_name("static")
DOCS_DIR = Path(__file__).resolve().parents[2] / "docs"
MANUALS_DIR = DOCS_DIR / "manuals"

# (section, path, label), in the order of the top bar.
NavLinks = tuple[tuple[str, str, str], ...]
NAV_LINKS: NavLinks = (
    ("home", "/", "Início"),
    ("app", "/app", "Painel"),
    ("manuals", "/manuais", "Manuais"),
)


@dataclass(frozen=True)
class Manual:
    page: str  # In docs/manuals, which is also what `make docs-pdf` prints.
    pdf: str  # In docs.


# Keyed by the slug in /manuais/<slug>. Only these files are ever served from docs.
MANUALS = {
    "instalar": Manual("install.html", "LayZ-Install-PT.pdf"),
    "instalar-windows": Manual("install-windows.html", "LayZ-Install-Windows-PT.pdf"),
    "primeiros-passos": Manual("getting-started.html", "LayZ-Getting-started-PT.pdf"),
    "telegram": Manual("telegram-pt.html", "LayZ-Telegram-setup-PT.pdf"),
    "telegram-en": Manual("telegram-en.html", "LayZ-Telegram-setup-EN.pdf"),
    "cliques": Manual("clicks.html", "LayZ-Clicks-PT.pdf"),
    "perguntas": Manual("faq.html", "LayZ-FAQ-PT.pdf"),
}


def site_page(file_name: str, section: str, nav_links: NavLinks = NAV_LINKS) -> str:
    return with_site_nav((PAGES_DIR / file_name).read_text(encoding="utf-8"), section, nav_links)


def manual_page(manual: Manual, nav_links: NavLinks = NAV_LINKS) -> str:
    return with_site_nav(
        (MANUALS_DIR / manual.page).read_text(encoding="utf-8"), "manuals", nav_links
    )


def with_site_nav(page: str, section: str, nav_links: NavLinks = NAV_LINKS) -> str:
    """Adds the top bar to a page, so the manuals in docs stay plain documents for print."""
    links = "".join(
        _nav_link(path, label, is_current=name == section) for name, path, label in nav_links
    )
    nav = f'<nav class="site-nav" aria-label="LayZ"><a class="brand" href="/">LayZ</a>{links}</nav>'
    stylesheet = '<link rel="stylesheet" href="/static/nav.css">'
    return page.replace("</head>", f"{stylesheet}\n</head>", 1).replace(
        "<body>", f"<body>\n{nav}", 1
    )


def _nav_link(path: str, label: str, *, is_current: bool) -> str:
    current = ' aria-current="page"' if is_current else ""
    return f'<a href="{path}"{current}>{escape(label)}</a>'
