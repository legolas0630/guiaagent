# -*- mode: python ; coding: utf-8 -*-

# PyInstaller entry point for a local desktop/portable build.
# Build on the target OS: PyInstaller does not reliably cross-compile.
#
# Windows:
#   pyinstaller --noconfirm --clean packaging/guiaagent.spec
# Linux:
#   pyinstaller --noconfirm --clean packaging/guiaagent.spec
#
# The first build is intentionally onedir. A onefile build is possible later,
# but starts slower and is more likely to trigger antivirus warnings.

a = Analysis(
    ["../guiaagent/__main__.py"],
    pathex=[".."],
    binaries=[],
    datas=[("../web", "guiaagent/web")],
    hiddenimports=[
        "uvicorn.logging",
        "uvicorn.supervisors",
        "keyring",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "pytest",
        "tests",
        "numpy",
        "pandas",
        "matplotlib",
        "scipy",
        "tensorflow",
        "torch",
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="guiaagent",
    debug=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="guiaagent",
)