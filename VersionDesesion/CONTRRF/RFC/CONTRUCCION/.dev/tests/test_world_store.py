import hashlib
import zipfile

import pytest

from STM_HRTS.estado import (
    MAX_PAYLOAD,
    CorruptJournalError,
    DeltaConflictError,
    ManifestError,
    SequenceGapError,
    SnapshotError,
    WorldStore,
    WorldStoreError,
)


def _delta(**overrides):
    value = {
        "delta_id": "delta-1",
        "island_id": "island-a",
        "origin_node_id": "node-a",
        "sequence": 1,
        "operation": {"kind": "set", "path": "assets/object-1", "value": {"x": 1}},
        "asset_hashes": [],
    }
    value.update(overrides)
    return value


def test_asset_se_guarda_por_hash_y_delta_se_aplica_idempotentemente(tmp_path):
    store = WorldStore(tmp_path, max_payload_bytes=4096)
    asset = b"asset-v1"
    digest = store.guardar_asset(asset)
    delta = _delta(asset_hashes=[digest])

    assert digest == hashlib.sha256(asset).hexdigest()
    assert store.ruta_asset(digest).read_bytes() == asset
    assert store.aplicar_delta(delta) is True
    assert store.aplicar_delta(delta) is False
    assert list(store.iterar_deltas("island-a")) == [delta]


def test_rechaza_delta_que_supera_max_payload(tmp_path):
    store = WorldStore(tmp_path, max_payload_bytes=128)

    with pytest.raises(ValueError, match="max_payload_bytes"):
        store.aplicar_delta(_delta(operation={"kind": "set", "payload": "x" * 256}))


def test_rechaza_asset_ausente_y_secuencia_con_hueco(tmp_path):
    store = WorldStore(tmp_path, max_payload_bytes=4096)
    digest = hashlib.sha256(b"no-local").hexdigest()

    with pytest.raises(WorldStoreError, match="Asset ausente o corrupto"):
        store.aplicar_delta(_delta(asset_hashes=[digest]))
    with pytest.raises(SequenceGapError, match="Falta secuencia"):
        store.aplicar_delta(_delta(sequence=2))
    assert store.secuencia_esperada("island-a", "node-a") == 1


def test_rechaza_identificadores_con_traversal(tmp_path):
    store = WorldStore(tmp_path, max_payload_bytes=4096)

    with pytest.raises(ValueError, match="island_id inválido"):
        store.aplicar_delta(_delta(island_id="../outside"))


def test_journal_corrupto_falla_cerrado(tmp_path):
    store = WorldStore(tmp_path, max_payload_bytes=4096)
    journal = tmp_path / "world-cache" / "v1" / "events" / "island-a.ndjson"
    journal.parent.mkdir(parents=True)
    journal.write_text('{"delta_id":"old"}\n', encoding="utf-8")

    with pytest.raises(CorruptJournalError):
        store.aplicar_delta(_delta())


def test_serializacion_rechaza_nan(tmp_path):
    store = WorldStore(tmp_path, max_payload_bytes=4096)

    with pytest.raises(ValueError, match="JSON finito"):
        store.aplicar_delta(_delta(operation={"value": float("nan")}))


def test_max_payload_default_es_explicito_y_configurable(tmp_path):
    assert WorldStore(tmp_path).max_payload_bytes == MAX_PAYLOAD == 1024 * 1024
    with pytest.raises(ValueError, match="entero positivo"):
        WorldStore(tmp_path, max_payload_bytes=True)


def test_manifest_verifica_integridad_y_detecta_blob_tampered(tmp_path):
    store = WorldStore(tmp_path, max_payload_bytes=4096)
    digest = store.guardar_asset(b"asset")
    store.aplicar_delta(_delta(asset_hashes=[digest]))
    assert store.verificar_manifest() == {"valido": True, "errores": []}

    store.ruta_asset(digest).write_bytes(b"alterado")
    result = store.verificar_manifest()
    assert result["valido"] is False
    assert result["errores"]
    with pytest.raises(ManifestError):
        store.crear_snapshot(tmp_path / "no-debe-crearse.zip")
    assert not (tmp_path / "no-debe-crearse.zip").exists()


def test_reconstruccion_de_manifest_requiere_confirmacion_y_escanea_datos(tmp_path):
    store = WorldStore(tmp_path, max_payload_bytes=4096)
    store.guardar_asset(b"asset")
    store._manifest_path().unlink()

    with pytest.raises(ManifestError, match="confirmar=True"):
        store.reconstruir_manifest()
    with pytest.raises(ManifestError, match="sin manifiesto"):
        store.crear_snapshot(tmp_path / "no-manifest.zip")
    store.reconstruir_manifest(confirmar=True)
    assert store.verificar_manifest()["valido"] is True


def test_snapshot_roundtrip_verifica_manifest_assets_y_deltas(tmp_path):
    store = WorldStore(tmp_path / "source", max_payload_bytes=4096)
    asset = b"island-asset-v1"
    digest = store.guardar_asset(asset)
    delta = _delta(asset_hashes=[digest])
    store.aplicar_delta(delta)
    snapshot = tmp_path / "backups" / "world.zip"
    snapshot_hash = store.crear_snapshot(snapshot)

    restored = WorldStore.restaurar_snapshot(snapshot, tmp_path / "restored", max_payload_bytes=4096)
    assert hashlib.sha256(snapshot.read_bytes()).hexdigest() == snapshot_hash
    assert restored.verificar_manifest() == {"valido": True, "errores": []}
    assert restored.ruta_asset(digest).read_bytes() == asset
    assert list(restored.iterar_deltas("island-a")) == [delta]


def test_snapshot_incompleto_no_publica_directorio_destino(tmp_path):
    store = WorldStore(tmp_path / "source", max_payload_bytes=4096)
    store.aplicar_delta(_delta())
    snapshot = tmp_path / "complete.zip"
    store.crear_snapshot(snapshot)
    incomplete = tmp_path / "incomplete.zip"
    with zipfile.ZipFile(snapshot, "r") as source, zipfile.ZipFile(incomplete, "w") as target:
        names = source.namelist()
        omit = next(name for name in names if name.startswith("world-cache/v1/events/"))
        for name in names:
            if name != omit:
                target.writestr(name, source.read(name))

    destination = tmp_path / "restore-target"
    with pytest.raises(SnapshotError, match="incompleto"):
        WorldStore.restaurar_snapshot(incomplete, destination, max_payload_bytes=4096)
    assert not destination.exists()
    assert store.verificar_manifest()["valido"] is True


def test_restore_no_sobrescribe_destino_existente(tmp_path):
    store = WorldStore(tmp_path / "source", max_payload_bytes=4096)
    store.aplicar_delta(_delta())
    snapshot = tmp_path / "world.zip"
    store.crear_snapshot(snapshot)
    destination = tmp_path / "existing"
    destination.mkdir()
    marker = destination / "keep.txt"
    marker.write_text("state-previo", encoding="utf-8")

    with pytest.raises(FileExistsError):
        WorldStore.restaurar_snapshot(snapshot, destination, max_payload_bytes=4096)
    assert marker.read_text(encoding="utf-8") == "state-previo"


def test_snapshot_corrupto_no_altera_origen_ni_crea_destino(tmp_path):
    store = WorldStore(tmp_path / "source", max_payload_bytes=4096)
    store.aplicar_delta(_delta())
    snapshot = tmp_path / "world.zip"
    store.crear_snapshot(snapshot)
    corrupted = tmp_path / "corrupt.zip"
    with zipfile.ZipFile(snapshot, "r") as source, zipfile.ZipFile(corrupted, "w") as target:
        event_name = next(name for name in source.namelist() if name.startswith("world-cache/v1/events/"))
        for name in source.namelist():
            contents = source.read(name)
            if name == event_name:
                contents = contents.replace(b'"kind":"set"', b'"kind":"bad"')
            target.writestr(name, contents)
    destination = tmp_path / "restore-target"

    with pytest.raises(SnapshotError):
        WorldStore.restaurar_snapshot(corrupted, destination, max_payload_bytes=4096)
    assert not destination.exists()
    assert store.verificar_manifest()["valido"] is True


def test_colisiones_de_delta_id_y_secuencia_no_sobrescriben(tmp_path):
    store = WorldStore(tmp_path, max_payload_bytes=4096)
    original = _delta()
    assert store.aplicar_delta(original) is True
    with pytest.raises(DeltaConflictError, match="delta_id"):
        store.aplicar_delta(_delta(operation={"kind": "other"}))
    with pytest.raises(DeltaConflictError, match="Conflicto de secuencia"):
        store.aplicar_delta(_delta(delta_id="delta-2"))
    assert list(store.iterar_deltas("island-a")) == [original]


def test_origenes_distintos_tienen_secuencias_independientes(tmp_path):
    store = WorldStore(tmp_path, max_payload_bytes=4096)
    assert store.aplicar_delta(_delta()) is True
    segundo_origen = _delta(
        delta_id="delta-b-1",
        origin_node_id="node-b",
        sequence=1,
        operation={"kind": "set", "path": "assets/object-2", "value": {"x": 2}},
    )
    assert store.aplicar_delta(segundo_origen) is True
    assert store.secuencia_esperada("island-a", "node-a") == 2
    assert store.secuencia_esperada("island-a", "node-b") == 2


def test_manifest_corrupto_no_se_sobrescribe_sin_reconstruccion_explicita(tmp_path):
    store = WorldStore(tmp_path, max_payload_bytes=4096)
    store.guardar_asset(b"asset")
    manifest_path = store._manifest_path()
    manifest = manifest_path.read_text(encoding="utf-8").replace('"generation":1', '"generation":2')
    manifest_path.write_text(manifest, encoding="utf-8")

    with pytest.raises(ManifestError):
        store.guardar_asset(b"another asset")
    assert store.verificar_manifest()["valido"] is False


def test_snapshot_no_sobrescribe_archivo_preexistente(tmp_path):
    store = WorldStore(tmp_path / "source", max_payload_bytes=4096)
    store.aplicar_delta(_delta())
    snapshot = tmp_path / "world.zip"
    store.crear_snapshot(snapshot)
    original = snapshot.read_bytes()

    with pytest.raises(FileExistsError):
        store.crear_snapshot(snapshot)
    assert snapshot.read_bytes() == original


def test_limite_expandido_de_snapshot_no_publica_restore(tmp_path):
    store = WorldStore(tmp_path / "source", max_payload_bytes=4096)
    store.aplicar_delta(_delta())
    snapshot = tmp_path / "world.zip"
    store.crear_snapshot(snapshot)
    destination = tmp_path / "restore-target"

    with pytest.raises(SnapshotError, match="max_snapshot_bytes"):
        WorldStore.restaurar_snapshot(
            snapshot, destination, max_payload_bytes=4096, max_snapshot_bytes=32
        )
    assert not destination.exists()
