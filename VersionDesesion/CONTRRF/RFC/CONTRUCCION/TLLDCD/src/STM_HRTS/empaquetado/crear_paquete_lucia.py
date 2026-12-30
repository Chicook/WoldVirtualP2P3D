"""Empaqueta el runtime de LucIA desde fuentes versionadas.

Parte del ``lucia_runtime_base.zip`` versionado en el repositorio (que aporta
el Python embebido) y superpone los modulos actuales de ``STM_BKCH``,
``STM_HRTS`` y ``celebro_3D``. El ZIP es determinista y lleva dentro su
``manifest.json`` con tamano y SHA-256 de cada archivo.

Uso:
    python crear_paquete_lucia.py
    python crear_paquete_lucia.py --output <ruta.zip>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import zipfile


RAIZ_SRC = Path(__file__).resolve().parents[2]
CONSTRUCCION = RAIZ_SRC.parents[2]
BASE_ZIP_POR_DEFECTO = (
    RAIZ_SRC
    / "VSC#"
    / "Visor3Ddesarrollo"
    / "Actualizaciones"
    / "DAOLCDMWoldVirtualP2P3Dv2.9.7.exe"
    / "runtime_base_v2.9.6"
    / "lucia_runtime_base.zip"
)
SALIDA_POR_DEFECTO = (
    CONSTRUCCION / ".dev" / ".SisTema" / "rebuild287" / "lucia_runtime.zip"
)
ABI = "cp315-win_amd64"

CEREBRO_BASE = (
    RAIZ_SRC
    / "MTBGT"
    / "WoldVirtualP2P3D"
    / "lucia3D"
    / "GLTF_lucIA"
    / "celebro_3D"
)
SEGURIDAD_BASE = RAIZ_SRC / "STM_HRTS"

CEREBRO_ARCHIVOS = (
    "puente_3D/servidor_lucia.py",
    "puente_3D/voz_lucia.py",
    "nucleo/__init__.py",
    "nucleo/orquestador_lucia.py",
    "STM_BKCH/__init__.py",
    "STM_BKCH/compat_local.py",
    "STM_CH/__init__.py",
    "STM_CH/rutas.py",
    "sub_sistemas/__init__.py",
    "sub_sistemas/accesores.py",
    "sub_sistemas/RPLC.py",
    "sub_sistemas/memoria_sesion.py",
    "sub_sistemas/rubrica.py",
    "sub_sistemas/voice_helpers.py",
)
SEGURIDAD_ARCHIVOS = ("__init__.py", "seguridad.py")

# Las rutas se copian tal cual bajo ``src/`` dentro del runtime. Es la lista
# minima que necesitan ``servidor_oficial.py`` y la blockchain local.
BLOCKCHAIN_ARCHIVOS = (
    "SBSTM/__init__.py",
    "SBSTM/SistemasLC/__init__.py",
    "SBSTM/SistemasLC/STM_SBTM_1/__init__.py",
    "SBSTM/SistemasLC/STM_SBTM_1/accesores.py",
    "SBSTM/SistemasLC/STM_SBTM_1/autodiagnostico.py",
    "SBSTM/SistemasLC/STM_SBTM_1/comandos.py",
    "SBSTM/SistemasLC/STM_SBTM_1/emocion.py",
    "SBSTM/SistemasLC/STM_SBTM_1/escucha.py",
    "SBSTM/SistemasLC/STM_SBTM_1/gestor_errores.py",
    "SBSTM/SistemasLC/STM_SBTM_1/IAFREE.py",
    "SBSTM/SistemasLC/STM_SBTM_2/__init__.py",
    "SBSTM/SistemasLC/STM_SBTM_2/IALOCAL.py",
    "SBSTM/SistemasLC/STM_SBTM_2/memoria_sesion.py",
    "SBSTM/SistemasLC/STM_SBTM_2/perfil.py",
    "SBSTM/SistemasLC/STM_SBTM_2/RPLC.py",
    "SBSTM/SistemasLC/STM_SBTM_2/rubrica.py",
    "SBSTM/SistemasLC/STM_SBTM_2/self_context.py",
    "SBSTM/SistemasLC/STM_SBTM_2/SNSBSTNPRB.py",
    "SBSTM/SistemasLC/STM_SBTM_2/snsbstnprb_utils.py",
    "SBSTM/SistemasLC/STM_SBTM_3/__init__.py",
    "SBSTM/SistemasLC/STM_SBTM_3/STYLOS.py",
    "SBSTM/SistemasLC/STM_SBTM_3/subsistema_evolutivo.py",
    "SBSTM/SistemasLC/STM_SBTM_3/subsistema_neural.py",
    "SBSTM/SistemasLC/STM_SBTM_3/voice_engine.py",
    "SBSTM/SistemasLC/STM_SBTM_3/voice_helpers.py",
    "STM_BKCH/__init__.py",
    "STM_BKCH/stm_bkch1/__init__.py",
    "STM_BKCH/stm_bkch1/BKSVCB.py",
    "STM_BKCH/stm_bkch1/bksvcb_net.py",
    "STM_BKCH/stm_bkch1/compat_local.py",
    "STM_BKCH/stm_bkch1/robustez_local.py",
    "STM_BKCH/stm_bkch1/servidor_oficial.py",
    "STM_CH/__init__.py",
    "STM_CH/STM_herramientas/__init__.py",
    "STM_CH/STM_herramientas/rutas.py",
    "STM_CH/STM_herramientas/rutas_json.py",
    "STM_HRTS/__init__.py",
    "STM_HRTS/seguridad.py",
    "STM_HRTS/utils/__init__.py",
    "STM_HRTS/utils/add_utils/__init__.py",
    "STM_HRTS/utils/add_utils/registro_hrts.py",
    "STM_HRTS/utils/add_utils/rutas.py",
    "STM_IA/__init__.py",
    "STM_IA/STM_Informacion/__init__.py",
    "STM_IA/STM_Informacion/conocimiento.py",
    "STM_IA/STM_Informacion/modelosIAlocal/IALOCAL/__init__.py",
    "STM_IA/STM_Informacion/modelosIAlocal/IALOCAL/gestor.py",
    "STMIPFS/__init__.py",
    "STMIPFS/SBSTMPYIPFS/__init__.py",
    "STMIPFS/SBSTMPYIPFS/ipfs_launcher.py",
)

REQUERIDOS = (
    "python/python.exe",
    "python/Lib/site.py",
    "python/DLLs/_socket.pyd",
    "python/DLLs/_ssl.pyd",
    "python/DLLs/_ctypes.pyd",
    "celebro_3D/puente_3D/servidor_lucia.py",
    "STM_HRTS/seguridad.py",
    "src/STM_BKCH/stm_bkch1/servidor_oficial.py",
    "src/STM_BKCH/stm_bkch1/BKSVCB.py",
    "src/STM_CH/blockchain_ledger.json",
)


def leer_version() -> str:
    with (RAIZ_SRC / "VERSION.json").open(encoding="utf-8") as fichero:
        return str(json.load(fichero)["version"])


def leer_base(ruta: Path) -> dict[str, bytes]:
    if not ruta.is_file():
        raise FileNotFoundError(f"Falta el runtime base: {ruta}")
    contenido: dict[str, bytes] = {}
    with zipfile.ZipFile(ruta) as paquete:
        for info in paquete.infolist():
            if info.is_dir() or info.filename == "manifest.json":
                continue
            contenido[info.filename] = paquete.read(info)
    return contenido


def agregar_fuente(
    contenido: dict[str, bytes], origen: Path, base: Path, prefijo: str
) -> None:
    if not origen.is_file():
        raise FileNotFoundError(f"Falta archivo fuente: {origen}")
    nombre = f"{prefijo}/{origen.relative_to(base).as_posix()}"
    contenido[nombre] = origen.read_bytes()


def construir(base_zip: Path) -> tuple[dict[str, bytes], str]:
    contenido = leer_base(base_zip)

    for relativa in CEREBRO_ARCHIVOS:
        agregar_fuente(contenido, CEREBRO_BASE / relativa, CEREBRO_BASE, "celebro_3D")
    for relativa in SEGURIDAD_ARCHIVOS:
        agregar_fuente(contenido, SEGURIDAD_BASE / relativa, SEGURIDAD_BASE, "STM_HRTS")
    for relativa in BLOCKCHAIN_ARCHIVOS:
        agregar_fuente(contenido, RAIZ_SRC / relativa, RAIZ_SRC, "src")
    agregar_fuente(
        contenido,
        RAIZ_SRC / "STM_CH" / "blockchain_ledger.json",
        RAIZ_SRC / "STM_CH",
        "src/STM_CH",
    )

    faltan = [nombre for nombre in REQUERIDOS if nombre not in contenido]
    if faltan:
        raise ValueError("Runtime incompleto; faltan: " + ", ".join(faltan))
    return contenido, leer_version()


def escribir_entrada(
    paquete: zipfile.ZipFile, nombre: str, datos: bytes
) -> None:
    info = zipfile.ZipInfo(nombre, date_time=(1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    paquete.writestr(info, datos, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-zip", type=Path, default=BASE_ZIP_POR_DEFECTO)
    parser.add_argument("--output", type=Path, default=SALIDA_POR_DEFECTO)
    argumentos = parser.parse_args(argv)

    contenido, version = construir(argumentos.base_zip)
    manifiesto = {
        "schema_version": 1,
        "version": version,
        "python_abi": ABI,
        "hash_algorithm": "SHA256",
        "files": [
            {
                "path": nombre,
                "size": len(datos),
                "sha256": hashlib.sha256(datos).hexdigest(),
            }
            for nombre, datos in sorted(contenido.items(), key=lambda par: par[0].casefold())
        ],
    }
    nombres = [entrada["path"] for entrada in manifiesto["files"]]

    salida = argumentos.output
    salida.parent.mkdir(parents=True, exist_ok=True)
    temporal: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=salida.parent, prefix="lucia_runtime_", suffix=".tmp", delete=False
        ) as fichero:
            temporal = Path(fichero.name)
        with zipfile.ZipFile(temporal, "w", allowZip64=True) as paquete:
            for nombre in sorted(contenido, key=str.casefold):
                escribir_entrada(paquete, nombre, contenido[nombre])
            escribir_entrada(
                paquete,
                "manifest.json",
                (json.dumps(manifiesto, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
            )
        with zipfile.ZipFile(temporal) as paquete:
            if paquete.namelist() != [*nombres, "manifest.json"]:
                raise ValueError("El ZIP no coincide con la allowlist seleccionada")
        os.replace(temporal, salida)
        temporal = None
        print(f"Creado: {salida}")
        print(
            f"v{version} / {ABI}: {len(contenido)} archivos + manifest.json; "
            f"ZIP: {salida.stat().st_size / 1024**2:.2f} MiB"
        )
        return 0
    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
