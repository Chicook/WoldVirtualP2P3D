import hashlib, mmap, struct, sys, zipfile, os
exe = sys.argv[1]
with open(exe, "rb") as f:
    mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    n = len(mm)
    print("size", n)
    pos = 0
    hits = []
    while True:
        i = mm.find(b"PK\x05\x06", pos)
        if i < 0: break
        if i + 22 <= n:
            try:
                (firma, disk, cd_disk, n_disk, n_tot, cd_size, cd_off, clen) = struct.unpack_from("<IHHHHIIH", mm, i)
                start = i - cd_size - cd_off
                if 0 <= start < i and cd_size > 0 and n_tot > 0 and cd_size < 20_000_000:
                    cd_abs = i - cd_size
                    if mm[cd_abs:cd_abs+4] == b"PK\x01\x02":
                        hits.append((start, i + 22 + clen, n_tot, cd_size, cd_off))
            except Exception as e:
                pass
        pos = i + 4
    print("hits", hits)
    for k, (s, e, nt, cs, co) in enumerate(hits):
        ln = e - s
        print(k, "range", s, e, "len", ln, "entries", nt)
        h = hashlib.sha256()
        CH = 8*1024*1024
        p = s
        while p < e:
            q = min(p+CH, e)
            h.update(mm[p:q])
            p = q
        print("  sha256", h.hexdigest())
        out = f"zip_{k}.zip"
        if len(sys.argv) > 2 and sys.argv[2] == str(k):
            with open(out, "wb") as g: g.write(mm[s:e])
    mm.close()
