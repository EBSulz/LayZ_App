import re
from pathlib import Path

import pytest

from layz.site_export import BASE_PATH, MAC_DOWNLOAD_URL, WINDOWS_DOWNLOAD_URL, export_site

LINK = re.compile(r'(?:href|src)="([^"#]+)')


@pytest.fixture(scope="module")
def site(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out_dir = tmp_path_factory.mktemp("site")
    export_site(out_dir)
    return out_dir


def pages(site: Path) -> list[Path]:
    return sorted(site.rglob("*.html"))


def test_every_link_inside_the_site_reaches_a_file(site: Path) -> None:
    broken = []
    for page in pages(site):
        for link in LINK.findall(page.read_text(encoding="utf-8")):
            if link.startswith(("http://", "https://", "mailto:")):
                continue
            if link.startswith("/"):
                assert link.startswith(f"{BASE_PATH}/"), f"{page.name}: {link} misses the base path"
                target = site / link.removeprefix(f"{BASE_PATH}/")
            else:
                target = page.parent / link
            if link.endswith("/"):
                target = target / "index.html"
            if not target.is_file():
                broken.append(f"{page.relative_to(site)}: {link}")
    assert broken == []


def test_the_home_page_offers_the_downloads_instead_of_the_panel(site: Path) -> None:
    home = (site / "index.html").read_text(encoding="utf-8")

    assert f'href="{MAC_DOWNLOAD_URL}">Baixar para Mac</a>' in home
    assert f'href="{WINDOWS_DOWNLOAD_URL}">Baixar para Windows</a>' in home
    assert 'id="baixar"' in home
    assert "Abrir o Painel" not in home
    assert 'data-site="public"' in home


def test_the_top_bar_links_to_the_downloads_and_not_to_the_panel(site: Path) -> None:
    for page in pages(site):
        nav = re.search(r'<nav class="site-nav".*?</nav>', page.read_text(encoding="utf-8")).group(
            0
        )
        assert f'href="{BASE_PATH}/#baixar"' in nav
        assert "Painel" not in nav
