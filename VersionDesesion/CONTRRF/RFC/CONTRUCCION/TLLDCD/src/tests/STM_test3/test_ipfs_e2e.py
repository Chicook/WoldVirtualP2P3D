"""Pruebas de IPFS para el paquete de pesos de LucIA (F6-03).

Dos niveles, para no depender de la red ni de un daemon en cada ejecución:

- ``empaquetar`` es puro: zip + índice + SHA-256 de cada archivo.
- El round-trip real con Kubo (``ipfs add`` → ``ipfs cat``) solo se ejecuta si
  ``STMIPFS/ipfs.exe`` está presente; en CI sin binario se omite, no se falsea.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

SRC_DIR = Path(__file__).resolve().parents[2]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from STMIPFS.nodo import pesos  # noqa: E402

IPFS_BIN = SRC_DIR / "STMIPFS" / "ipfs.exe"
IPFS_DISPONIBLE = IPFS_BIN.is_file()


def test_empaquetar_incluye_indice_y_sha256(tmp_path: Path) -> None:
    a = tmp_path / "pesos.pkl"
    b = tmp_path / "agente.json"
    a.write_bytes(b"\x00\x01pesos")
    b.write_text('{"memoria": 1}', encoding="utf-8")
    inexistente = tmp_path / "no-existe.pkl"

    contenido, incluidos = pesos.empaquetar([a, b, inexistente])

    assert incluidos == ["pesos.pkl", "agente.json"]
    assert contenido
    with zipfile.ZipFile(__import__("io").BytesIO(contenido)) as paquete:
        assert set(paquete.namelist()) == {"pesos.pkl", "agente.json", pesos.INDICE}
        indice = json.loads(paquete.read(pesos.INDICE))
        assert indice["archivos"] == ["pesos.pkl", "agente.json"]
        assert indice["sha256"]["pesos.pkl"] == hashlib.sha256(b"\x00\x01pesos").hexdigest()
        assert indice["sha256"]["agente.json"] == hashlib.sha256(
            b'{"memoria": 1}'
        ).hexdigest()


@pytest.mark.skipif(not IPFS_DISPONIBLE, reason="Kubo no está en STMIPFS/ipfs.exe")
def test_kubo_add_cat_roundtrip(tmp_path: Path) -> None:
    """Kubo real: el CID devuelve exactamente los bytes y su SHA-256."""
    repositorio = tmp_path / "ipfs-repo"
    entorno = os.environ.copy()
    entorno["IPFS_PATH"] = str(repositorio)

    def kubo(*args: str, timeout: int = 120) -> subprocess.CompletedProcess:
        return subprocess.run(
            [str(IPFS_BIN), *args],
            env=entorno,
            capture_output=True,
            timeout=timeout,
            check=False,
        )

    init = kubo("init", "--profile=test")
    assert init.returncode == 0, init.stderr.decode("utf-8", errors="replace")

    carga = b"pesos-de-prueba-\x00\x01\x02"
    archivo = tmp_path / "pesos.zip"
    archivo.write_bytes(carga)

    add = kubo("add", "--quieter", "--cid-version=1", str(archivo))
    assert add.returncode == 0, add.stderr.decode("utf-8", errors="replace")
    cid = add.stdout.decode("utf-8").strip().splitlines()[-1]
    assert cid.startswith("baf"), cid

    cat = kubo("cat", cid)
    assert cat.returncode == 0, cat.stderr.decode("utf-8", errors="replace")
    assert cat.stdout == carga
    assert hashlib.sha256(cat.stdout).hexdigest() == hashlib.sha256(carga).hexdigest()
