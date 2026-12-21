import struct, sys, zipfile, os, hashlib
exe = r"C:/Users/User/Desktop/WoldVirtualP2P3Dv2.9.12.3.exe"
outdir = r"E:/WoldVirtualP2P3D/.dev/pck_2.9.12.4_fix/recursos_prev"
os.makedirs(outdir, exist_ok=True)
f = open(exe, "rb")
f.seek(-8, 2)
off = struct.unpack("<Q", f.read(8))[0]
print("header offset", off)
f.seek(off)
sig = f.read(8)
print("sig", sig)
major, minor, count = struct.unpack("<IIi", f.read(12))
print("ver", major, minor, "count", count)
bid = f.read(8)
entries = []
for i in range(count):
    o, s, cs, t = struct.unpack("<QQQb", f.read(25))
    # read null-terminated path
    buf = bytearray()
    while True:
        c = f.read(1)
        if c == b"\0" or not c:
            break
        buf += c
    path = buf.decode("utf-8")
    entries.append((path, o, s, cs, t))
for p, o, s, cs, t in entries:
    print(t, s, cs, p)
    if p.lower().endswith(".zip") and ("lucia" in p.lower() or "godot_exe" in p.lower() or "constructor" in p.lower()):
        f.seek(o)
        data = f.read(cs)
        name = os.path.basename(p)
        dest = os.path.join(outdir, name)
        open(dest, "wb").write(data)
        print("  extracted", name, len(data), hashlib.sha256(data).hexdigest())
f.close()
