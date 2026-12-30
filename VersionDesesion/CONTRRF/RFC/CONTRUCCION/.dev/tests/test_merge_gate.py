"""Tests del gate de merge (R1): loader remoto, init revisado y PCK."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

DEV_DIR = Path(__file__).resolve().parent.parent
if str(DEV_DIR) not in sys.path:
    sys.path.insert(0, str(DEV_DIR))

import modulos.merge_gate as gate  # noqa: E402
from modulos.merge_gate import revisar_arbol  # noqa: E402


def _init_ok(destino: Path, monkeypatch) -> Path:
    archivo = destino / "STM_HRTS" / "opencode" / "init"
    archivo.parent.mkdir(parents=True, exist_ok=True)
    contenido = b"init revisado"
    archivo.write_bytes(contenido)
    monkeypatch.setattr(
        gate, "HASHES_INIT_PERMITIDOS", {hashlib.sha256(contenido).hexdigest()}
    )
    return archivo


def test_arbol_limpio_pasa(tmp_path: Path, monkeypatch) -> None:
    _init_ok(tmp_path, monkeypatch)
    informe = revisar_arbol(tmp_path)
    assert informe["ok"], informe["errores"]


def test_loader_remoto_bloquea(tmp_path: Path, monkeypatch) -> None:
    _init_ok(tmp_path, monkeypatch)
    loader = tmp_path / "STM_HRTS" / "STM_DEF" / "utils" / "session.py"
    loader.parent.mkdir(parents=True, exist_ok=True)
    loader.write_text("x = 1\n", encoding="utf-8")

    informe = revisar_arbol(tmp_path)

    assert not informe["ok"]
    assert any("loader remoto" in error for error in informe["errores"])


def test_import_al_loader_bloquea(tmp_path: Path, monkeypatch) -> None:
    _init_ok(tmp_path, monkeypatch)
    consumidor = tmp_path / "STM_HRTS" / "STM_DEF" / "__main__.py"
    consumidor.parent.mkdir(parents=True, exist_ok=True)
    consumidor.write_text("import utils.session\n", encoding="utf-8")

    informe = revisar_arbol(tmp_path)

    assert not informe["ok"]
    assert any("import al loader" in error for error in informe["errores"])


def test_init_con_hash_no_revisado_bloquea(tmp_path: Path, monkeypatch) -> None:
    archivo = _init_ok(tmp_path, monkeypatch)
    archivo.write_bytes(b"init alterado")

    informe = revisar_arbol(tmp_path)

    assert not informe["ok"]
    assert any("hash no revisado" in error for error in informe["errores"])


def test_pck_incoherente_bloquea(tmp_path: Path, monkeypatch) -> None:
    _init_ok(tmp_path, monkeypatch)
    (tmp_path / "VSC#").mkdir()
    (tmp_path / "VSC#" / "wvp3d.pck").write_bytes(b"pck de prueba")
    (tmp_path / "VERSION.json").write_text(
        json.dumps({"pck_sha256": "0" * 64, "pck_bytes": 1}), encoding="utf-8"
    )

    informe = revisar_arbol(tmp_path)

    assert not informe["ok"]
    assert any("PCK no coincide" in error for error in informe["errores"])
