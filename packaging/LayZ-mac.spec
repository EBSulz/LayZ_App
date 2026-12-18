# PyInstaller recipe for LayZ.app, with Python and every package inside: `make app`.
# The pages and manuals keep their paths from the repo root, so layz/ui/site.py finds them the
# same way in the app as in a checkout.
import tomllib
from pathlib import Path

ROOT = Path(SPECPATH).parent
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]

datas = [
    (str(ROOT / "layz" / "ui" / "pages"), "layz/ui/pages"),
    (str(ROOT / "layz" / "ui" / "static"), "layz/ui/static"),
    (str(ROOT / "docs" / "manuals"), "docs/manuals"),
    *[(str(pdf), "docs") for pdf in sorted((ROOT / "docs").glob("*.pdf"))],
]

analysis = Analysis(
    [str(ROOT / "layz" / "mac" / "desktop.py")],
    pathex=[str(ROOT)],
    datas=datas,
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz,
    analysis.scripts,
    exclude_binaries=True,
    name="LayZ",
    console=False,
    target_arch="arm64",
)
collected = COLLECT(exe, analysis.binaries, analysis.datas, name="LayZ")
app = BUNDLE(
    collected,
    name="LayZ.app",
    icon=str(ROOT / "packaging" / "LayZ.icns"),
    bundle_identifier="io.github.ebsulz.layz",
    version=VERSION,
    info_plist={
        "CFBundleDisplayName": "LayZ",
        "CFBundleShortVersionString": VERSION,
        "CFBundleVersion": VERSION,
        "NSHighResolutionCapable": True,
    },
)
