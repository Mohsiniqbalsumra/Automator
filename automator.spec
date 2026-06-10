# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec for Automator (single-file Windows .exe).

Usage:
    pip install pyinstaller
    python build.py

Output: dist/Automator.exe
"""
import os

block_cipher = None
ROOT = os.path.dirname(os.path.abspath(SPEC))

a = Analysis(
    ['run.py'],
    pathex=[ROOT],
    binaries=[],
    # bundle the icon folder so the tray icon + window icon survive packaging
    datas=[('icon', 'icon')],
    hiddenimports=[
        # Qt SVG renderer pulled in by icons.py at runtime
        'PyQt6.QtSvg',
        # used by procutil + program picker
        'psutil',
        'winreg',
    ],
    hookspath=[],
    runtime_hooks=[],
    excludes=[
        # we don't use any of these
        'tkinter', 'matplotlib', 'numpy', 'pandas', 'PIL', 'scipy',
        'PyQt6.QtNetwork', 'PyQt6.QtWebEngine', 'PyQt6.QtWebEngineCore',
        'PyQt6.QtWebEngineWidgets', 'PyQt6.QtQml', 'PyQt6.QtQuick',
        'PyQt6.QtMultimedia',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='Automator',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,                  # windowed app — no console window
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(ROOT, 'icon', '1.ico'),
)
