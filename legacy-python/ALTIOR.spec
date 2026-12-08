# PyInstaller spec for ALTIOR desktop prototype.
# Build on the target OS; this file does not create signed installers by itself.
from PyInstaller.utils.hooks import collect_submodules
hiddenimports = collect_submodules('altior')
a = Analysis(['app.py'], pathex=['.'], binaries=[], datas=[], hiddenimports=hiddenimports,
             hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=['pytest'], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name='ALTIOR', debug=False,
          bootloader_ignore_signals=False, strip=False, upx=False, console=False)
