from datetime import datetime, timedelta, timezone
import hashlib
from pathlib import Path
import uuid

import pytest

from STM_HRTS.estado import (
    ArtifactSignatureError,
    ArtifactSigner,
    AuthorizationDenied,
    LucIAWorldFacade,
    ProofOfPresence,
    WorldStore,
)


class _Verifier:
    def verify(self, proof, *, now):
        return proof.proof == b"valid-proof"


class _Acl:
    def authorize(self, subject, action, resource):
        return subject == "peer-a" and action.startswith("world.")


def _proof(**changes):
    value = {
        "subject": "peer-a", "audience": "lucia-world-store",
        "expires_at": datetime.now(timezone.utc) + timedelta(minutes=1),
        "nonce": uuid.uuid4().hex, "proof": b"valid-proof",
    }
    value.update(changes)
    return ProofOfPresence(**value)


def _facade(tmp_path):
    signer = ArtifactSigner.generar()
    trusted = {signer.key_id: signer.public_key}
    facade = LucIAWorldFacade(
        WorldStore(tmp_path / "store"), audience="lucia-world-store",
        proof_verifier=_Verifier(), acl=_Acl(), signer=signer, trusted_keys=trusted,
    )
    return facade, trusted, signer


def _delta():
    return {
        "delta_id": "delta-1", "island_id": "island-a", "origin_node_id": "node-a",
        "sequence": 1, "operation": {"kind": "set", "value": 1}, "asset_hashes": [],
    }


def test_fachada_lucia_guarda_y_verifica_manifiesto_firmado(tmp_path):
    facade, _, _ = _facade(tmp_path)
    assert facade.aplicar_delta(_proof(), _delta()) is True
    assert facade.verificar_manifest_firmado()
    signature_file = tmp_path / "store" / "world-cache" / "v1" / "manifest.json.sig.json"
    assert signature_file.is_file()


def test_fachada_exige_y_conserva_sobre_firmado_del_snapshot(tmp_path):
    facade, trusted, signer = _facade(tmp_path)
    facade.aplicar_delta(_proof(), _delta())
    snapshot = tmp_path / "world.zip"
    facade.crear_snapshot(_proof(), snapshot)
    sidecar = snapshot.with_name(snapshot.name + ".sig.json")
    assert sidecar.is_file()

    restored = facade.restaurar_snapshot(_proof(), snapshot, tmp_path / "restored")
    restored_facade = LucIAWorldFacade(
        restored, audience="lucia-world-store", proof_verifier=_Verifier(), acl=_Acl(),
        signer=signer, trusted_keys=trusted,
    )
    assert restored_facade.verificar_manifest_firmado()

    sidecar.unlink()
    with pytest.raises(ArtifactSignatureError):
        facade.restaurar_snapshot(_proof(), snapshot, tmp_path / "unsigned-restore")
    assert not (tmp_path / "unsigned-restore").exists()


def test_fachada_rechaza_sobre_alterado_y_manifiesto_modificado(tmp_path):
    facade, trusted, signer = _facade(tmp_path)
    facade.aplicar_delta(_proof(), _delta())
    manifest_path = tmp_path / "store" / "world-cache" / "v1" / "manifest.json"
    manifest = manifest_path.read_text(encoding="utf-8").replace('"generation":1', '"generation":2')
    manifest_path.write_text(manifest, encoding="utf-8")
    with pytest.raises(ArtifactSignatureError):
        facade.aplicar_delta(_proof(), {**_delta(), "delta_id": "delta-2", "sequence": 2})

    clean_facade, clean_trusted, clean_signer = _facade(tmp_path / "other")
    clean_facade.aplicar_delta(_proof(), _delta())
    snapshot = tmp_path / "signed.zip"
    clean_facade.crear_snapshot(_proof(), snapshot)
    sidecar = snapshot.with_name(snapshot.name + ".sig.json")
    envelope = sidecar.read_text(encoding="utf-8").replace(clean_signer.key_id, "0" * 64)
    sidecar.write_text(envelope, encoding="utf-8")
    with pytest.raises(ArtifactSignatureError):
        clean_facade.restaurar_snapshot(_proof(), snapshot, tmp_path / "altered-restore")
    assert not (tmp_path / "altered-restore").exists()

    untrusted_facade, _, _ = _facade(tmp_path / "untrusted-target")
    with pytest.raises(ArtifactSignatureError):
        untrusted_facade.restaurar_snapshot(
            _proof(), snapshot, tmp_path / "unknown-key-restore"
        )
    assert not (tmp_path / "unknown-key-restore").exists()


def test_fachada_deniega_pop_acl_y_clave_confiable_antes_de_escribir(tmp_path):
    facade, trusted, signer = _facade(tmp_path)
    with pytest.raises(AuthorizationDenied):
        facade.aplicar_delta(_proof(proof=b"invalid"), _delta())
    assert not (tmp_path / "store" / "world-cache" / "v1" / "events" / "island-a.ndjson").exists()

    with pytest.raises(ValueError, match="clave firmante"):
        LucIAWorldFacade(
            WorldStore(tmp_path / "untrusted"), audience="lucia-world-store",
            proof_verifier=_Verifier(), acl=_Acl(), signer=signer, trusted_keys={},
        )


def test_documento_debate_desplazado_conserva_hash_conocido():
    repo_root = Path(__file__)
    for _ in range(7):
        repo_root = repo_root.parent
    document = (
        repo_root
        / "VersionDesesion/SistemaPrincipal/PRY/Archivo/DocPrincipal/"
        "ARTICULO_DEBATE_MERGE_DevAntigravityIDEIA_v2.9.6.md"
    )
    assert hashlib.sha256(document.read_bytes()).hexdigest().upper() == (
        "D72CD1E8BD82B40CAFA16AE863A3A44C0529A8786D8E205B66C1B2F470EDFD92"
    )
