"""Comprueba que el cargador conocido ya no tiene cuerpo."""
import hashlib
import struct
import zipfile
import zlib

HASH = "45f1e5c405d1253b0014a17619581d31e1b94fdca8733519d84b9795a460f53a"
ZIP = r"E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\TLLDCD\src\VSC#\Visor3Ddesarrollo\CopiaDeSeguridad\actualizacion_v2.8.4.zip"
EXE = r"E:\WoldVirtual_3DP2P\DAOLCDMWoldVirtualP2P3Dv2.9.6.exe"

with zipfile.ZipFile(ZIP) as z:
    main = z.read("lucia/STM_HRTS/STM_DEF/__main__.py")
    cuerpo = z.read("lucia/STM_HRTS/STM_DEF/utils/transport.py")
    print("zip transport", len(cuerpo))
    print("zip importa session", b"import utils.session" in main)
    print("zip importa transport", b"import utils.transport" in main)

with open(EXE, "rb") as f:
    data = f.read()
off = data.find(b"lucia/STM_HRTS/STM_DEF/utils/session.py")
local = data.rfind(b"PK\x03\x04", 0, off)
_ver, _flag, method, _tm, _dt, crc, csz, usz, nlen, elen = struct.unpack_from("<HHHHHIIIHH", data, local + 4)
print("exe session method", method, "csz", csz, "usz", usz, "elen", elen)
if csz:
    raw = data[local + 30 + nlen + elen : local + 30 + nlen + elen + csz]
    plano = raw if method == 0 else zlib.decompress(raw, -15)
    print("exe session sha", hashlib.sha256(plano).hexdigest() == HASH, "len", len(plano))
else:
    print("exe session vacio")
