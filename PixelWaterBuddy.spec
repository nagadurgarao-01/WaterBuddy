# -*- mode: python ; coding: utf-8 -*-
runtime_assets = ("icon.png", "enter.wav", "drink.wav", "snooze.wav",
                  "waterbuddy_motion.webp", "waterbuddy_reminder.webp")

a = Analysis(
    ['src/water_reminder/__main__.py'],
    pathex=['src'],
    binaries=[],
    datas=[(f"assets/{name}", "assets") for name in runtime_assets],
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='PixelWaterBuddy',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/icon.ico',
)
