import hashlib, mmap, struct, sys

exe = sys.argv[1]
pck = sys.argv[2]

def sha_region(mm, s, e):
    h = hashlib.sha256()
    CH = 8 * 1024 * 1024
    p = s
    while p < e:
        q = min(p + CH, e)
        h.update(mm[p:q])
        p = q
    return h.hexdigest()

with open(exe, "rb") as f:
    mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    n = len(mm)
    print("exe_size", n)
    for nombre in ("Visor3D.wvp3d.pck", "Visor3D.lucia_runtime.zip", "Visor3D.godot_exe.zip",
                   "Visor3D.constructor_godot.zip", "Visor3D.actualizacion_volatil.zip",
                   "Visor3D.Assets.logo_inicio.png", "Visor3D.Seguridad.bip39-english.txt"):
        utf8 = mm.find(nombre.encode("utf-8")) >= 0
        utf16 = mm.find(nombre.encode("utf-16-le")) >= 0
        print("recurso", nombre, "utf8", utf8, "utf16", utf16)

    pos = 0
    zips = []
    while True:
        i = mm.find(b"PK\x05\x06", pos)
        if i < 0:
            break
        if i + 22 <= n:
            try:
                (_f, _d, _cd, _nd, n_tot, cd_size, cd_off, clen) = struct.unpack_from("<IHHHHIIH", mm, i)
                start = i - cd_size - cd_off
                if 0 <= start < i and 0 < cd_size < 20_000_000 and n_tot > 0:
                    cd_abs = i - cd_size
                    if mm[cd_abs:cd_abs + 4] == b"PK\x01\x02":
                        zips.append((start, i + 22 + clen, n_tot))
            except Exception:
                pass
        pos = i + 4
    for (s, e, nt) in zips:
        print("zip", s, e, e - s, "entries", nt, "sha256", sha_region(mm, s, e))

    with open(pck, "rb") as pf:
        cab = pf.read(64)
    offset = 0
    encontrados = 0
    while True:
        j = mm.find(cab, offset)
        if j < 0:
            break
        offset = j + 1
        encontrados += 1
        if encontrados <= 3:
            import os
            L = os.path.getsize(pck)
            if j + L <= n:
                print("pck en", j, "len", L, "sha256", sha_region(mm, j, j + L))
    print("pck_apariciones_cabecera", encontrados)
    mm.close()
