# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['src/app.py'],
    pathex=['src'],
    binaries=[],
    datas=[('docs/AI-GUIDE.md', '.'), ('src/seed_registry.json', '.'), ('publisher.json', '.'),
           ('src/comfy_bridge/*.py', 'comfy_bridge'), ('src/comfy_bridge/*.txt', 'comfy_bridge'),
           ('src/comfy_bridge/*.md', 'comfy_bridge')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ModelLibraryOrganizer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='ModelLibraryOrganizer',
)
