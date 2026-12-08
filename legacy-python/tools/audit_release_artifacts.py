#!/usr/bin/env python3
"""Audita artefactos nativos ya generados; no compila ni firma."""
from pathlib import Path
import hashlib, json, platform, shutil, subprocess, sys

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
checks = []

def add(name, ok, detail):
    checks.append({"check": name, "ok": bool(ok), "detail": str(detail)})

def run(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        return p.returncode, (p.stdout + p.stderr).strip()
    except Exception as exc:
        return 127, str(exc)

system = platform.system()
add("platform", system in {"Darwin", "Windows"}, f"{system}: auditoría nativa disponible solo en macOS/Windows")
if system == "Darwin":
    app = DIST / "ALTIOR.app"
    dmgs = list(DIST.glob("*.dmg"))
    add("mac_app_exists", app.is_dir(), app)
    add("mac_dmg_exists", bool(dmgs), [str(x) for x in dmgs])
    if app.is_dir() and shutil.which("codesign"):
        rc, out = run(["codesign", "--verify", "--deep", "--strict", "--verbose=2", str(app)])
        add("mac_codesign_verify", rc == 0, out[-1500:])
    else:
        add("mac_codesign_verify", False, "codesign o .app no disponible")
    if app.is_dir() and shutil.which("spctl"):
        rc, out = run(["spctl", "--assess", "--type", "execute", "--verbose=2", str(app)])
        add("mac_gatekeeper_assess", rc == 0, out[-1500:])
    else:
        add("mac_gatekeeper_assess", False, "spctl o .app no disponible")
    add("mac_notarization", False, "Debe verificarse ticket de notarización con cuenta Apple del titular; no se infiere por existencia del DMG.")
elif system == "Windows":
    exe = DIST / "ALTIOR.exe"
    installers = list((DIST / "installer").glob("*.exe")) if (DIST / "installer").is_dir() else []
    add("windows_exe_exists", exe.is_file(), exe)
    add("windows_installer_exists", bool(installers), [str(x) for x in installers])
    signtool = shutil.which("signtool")
    if signtool and installers:
        rc, out = run([signtool, "verify", "/pa", "/v", str(installers[0])])
        add("windows_authenticode_verify", rc == 0, out[-1500:])
    else:
        add("windows_authenticode_verify", False, "signtool o instalador no disponible")
    add("windows_clean_install_test", False, "Debe probarse en una VM/equipo Windows limpio; no se infiere por la compilación.")
else:
    add("native_build", False, "No se pueden validar artefactos nativos de macOS/Windows desde esta plataforma.")

artifacts = []
if DIST.exists():
    for p in DIST.rglob("*"):
        if p.is_file():
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            artifacts.append({"path": str(p.relative_to(ROOT)), "size": p.stat().st_size, "sha256": h})
report = {
    "product": "ALTIOR",
    "version": "0.68.0-rc14",
    "platform": system,
    "commercial_release_allowed": False,
    "checks": checks,
    "artifacts": artifacts,
    "note": "La presencia y hash de un artefacto no demuestran que sea seguro ni apto para distribución."
}
out = ROOT / "RESULTADO_AUDITORIA_ARTEFACTOS.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
sys.exit(0 if all(c["ok"] for c in checks) and checks else 1)
