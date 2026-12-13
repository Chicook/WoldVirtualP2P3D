from datetime import datetime, timedelta, timezone
import uuid

import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from STM_HRTS.estado import (
    ArtifactSignatureError,
    ArtifactSigner,
    AuthorizationDenied,
    ProofOfPresence,
    WorldStore,
    WorldStoreGuard,
)


class _ProofVerifier:
    def __init__(self, result=True):
        self.result = result
        self.calls = 0

    def verify(self, proof, *, now):
        self.calls += 1
        return self.result


class _Acl:
    def __init__(self, result=True):
        self.result = result
        self.calls = 0

    def authorize(self, subject, action, resource):
        self.calls += 1
        return self.result


def _proof(**changes):
    values = {
        "subject": "peer-a",
        "audience": "world-store",
        "expires_at": datetime.now(timezone.utc) + timedelta(minutes=1),
        "nonce": uuid.uuid4().hex,
        "proof": b"opaque-proof",
    }
    values.update(changes)
    return ProofOfPresence(**values)


def _delta():
    return {
        "delta_id": "d1", "island_id": "island-a", "origin_node_id": "node-a",
        "sequence": 1, "operation": {"kind": "set"}, "asset_hashes": [],
    }


def test_firma_manifest_y_snapshot_se_verifica_y_rechaza_alteraciones(tmp_path):
    signer = ArtifactSigner.generar()
    trusted = {signer.key_id: signer._private_key.public_key()}
    manifest = {"generation": 2, "assets": [], "islands": {}}
    manifest_sig = signer.firmar_manifiesto(manifest)
    assert ArtifactSigner.verificar_manifiesto(manifest, manifest_sig, trusted)
    with pytest.raises(ArtifactSignatureError):
        ArtifactSigner.verificar_manifiesto({**manifest, "generation": 3}, manifest_sig, trusted)

    snapshot = tmp_path / "snapshot.zip"
    snapshot.write_bytes(b"snapshot bytes")
    snapshot_sig = signer.firmar_snapshot(snapshot)
    assert ArtifactSigner.verificar_snapshot(snapshot, snapshot_sig, trusted)
    snapshot.write_bytes(b"tampered bytes")
    with pytest.raises(ArtifactSignatureError):
        ArtifactSigner.verificar_snapshot(snapshot, snapshot_sig, trusted)


def test_firma_rechaza_sobre_alterado_y_clave_no_confiable(tmp_path):
    signer = ArtifactSigner.generar()
    manifest = {"generation": 1}
    signature = signer.firmar_manifiesto(manifest)
    altered = {**signature, "purpose": "snapshot"}
    with pytest.raises(ArtifactSignatureError):
        ArtifactSigner.verificar_manifiesto(manifest, altered, {signer.key_id: signer._private_key.public_key()})
    with pytest.raises(ArtifactSignatureError):
        ArtifactSigner.verificar_manifiesto(manifest, signature, {})
    wrong_curve = ec.generate_private_key(ec.SECP384R1()).public_key()
    with pytest.raises(ArtifactSignatureError):
        ArtifactSigner.verificar_manifiesto(manifest, signature, {signer.key_id: wrong_curve})


def test_guardian_permite_solo_con_pop_y_acl_validos_antes_de_escribir(tmp_path):
    store = WorldStore(tmp_path)
    verifier, acl = _ProofVerifier(), _Acl()
    guard = WorldStoreGuard(store, audience="world-store", proof_verifier=verifier, acl=acl)
    assert guard.aplicar_delta(_proof(), _delta()) is True
    assert verifier.calls == acl.calls == 1
    assert list(store.iterar_deltas("island-a")) == [_delta()]


def test_guardian_rechaza_replay_del_mismo_pop_antes_de_segunda_escritura(tmp_path):
    store = WorldStore(tmp_path)
    guard = WorldStoreGuard(
        store, audience="world-store", proof_verifier=_ProofVerifier(), acl=_Acl()
    )
    proof = _proof()
    guard.aplicar_delta(proof, _delta())
    with pytest.raises(AuthorizationDenied, match="Nonce PoP repetido"):
        guard.aplicar_delta(proof, {**_delta(), "delta_id": "delta-2", "sequence": 2})
    assert list(store.iterar_deltas("island-a")) == [_delta()]


@pytest.mark.parametrize("proof,verifier,acl", [
    (None, _ProofVerifier(), _Acl()),
    (_proof(audience="other"), _ProofVerifier(), _Acl()),
    (_proof(expires_at=datetime.now(timezone.utc) - timedelta(seconds=1)), _ProofVerifier(), _Acl()),
    (_proof(), None, _Acl()),
    (_proof(), _ProofVerifier(False), _Acl()),
    (_proof(), _ProofVerifier(), None),
    (_proof(), _ProofVerifier(), _Acl(False)),
])
def test_guardian_deniega_fail_closed_sin_tocar_almacen(tmp_path, proof, verifier, acl):
    store = WorldStore(tmp_path)
    guard = WorldStoreGuard(store, audience="world-store", proof_verifier=verifier, acl=acl)
    with pytest.raises(AuthorizationDenied):
        guard.aplicar_delta(proof, _delta())
    assert not (store.root / "events" / "island-a.ndjson").exists()


def test_guardian_restauracion_verifica_firma_antes_de_publicar_destino(tmp_path):
    original = WorldStore(tmp_path / "origin")
    original.aplicar_delta(_delta())
    snapshot = tmp_path / "world.zip"
    original.crear_snapshot(snapshot)
    signer = ArtifactSigner.generar()
    envelope = signer.firmar_snapshot(snapshot)
    proof_verifier, acl = _ProofVerifier(), _Acl()
    guard = WorldStoreGuard(original, audience="world-store", proof_verifier=proof_verifier, acl=acl)
    destination = tmp_path / "restored"
    restored = guard.restaurar_snapshot(
        _proof(), snapshot, destination, envelope, {signer.key_id: signer._private_key.public_key()}
    )
    assert list(restored.iterar_deltas("island-a")) == [_delta()]

    tampered = tmp_path / "tampered.zip"
    tampered.write_bytes(snapshot.read_bytes() + b"tamper")
    forbidden_destination = tmp_path / "must-not-exist"
    with pytest.raises(ArtifactSignatureError):
        guard.restaurar_snapshot(
            _proof(), tampered, forbidden_destination, envelope,
            {signer.key_id: signer._private_key.public_key()},
        )
    assert not forbidden_destination.exists()
