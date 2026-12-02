"""Reescribe el paquete volatil sin los imports del cargador.

El resto de entradas se copia ya comprimido, sin recomprimir el mundo.
"""
from __future__ import annotations

import shutil
import struct
import zipfile
import zlib
from pathlib import Path

ORIGEN = Path(r"E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\TLLDCD\src\VSC#\Visor3Ddesarrollo\CopiaDeSeguridad\actualizacion_v2.8.4.zip")
DESTINO = ORIGEN.with_suffix(".zip.limpio")


def _dos(fecha: tuple[int, int, int, int, int, int]) -> tuple[int, int]:
    anio, mes, dia, hora, minuto, segundo = fecha
    return ((hora << 11) | (minuto << 5) | (segundo // 2), ((anio - 1980) << 9) | (mes << 5) | dia)


def _parchear_main(texto: bytes) -> bytes:
    lineas = []
    for linea in texto.decode("utf-8").splitlines(keepends=True):
        if linea.strip() in {"import utils.transport", "import utils.session"}:
            continue
        lineas.append(linea)
    return "".join(lineas).encode("utf-8")


def main() -> None:
    with zipfile.ZipFile(ORIGEN, "r") as zin, ORIGEN.open("rb") as fuente, DESTINO.open("wb") as salida:
        centrales = []
        for info in sorted(zin.infolist(), key=lambda i: i.header_offset):
            if info.flag_bits & 0x8:
                raise SystemExit(f"descriptor de datos no soportado: {info.filename}")
            fuente.seek(info.header_offset)
            cabecera = fuente.read(30)
            if cabecera[:4] != b"PK\x03\x04":
                raise SystemExit(f"cabecera local invalida: {info.filename}")
            _sig, _ver, _flag, method, _tm, _dt, crc, csz, usz, nlen, elen = struct.unpack("<IHHHHHIIIHH", cabecera)
            nombre = fuente.read(nlen)
            extra = fuente.read(elen)
            comprimido = fuente.read(csz)
            if info.filename.replace("\\", "/") == "lucia/STM_HRTS/STM_DEF/__main__.py":
                plano = zlib.decompress(comprimido, -15) if method == 8 else comprimido
                plano = _parchear_main(plano)
                motor = zlib.compressobj(9, zlib.DEFLATED, -15)
                comprimido = motor.compress(plano) + motor.flush()
                crc = zlib.crc32(plano) & 0xFFFFFFFF
                usz = len(plano)
                method = zipfile.ZIP_DEFLATED
                extra = b""
            hora, dia = _dos(info.date_time)
            offset = salida.tell()
            salida.write(struct.pack(
                "<IHHHHHIIIHH",
                0x04034B50, 20, info.flag_bits & ~0x8, method, hora, dia,
                crc, len(comprimido), usz, len(nombre), len(extra),
            ))
            salida.write(nombre)
            salida.write(extra)
            salida.write(comprimido)
            centrales.append((info, nombre, extra, crc, len(comprimido), usz, method, offset, hora, dia))

        cd = salida.tell()
        for info, nombre, extra, crc, csz, usz, method, offset, hora, dia in centrales:
            comentario = info.comment or b""
            salida.write(struct.pack(
                "<IHHHHHHIIIHHHHHII",
                0x02014B50, 20, 20, info.flag_bits & ~0x8, method, hora, dia,
                crc, csz, usz, len(nombre), len(extra), len(comentario),
                0, 0, info.external_attr, offset,
            ))
            salida.write(nombre)
            salida.write(extra)
            salida.write(comentario)
        tam_cd = salida.tell() - cd
        salida.write(struct.pack("<IHHHHIIH", 0x06054B50, 0, 0, len(centrales), len(centrales), tam_cd, cd, 0))

    with zipfile.ZipFile(DESTINO) as nuevo, zipfile.ZipFile(ORIGEN) as viejo:
        malo = nuevo.testzip()
        if malo:
            raise SystemExit(f"zip danado en {malo}")
        main = nuevo.read("lucia/STM_HRTS/STM_DEF/__main__.py")
        if b"import utils.session" in main or b"import utils.transport" in main:
            raise SystemExit("el import del cargador sigue en __main__.py")
        transporte = nuevo.read("lucia/STM_HRTS/STM_DEF/utils/transport.py")
        if transporte:
            raise SystemExit("transport.py no quedo vacio")
        if len(nuevo.namelist()) != len(viejo.namelist()):
            raise SystemExit("cambio el numero de entradas")
        pck = "mundo/wvp3d.pck"
        if pck in viejo.namelist() and viejo.getinfo(pck).CRC != nuevo.getinfo(pck).CRC:
            raise SystemExit("el mundo cambio de CRC")
    shutil.move(str(DESTINO), str(ORIGEN))
    print("zip resellado", len(zipfile.ZipFile(ORIGEN).namelist()), "entradas")


if __name__ == "__main__":
    main()
