# -*- coding: utf-8 -*-
"""
Cargador volátil en RAM para el paquete de actualización del visor.

Espejo en Python del VolatilePackage de C#. Recibe los bytes del .zip
embebido en el ejecutable (no su ruta: el zip nunca se escribe suelto) y:

  • Configuración  (config/cuenta.json, config/sesion.yaml,
    config/version.json, manifest.json)  -> SOLO en RAM (dict/str).
  • Mundo y modelos (mundo/wvp3d.pck, lucia/*) -> materialización mínima
    en un directorio temporal único. Godot 4 exige una ruta de fichero
    para --main-pack y onnxruntime necesita rutas en disco; no es posible
    montarlos desde un stream puro.

Uso típico (Lucía recibe los bytes por IPC desde el proceso C#):

    import cargador_volatil as cv
    cv.montar_paquete(bytes_del_zip)
    cfg = cv.config_cuenta()          # dict en RAM
    pck = cv.ruta_pck()               # ruta temporal (o None)
    ...
    cv.liberar()                      # purga RAM + directorio temporal

Como CLI (solo para verificación local):

    python cargador_volatil.py ruta/al/actualizacion_v2.8.1.zip
"""
from __future__ import annotations

import io
import json
import os
import shutil
import sys
import tempfile
import zipfile

_ESTADO: dict = {
    "tmpdir": None,      # directorio temporal raíz
    "pck": None,         # ruta temporal del pck
    "cuenta": None,      # dict en RAM
    "sesion": None,      # dict en RAM
    "version": None,     # dict en RAM
    "manifest": None,    # dict en RAM
}

_PCK_RUTA = "mundo/wvp3d.pck"
_CONFIG_JSON = ("config/cuenta.json", "config/version.json", "manifest.json")
_CONFIG_YAML = ("config/sesion.yaml",)
#: Tope de bytes materializados en disco (el .pck real ronda los 0,5 GiB).
LIMITE_EXTRAIDO = 4 * 1024 ** 3
#: Tope independiente para configuraciones que permanecen en RAM.
LIMITE_CONFIGURACION = 8 * 1024 ** 2


def _normalizar(ruta: str) -> str:
    return ruta.replace("\\", "/").lstrip("/")


def _leer_entrada(archivo: zipfile.ZipFile, nombre: str, limite: int) -> bytes:
    contenido = bytearray()
    with archivo.open(nombre) as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            contenido.extend(bloque)
            if len(contenido) > limite:
                raise ValueError("la configuracion excede el limite de lectura")
    return bytes(contenido)


def _extraer_entrada(
    archivo: zipfile.ZipFile, nombre: str, destino: str, presupuesto: int
) -> int:
    """Copia la entrada a disco en bloques; aborta si supera ``presupuesto``.

    Evita que un zip bomba agote la RAM antes de comprobar el limite.
    """
    escrito = 0
    with archivo.open(nombre) as origen, open(destino, "wb") as salida:
        for bloque in iter(lambda: origen.read(1 << 20), b""):
            escrito += len(bloque)
            if escrito > presupuesto:
                raise ValueError("el paquete excede el limite de extraccion")
            salida.write(bloque)
    return escrito


def _parsear_yaml(texto: str) -> dict:
    """YAML mínimo para sesion.yaml (clave: valor plano, sin anidados)."""
    out: dict = {}
    for linea in texto.splitlines():
        linea = linea.split("#", 1)[0].strip()
        if not linea or ":" not in linea:
            continue
        clave, _, valor = linea.partition(":")
        clave = clave.strip()
        valor = valor.strip().strip('"').strip("'")
        out[clave] = valor
    return out


def montar_paquete(datos: bytes) -> bool:
    """Monta el zip desde bytes en RAM. Devuelve True si hay pck materializado."""
    liberar()

    bio = io.BytesIO(datos)
    tmpdir = tempfile.mkdtemp(prefix="wvp_vol_")
    _ESTADO["tmpdir"] = tmpdir

    try:
        with zipfile.ZipFile(bio) as archivo:
            extraido = 0
            configurado = 0
            for nombre in archivo.namelist():
                limpio = _normalizar(nombre)
                if not limpio or limpio.endswith("/"):
                    continue

                info = archivo.getinfo(nombre)
                destino = os.path.normpath(os.path.join(tmpdir, limpio))
                if not destino.startswith(os.path.abspath(tmpdir) + os.sep):
                    continue  # zip-slip

                if limpio in _CONFIG_JSON or limpio in _CONFIG_YAML:
                    restante = LIMITE_CONFIGURACION - configurado
                    if info.file_size > restante:
                        raise ValueError("la configuracion excede el limite de lectura")
                    contenido = _leer_entrada(archivo, nombre, restante)
                    configurado += len(contenido)
                    if limpio in _CONFIG_YAML:
                        _ESTADO["sesion"] = _parsear_yaml(contenido.decode("utf-8"))
                    else:
                        valor = json.loads(contenido.decode("utf-8"))
                        if limpio == "config/cuenta.json":
                            _ESTADO["cuenta"] = valor
                        elif limpio == "config/version.json":
                            _ESTADO["version"] = valor
                        else:
                            _ESTADO["manifest"] = valor
                else:
                    restante = LIMITE_EXTRAIDO - extraido
                    if info.file_size > restante:
                        raise ValueError("el paquete excede el limite de extraccion")
                    os.makedirs(os.path.dirname(destino), exist_ok=True)
                    extraido += _extraer_entrada(archivo, nombre, destino, restante)
                    if limpio == _PCK_RUTA:
                        _ESTADO["pck"] = destino
    except Exception:
        # Sin esto un zip corrupto deja el temporal huerfano en el disco del usuario.
        liberar()
        raise

    return _ESTADO["pck"] is not None


def liberar() -> None:
    """Purga RAM y borra el directorio temporal (mejor esfuerzo)."""
    for clave in ("cuenta", "sesion", "version", "manifest", "pck"):
        _ESTADO[clave] = None
    tmpdir = _ESTADO.get("tmpdir")
    if tmpdir and os.path.isdir(tmpdir):
        shutil.rmtree(tmpdir, ignore_errors=True)
    _ESTADO["tmpdir"] = None


def config_cuenta() -> dict | None:
    return _ESTADO["cuenta"]


def config_sesion() -> dict | None:
    return _ESTADO["sesion"]


def ruta_pck() -> str | None:
    return _ESTADO["pck"]


def dir_temporal() -> str | None:
    return _ESTADO["tmpdir"]


def _main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("uso: python cargador_volatil.py <zip>", file=sys.stderr)
        return 2
    with open(argv[1], "rb") as f:
        datos = f.read()
    ok = montar_paquete(datos)
    print("montado:", ok)
    print("cuenta:", config_cuenta())
    print("sesion:", config_sesion())
    print("pck:", ruta_pck())
    liberar()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv))
