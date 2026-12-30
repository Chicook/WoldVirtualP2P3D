import json, os, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

OUT = Path(r"E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/Actualizaciones/WoldVirtualP2P3Dv2.9.12.6")
SRC = Path(r"E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src")
EXE = OUT / "WoldVirtualServidorUnificado_v2.9.12.6.exe"

def libre():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

tmp = Path(tempfile.mkdtemp(prefix="wvp_smoke_29126_"))
for d in ("data", "ipc", "psnrl", "informes"):
    (tmp / d).mkdir(parents=True, exist_ok=True)
env = {k: v for k, v in os.environ.items() if not k.upper().startswith("WVP_")}
puerto, p_lucia, p_oficial = libre(), libre(), libre()
env.update({
    "WVP_PORT": str(puerto), "WVP_DATA_DIR": str(tmp / "data"), "WVP_IPC_DIR": str(tmp / "ipc"),
    "WVP_PSNRL_DIR": str(tmp / "psnrl"), "WVP_PSNRL_INFORMES_DIR": str(tmp / "informes"),
    "WVP_SESIONES_FILE": str(tmp / "sesiones.json"), "WVP_LUCIA_PUERTO": str(p_lucia),
    "WVP_OFICIAL_PUERTO": str(p_oficial), "WVP_LUCIA_AUTOSTART": "0", "WVP_OFICIAL_AUTOSTART": "0",
    "WVP_DISABLE_TUNNEL": "1", "WVP_PYTHON": sys.executable, "WVP_SRC_DIR": str(SRC),
    "WVP_ORQUESTADOR_SONDEO_SEG": "25", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8",
})
log = (tmp / "log.txt").open("w", encoding="utf-8", errors="replace")
proc = subprocess.Popen([str(EXE)], cwd=str(OUT), env=env, stdout=log, stderr=subprocess.STDOUT)
base = f"http://127.0.0.1:{puerto}"
try:
    listo = False
    lim = time.time() + 45
    while time.time() < lim:
        if proc.poll() is not None:
            break
        try:
            with urllib.request.urlopen(base + "/", timeout=2) as r:
                if r.status == 200:
                    listo = True; break
        except Exception:
            time.sleep(0.25)
    print("arriba", listo, "rc", proc.poll())
    if listo:
        for ruta in ("/", "/api/health", "/api/cadena/estado", "/api/cadena/verificar"):
            with urllib.request.urlopen(base + ruta, timeout=5) as r:
                cuerpo = r.read().decode("utf-8", "replace")
                print(ruta, r.status, cuerpo[:260].replace("\n", " "))
        raiz = json.loads(urllib.request.urlopen(base + "/", timeout=5).read())
        print("VERSION", raiz.get("version"), "MODULOS", len(raiz.get("modulos") or []))
finally:
    try:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True, timeout=15)
    except Exception as e:
        print("kill err", e)
    try:
        proc.wait(timeout=10)
    except Exception:
        pass
    log.close()
    if not listo:
        print((tmp / "log.txt").read_text(encoding="utf-8", errors="replace")[-1500:])
