import hashlib, json, os, zipfile
from pathlib import Path

OUT = Path(r"E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/Actualizaciones/WoldVirtualP2P3Dv2.9.12.6")
STG = Path(__file__).resolve().parent
VER = "2.9.12.6"
EXE = f"WoldVirtualP2P3Dv{VER}.exe"
SRV_EXE = f"WoldVirtualServidorUnificado_v{VER}.exe"
ZIP = f"WoldVirtualServidorUnificado_v{VER}_win-x64.zip"
URL_BASE = f"https://github.com/Chicook/WoldVirtualP2P3D/releases/download/v{VER}"

def sha(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(bloque)
    return h.hexdigest()

leeme = """WOLDVIRTUALP2P3D - SERVIDOR UNIFICADO v2.9.12.6 (win-x64, self-contained)
=======================================================================

Contenido / Contents
  - WoldVirtualP2P3D.ServidorUnificado.exe  (Servidor C# unificado, .NET 8 self-contained single-file)
  - puente/puente_python.py                 (Puente Python del servidor)

Arranque / Start
  Doble clic en WoldVirtualP2P3D.ServidorUnificado.exe.
  Escucha HTTP en http://0.0.0.0:8765 (cambiable con WVP_PORT).
  El visor se conecta por defecto a http://127.0.0.1:8765 (o WVP_SERVIDOR_URL).

Endpoints clave / Key endpoints
  GET  /                      -> info y lista de modulos
  GET  /api/health            -> salud de todos los modulos
  POST /api/cadena/eslabon    -> encadena un eslabon de la cadena efimera de tuneles
  GET  /api/cadena/estado     -> estado de la cadena efimera

Variables de entorno / Environment
  WVP_PORT=8765               Puerto HTTP del servidor unificado
  WVP_DATA_DIR, WVP_IPC_DIR, WVP_PSNRL_DIR, WVP_PSNRL_INFORMES_DIR, WVP_SESIONES_FILE
  WVP_LUCIA_AUTOSTART=0|1, WVP_OFICIAL_AUTOSTART=0|1, WVP_DISABLE_TUNNEL=1
  WVP_PYTHON=<ruta python.exe>   Si no se indica, se busca .dev/.python, .dev/venv, LC_STM/python o PATH
  WVP_SRC_DIR=<ruta src>         Raiz del arbol fuente (con VERSION.json y STM_BKCH/stm_bkch1/servidor_oficial.py)
  WVP_SERVIDOR_URL               (en el visor) URL del servidor para la cadena efimera

Nota: los modulos Python (LucIA, blockchain oficial, PSNRL, puente) requieren un interprete
Python y el arbol src; dentro del repo se resuelven solos. Fuera del repo, define WVP_PYTHON
y WVP_SRC_DIR (o apunta al runtime LucIA extraido).

Sin firma Authenticode. SHA-256 en ../SHA256SUMS. NO subido a GitHub todavia.
"""
blob = leeme.encode("utf-8")
srv = OUT / SRV_EXE
puente = STG / "pub_servidor" / "puente" / "puente_python.py"
zip_path = OUT / ZIP
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for nombre, ruta in (("WoldVirtualP2P3D.ServidorUnificado.exe", srv), ("puente/puente_python.py", puente)):
        z.write(ruta, nombre)
    zi = zipfile.ZipInfo("LEEME_SERVIDOR.txt", date_time=(2026, 12, 30, 0, 0, 0))
    z.writestr(zi, blob, compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(zip_path) as z:
    assert z.testzip() is None
    print("zip entries", z.namelist())

exe = OUT / EXE
exe_sha = sha(exe); exe_size = exe.stat().st_size
zip_sha = sha(zip_path); zip_size = zip_path.stat().st_size

release = {
    "version": VER,
    "tag": f"v{VER}",
    "exe": EXE,
    "url": f"{URL_BASE}/{EXE}",
    "size_mb": round(exe_size / (1024 * 1024), 1),
    "tag_name": f"v{VER}",
    "name": f"WoldVirtualP2P3D v{VER}",
    "assets": [
        {
            "name": EXE,
            "size": exe_size,
            "digest": f"sha256:{exe_sha}",
            "url": f"{URL_BASE}/{EXE}",
        }
    ],
}
rel_path = OUT / "release.json"
rel_path.write_text(json.dumps(release, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
rel_sha = sha(rel_path); rel_size = rel_path.stat().st_size

sums = (
    f"{exe_sha}  {EXE}\n"
    f"{zip_sha}  {ZIP}\n"
    f"{rel_sha}  release.json\n"
)
(OUT / "SHA256SUMS").write_text(sums, encoding="utf-8")
print("EXE", EXE, exe_size, exe_sha)
print("ZIP", ZIP, zip_size, zip_sha)
print("release.json", rel_size, rel_sha)
print(sums)
