# PyInstaller build recipe.
#
#   pip install ".[build,ocr]"
#   pyinstaller --noconfirm packaging/refkeeper.spec
#
# Produces dist/RefKeeper.exe (Windows), dist/RefKeeper.app (macOS) or
# dist/RefKeeper (Linux).

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

import refkeeper

root = Path(SPECPATH).parent
is_mac = sys.platform == "darwin"
is_windows = sys.platform.startswith("win")
icon = str(root / "packaging" / ("icon.icns" if is_mac else "icon.ico"))

analysis = Analysis(
    [str(root / "packaging" / "launcher.py")],
    datas=collect_data_files("refkeeper") + collect_data_files("certifi"),
    hiddenimports=["pytesseract", "pypdfium2"],
    excludes=["numpy", "matplotlib", "pytest", "reportlab"],
)
archive = PYZ(analysis.pure)

if is_mac:
    # macOS expects an application bundle; a one-file binary starts slowly there.
    executable = EXE(
        archive, analysis.scripts, [], exclude_binaries=True, name="RefKeeper", console=False
    )
    collected = COLLECT(executable, analysis.binaries, analysis.datas, name="RefKeeper")
    BUNDLE(
        collected,
        name="RefKeeper.app",
        icon=icon,
        bundle_identifier="io.github.refkeeper",
        version=refkeeper.__version__,
        info_plist={"NSHighResolutionCapable": True},
    )
else:
    EXE(
        archive,
        analysis.scripts,
        analysis.binaries,
        analysis.datas,
        [],
        name="RefKeeper",
        console=False,
        icon=icon if is_windows else None,
    )
