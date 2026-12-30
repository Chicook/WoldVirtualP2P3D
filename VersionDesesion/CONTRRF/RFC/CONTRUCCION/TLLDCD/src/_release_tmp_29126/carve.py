import hashlib, mmap, os, struct, sys, zipfile, json
exe = r"../VSC#/Visor3Ddesarrollo/Actualizaciones/WoldVirtualP2P3Dv2.9.7.exe"
out = "lucia_runtime.zip"
INICIO, FIN = 529803508, 589919309
with open(exe, "rb") as f:
    f.seek(INICIO)
    datos = f.read(FIN - INICIO)
assert datos[:4] == b"PK\x03\x04", datos[:8]
with open(out, "wb") as g:
    g.write(datos)
print("bytes", len(datos), "sha256", hashlib.sha256(datos).hexdigest())
with zipfile.ZipFile(out) as z:
    infos = z.infolist()
    print("entries", len(infos))
    malos = z.testzip()
    print("testzip", malos)
    nombres = [i.filename for i in infos]
    print("python/python.exe" in nombres, "manifest.json" in nombres)
    for n in nombres:
        if n.endswith("manifest.json"):
            print("MANIFEST", n, len(z.read(n)))
            try:
                print(json.dumps(json.loads(z.read(n)), ensure_ascii=False)[:1500])
            except Exception as e:
                print("nojson", e)
