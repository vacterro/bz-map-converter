# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec: BZN Map Compatibility Converter.
# The reviewed engine (tools/bzn_compat.py, tools/ter_v6_to_v5.py) ships as
# data next to the frozen app and is loaded by app/engine.py, so the GUI and
# the developer CLI share one implementation.

import sys
from pathlib import Path

ROOT = Path(SPECPATH).resolve()

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT), str(ROOT)],
    binaries=[],
    datas=[(str(ROOT / "tools" / "*.py"), "tools"),
           (str(ROOT / "assets" / "icon.ico"), "assets")],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter.test", "test", "unittest", "pydoc_data", "pdb",
              "doctest", "lib2to3", "distutils"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="BZN_Map_Compatibility_Converter",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(ROOT / "assets" / "icon.ico"),
    version=str(ROOT / "scripts" / "version_info.txt"),
)
