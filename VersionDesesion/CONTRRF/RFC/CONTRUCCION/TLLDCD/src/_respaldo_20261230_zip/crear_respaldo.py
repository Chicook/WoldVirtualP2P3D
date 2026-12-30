# -*- coding: utf-8 -*-
import os, sys, json, hashlib, zipfile, subprocess, datetime

SRC = r"E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src"
OUT = os.path.join(SRC, "_respaldo_20261230_zip")
REPO = r"E:/WoldVirtualP2P3D"
DAY_START = "254fac31"
PREF = "VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/"
TAG = "WoldVirtualP2P3Dv2.9.12.6"
NAME = "Respaldo_DevQoderIA_2026-12-30"
FECHA = "2026-12-30"

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(8 * 1024 * 1024)
            if not b:
                break
            h.update(b)
    return h.hexdigest()

def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, text=True, encoding="utf-8").stdout

head = git("rev-parse", "HEAD").strip()
print("HEAD", head)

# ---- 1) Fuente: ficheros A/M de hoy en TLLDCD/src ----
ns = git("diff", "--name-status", f"{DAY_START}..HEAD", "--diff-filter=AM").splitlines()
fuente = []
for line in ns:
    st, path = line.split("\t", 1)
    if not path.startswith(PREF):
        continue
    rel_src = path[len(PREF):]
    abs_p = os.path.join(SRC, rel_src.replace("/", os.sep))
    if not os.path.isfile(abs_p):
        print("FALTA (se omite):", rel_src)
        continue
    fuente.append(rel_src)
extra = [
    "VSC#/Visor3Ddesarrollo/Actualizaciones/WoldVirtualP2P3Dv2.9.12.6/release.json",
    "VSC#/Visor3Ddesarrollo/Actualizaciones/WoldVirtualP2P3Dv2.9.12.6/SHA256SUMS",
]
for e in extra:
    if e not in fuente:
        fuente.append(e)
fuente.sort()
print("ficheros fuente:", len(fuente))

git_log = git("log", f"{DAY_START}..HEAD", "--format=%h %ci %an %s")
readme = (
    "Respaldo DevQoderIA 2026-12-30 - v2.9.12.6\r\n"
    "===========================================\r\n"
    "Contenido: estado final de los ficheros anadidos/modificados el 30-12-2026 en TLLDCD/src\r\n"
    "(rama DevQoderIA), con rutas relativas a TLLDCD/src; descomprimir en TLLDCD/src.\r\n"
    "Incluye release.json y SHA256SUMS finales del paquete 2.9.12.6 (publicados como assets\r\n"
    "de la release WoldVirtualP2P3Dv2.9.12.6).\r\n"
    "Rango git: " + DAY_START + ".." + head + " (ver _respaldo_meta/git_log_today.txt).\r\n"
    "Los builds de la jornada van aparte en Respaldo_DevQoderIA_2026-12-30_builds_v2.9.12.6_partNN.zip.\r\n"
    "Manifiesto con SHA-256 por fichero: Respaldo_DevQoderIA_2026-12-30_MANIFIESTO.tsv.\r\n"
)

rows = []  # (parte, grupo, bytes, sha256, ruta_rel_src)
fz = f"{NAME}_fuente_v2.9.12.6.zip"
fzp = os.path.join(OUT, fz)
with zipfile.ZipFile(fzp, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as z:
    for rel in fuente:
        abs_p = os.path.join(SRC, rel.replace("/", os.sep))
        sz = os.path.getsize(abs_p)
        h = sha256_file(abs_p)
        z.write(abs_p, rel)
        rows.append((fz, "fuente", sz, h, rel))
    meta1 = "_respaldo_meta/git_log_today.txt"
    gb = git_log.encode("utf-8")
    z.writestr(meta1, gb)
    rows.append((fz, "fuente", len(gb), hashlib.sha256(gb).hexdigest(), meta1))
    meta2 = "_respaldo_meta/README_RESPALDO.txt"
    rb = readme.encode("utf-8")
    z.writestr(meta2, rb)
    rows.append((fz, "fuente", len(rb), hashlib.sha256(rb).hexdigest(), meta2))
print(fz, os.path.getsize(fzp), "B", sha256_file(fzp))

# ---- 2) Builds de la jornada en 3 partes ----
LOOSE = "VSC#/Visor3Ddesarrollo/Actualizaciones/WoldVirtualP2P3Dv2.9.12.6/WoldVirtualServidorUnificado_v2.9.12.6.exe"
groups = [
    ("part01", ["VSC#/Visor3Ddesarrollo/HerraMientas/bin"]),
    ("part02", ["VSC#/Visor3Ddesarrollo/HerraMientas/obj", "VSC#/Visor3Ddesarrollo/Tests/bin"]),
    ("part03", ["VSC#/Visor3Ddesarrollo/Tests/obj", "VSC#/Visor3Ddesarrollo/Servidor.Tests/bin",
                "VSC#/Visor3Ddesarrollo/Servidor.Tests/obj", "VSC#/servidor/bin", "VSC#/servidor/obj",
                ".pytest_cache", LOOSE]),
]
partes = []
for pname, items in groups:
    files = []
    for it in items:
        ap = os.path.join(SRC, it.replace("/", os.sep))
        if os.path.isfile(ap):
            files.append((it, ap))
            continue
        for r, ds, fs in os.walk(ap):
            ds.sort()
            fs.sort()
            for f in fs:
                p = os.path.join(r, f)
                rel = os.path.relpath(p, SRC).replace(os.sep, "/")
                files.append((rel, p))
    zn = f"{NAME}_builds_v2.9.12.6_{pname}.zip"
    zp = os.path.join(OUT, zn)
    raw = 0
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as z:
        for rel, p in files:
            sz = os.path.getsize(p)
            h = sha256_file(p)
            z.write(p, rel)
            rows.append((zn, "builds", sz, h, rel))
            raw += sz
    csz = os.path.getsize(zp)
    ch = sha256_file(zp)
    partes.append({"asset": zn, "bytes": csz, "sha256": ch, "ficheros": len(files), "bytes_sin_comprimir": raw})
    print(zn, "raw", raw, "zip", csz, "files", len(files), ch)

# ---- 3) Manifiesto TSV ----
man_name = f"{NAME}_MANIFIESTO.tsv"
manp = os.path.join(OUT, man_name)
with open(manp, "w", encoding="utf-8", newline="\n") as f:
    f.write("parte\tgrupo\tbytes\tsha256\truta\n")
    for p_, g_, sz_, h_, r_ in rows:
        f.write(f"{p_}\t{g_}\t{sz_}\t{h_}\t{r_}\n")
man_bytes = os.path.getsize(manp)
man_sha = sha256_file(manp)
print(man_name, man_bytes, "B", len(rows), "filas", man_sha)

# ---- 4) RESUMEN.json ----
total_builds_raw = sum(p["bytes_sin_comprimir"] for p in partes)
total_builds_zip = sum(p["bytes"] for p in partes)
res = {
    "fecha": FECHA,
    "rama": "DevQoderIA",
    "commit": head,
    "rango_git": f"{DAY_START}..{head}",
    "tag": TAG,
    "release_url": f"https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/{TAG}",
    "fuente": {
        "asset": fz, "bytes": os.path.getsize(fzp), "sha256": sha256_file(fzp),
        "ficheros": sum(1 for r in rows if r[0] == fz),
        "nota": "64 ficheros A/M de hoy en TLLDCD/src + release.json/SHA256SUMS + _respaldo_meta",
    },
    "builds": {
        "bytes_sin_comprimir": total_builds_raw,
        "bytes_zip": total_builds_zip,
        "ficheros": sum(p["ficheros"] for p in partes),
        "partes": partes,
    },
    "manifiesto": {"asset": man_name, "bytes": man_bytes, "sha256": man_sha, "filas": len(rows)},
    "limpieza_tras_verificar": {
        "rutas_locales": [
            "VSC#/Visor3Ddesarrollo/HerraMientas/bin", "VSC#/Visor3Ddesarrollo/HerraMientas/obj",
            "VSC#/Visor3Ddesarrollo/Tests/bin", "VSC#/Visor3Ddesarrollo/Tests/obj",
            "VSC#/Visor3Ddesarrollo/Servidor.Tests/bin", "VSC#/Visor3Ddesarrollo/Servidor.Tests/obj",
            "VSC#/servidor/bin", "VSC#/servidor/obj", ".pytest_cache",
            "VSC#/Visor3Ddesarrollo/Actualizaciones/WoldVirtualP2P3Dv2.9.12.6/WoldVirtualServidorUnificado_v2.9.12.6.exe",
            "VSC#/Visor3Ddesarrollo/Actualizaciones/WoldVirtualP2P3Dv2.9.12.6/WoldVirtualP2P3Dv2.9.12.6.exe",
            "VSC#/Visor3Ddesarrollo/Actualizaciones/WoldVirtualP2P3Dv2.9.12.6/WoldVirtualServidorUnificado_v2.9.12.6_win-x64.zip",
        ],
        "nota": "Los builds se respaldan en las partes builds; el exe del visor y el zip del servidor ya son assets de la release; el servidor suelto es identico byte a byte al .exe interior del zip portable.",
    },
}
res_name = f"{NAME}_RESUMEN.json"
resp = os.path.join(OUT, res_name)
with open(resp, "w", encoding="utf-8", newline="\n") as f:
    f.write(json.dumps(res, indent=2, ensure_ascii=False) + "\n")
res_bytes = os.path.getsize(resp)
res_sha = sha256_file(resp)
print(res_name, res_bytes, res_sha)

# ---- 5) SHA256SUMS.txt ----
sums_name = f"{NAME}_SHA256SUMS.txt"
sumsp = os.path.join(OUT, sums_name)
entries = [(fz, os.path.getsize(fzp), sha256_file(fzp))]
entries += [(p["asset"], p["bytes"], p["sha256"]) for p in partes]
entries += [(man_name, man_bytes, man_sha), (res_name, res_bytes, res_sha)]
with open(sumsp, "w", encoding="utf-8", newline="\n") as f:
    for n_, b_, h_ in entries:
        f.write(f"{h_}  {n_}\n")
print(sums_name, os.path.getsize(sumsp), "B")
print("OK")
