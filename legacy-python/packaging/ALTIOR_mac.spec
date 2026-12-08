# Construir exclusivamente en macOS. Requiere revisión, firma y notarización para distribución pública.
# PyInstaller ejecuta los archivos .spec tomando su directorio como referencia en algunas
# rutas relativas; por eso anclamos explícitamente el código fuente a la raíz del proyecto.
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules, collect_data_files

ROOT = Path(SPECPATH).resolve().parent
hiddenimports = collect_submodules("altior")
datas = collect_data_files("altior")
a = Analysis(
    [str(ROOT / "app.py")], pathex=[str(ROOT)], binaries=[], datas=datas, hiddenimports=hiddenimports,
    hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=["pytest"], noarchive=False
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="ALTIOR",
          debug=False, bootloader_ignore_signals=False, strip=False, upx=False,
          console=False, argv_emulation=False, target_arch=None, codesign_identity=None,
          entitlements_file=None)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="ALTIOR")
app = BUNDLE(coll, name="ALTIOR.app", icon=None, bundle_identifier="ec.altior.desktop",
             info_plist={"NSHighResolutionCapable": "True", "CFBundleDisplayName": "ALTIOR"})
