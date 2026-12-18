# PyInstaller recipe for LayZ.exe, one file with Python and every package inside. It builds
# on Windows only (see .github/workflows/release.yml): PyInstaller cannot build for another
# system. The pages and manuals keep their paths from the repo root, as in LayZ-mac.spec.
from pathlib import Path

ROOT = Path(SPECPATH).parent

datas = [
    (str(ROOT / "layz" / "ui" / "pages"), "layz/ui/pages"),
    (str(ROOT / "layz" / "ui" / "static"), "layz/ui/static"),
    (str(ROOT / "docs" / "manuals"), "docs/manuals"),
    *[(str(pdf), "docs") for pdf in sorted((ROOT / "docs").glob("*.pdf"))],
]

analysis = Analysis(
    [str(ROOT / "layz" / "windows" / "desktop.py")],
    pathex=[str(ROOT)],
    datas=datas,
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz,
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    name="LayZ",
    console=False,  # No terminal window: LayZ shows itself in the browser.
    icon=str(ROOT / "packaging" / "LayZ.ico"),
)
