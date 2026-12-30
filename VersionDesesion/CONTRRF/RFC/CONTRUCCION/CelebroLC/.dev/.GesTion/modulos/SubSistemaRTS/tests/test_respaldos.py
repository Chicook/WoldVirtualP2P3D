"""Pruebas sintéticas del inventario de backups, sin Releases ni borrados."""
from __future__ import annotations

import json
import zipfile

import pytest

from modulos.respaldos import BackupError, crear_inventario, verificar_inventario


COMMIT = "a" * 40


def test_crear_y_verificar_backup_sintetico(tmp_path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "README.md").write_text("hello\n", encoding="utf-8")
    (source / "src.py").write_text("print('hi')\n", encoding="utf-8")
    output = tmp_path / "backup.zip"

    created = crear_inventario(source, ["README.md", "src.py"], output,
                               source_commit=COMMIT, release_tag="v-test",
                               classification="source")
    verified = verificar_inventario(output, expected_commit=COMMIT)

    assert created["entry_count"] == 2
    assert created["archive_sha256"] == verified["archive_sha256"]
    assert verified["total_size_bytes"] == (source / "README.md").stat().st_size + (source / "src.py").stat().st_size


def test_no_sobrescribe_backup_existente(tmp_path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "file.txt").write_text("hello", encoding="utf-8")
    output = tmp_path / "backup.zip"
    output.write_bytes(b"preserve")
    with pytest.raises(BackupError):
        crear_inventario(source, ["file.txt"], output, source_commit=COMMIT,
                         release_tag="v-test", classification="source")
    assert output.read_bytes() == b"preserve"


@pytest.mark.parametrize("name", ["../escape.txt", "C:/outside.txt", "credentials/token.txt", ".env"])
def test_rechaza_rutas_no_seguras_y_sensibles(tmp_path, name: str) -> None:
    source = tmp_path / "source"
    source.mkdir()
    candidate = source / "safe.txt"
    candidate.write_text("x", encoding="utf-8")
    with pytest.raises(BackupError):
        crear_inventario(source, [name], tmp_path / "bad.zip", source_commit=COMMIT,
                         release_tag="v-test", classification="source")


def test_verificador_detecta_hash_modificado_en_manifiesto(tmp_path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "file.txt").write_text("original", encoding="utf-8")
    output = tmp_path / "backup.zip"
    crear_inventario(source, ["file.txt"], output, source_commit=COMMIT,
                     release_tag="v-test", classification="source")

    altered = tmp_path / "altered.zip"
    with zipfile.ZipFile(output, "r") as original, zipfile.ZipFile(altered, "w") as target:
        for info in original.infolist():
            data = original.read(info.filename)
            if info.filename == "file.txt":
                data = b"tampered"
            target.writestr(info.filename, data)

    with pytest.raises(BackupError):
        verificar_inventario(altered)


def test_rechaza_zip_sin_manifiesto_y_zip_slip(tmp_path) -> None:
    missing = tmp_path / "missing.zip"
    with zipfile.ZipFile(missing, "w") as archive:
        archive.writestr("file.txt", "content")
    with pytest.raises(BackupError):
        verificar_inventario(missing)

    unsafe = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(unsafe, "w") as archive:
        archive.writestr("../escape", "content")
    with pytest.raises(BackupError):
        verificar_inventario(unsafe)
