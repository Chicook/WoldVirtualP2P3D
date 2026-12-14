import ast
from pathlib import Path
import time

import pytest

from STMGNRL.SistemaGeneral.mainLCSTM import Comunidad


def _claim(**overrides):
    now = time.time()
    claim = {
        "issuer_id": "peer-a", "witness_id": "peer-b", "chunk": "chunk-1",
        "pos": {"x": 1.0, "y": 2.0, "z": 3.0}, "ts": now,
        "expires_at": now + 20, "nonce": "0123456789abcdef0123456789abcdef",
        "audience": "wvp-presence", "issuer_key_id": "issuer-key-1",
        "witness_key_id": "witness-key-1", "sig_issuer": "sig-a", "sig_witness": "sig-b",
    }
    claim.update(overrides)
    return claim


def _community(verifier=lambda claim: True, authorizer=lambda subject, action, resource: True):
    return Comunidad(
        presence_verifier=verifier, presence_authorizer=authorizer,
        presence_audience="wvp-presence",
    )


def test_presencia_sin_adaptadores_reales_falla_cerrado_y_no_registra_miembros():
    community = Comunidad()
    result = community.registrar_prueba_presencia(_claim())
    assert result["ok"] is False
    assert "fail-closed" in result["motivo"]
    assert community.ledger_presencia == {}
    assert community.miembros == {}


def test_comunidad_permite_configurar_adaptadores_explicitos_y_pasa_claim_al_verificador():
    claims = []
    community = Comunidad()
    community.configurar_verificacion_presencia(
        lambda claim: claims.append(claim) or True,
        lambda subject, action, resource: True,
        audience="wvp-presence",
    )
    claim = _claim()
    assert community.registrar_prueba_presencia(claim)["ok"] is True
    assert claims == [claim]


@pytest.mark.parametrize("claim,verifier,authorizer", [
    (_claim(sig_issuer=""), lambda claim: True, lambda *args: True),
    (_claim(expires_at=time.time() - 1), lambda claim: True, lambda *args: True),
    (_claim(audience="other"), lambda claim: True, lambda *args: True),
    (_claim(), lambda claim: False, lambda *args: True),
    (_claim(), lambda claim: True, lambda *args: False),
    (_claim(nonce="short"), lambda claim: True, lambda *args: True),
    (_claim(nonce="0" * 32 + " "), lambda claim: True, lambda *args: True),
    (_claim(nonce="a" * 130), lambda claim: True, lambda *args: True),
])
def test_presencia_rechaza_claims_invalidos_sin_mutar_ledger(claim, verifier, authorizer):
    community = _community(verifier, authorizer)
    result = community.registrar_prueba_presencia(claim)
    assert result["ok"] is False
    assert community.ledger_presencia == {}
    assert community.miembros == {}
    assert community._nonces_vistos == {}


def test_presencia_valida_exige_ambas_autorizaciones_y_acepta_claim_valido():
    calls = []
    community = _community(
        lambda claim: claim["sig_issuer"] == "sig-a" and claim["sig_witness"] == "sig-b",
        lambda subject, action, resource: calls.append((subject, action, resource)) or True,
    )
    result = community.registrar_prueba_presencia(_claim())
    assert result["ok"] is True
    assert len(community.ledger_presencia) == 1
    assert {call[0] for call in calls} == {"peer-a", "peer-b"}
    assert len(calls) == 2


def test_presencia_replay_es_denegado_sin_reinsertar_claim():
    community = _community()
    claim = _claim()
    assert community.registrar_prueba_presencia(claim)["ok"] is True
    second = {**claim, "ts": time.time() + 1}
    assert community.registrar_prueba_presencia(second)["ok"] is False
    assert len(community.ledger_presencia) == 1


def test_world_store_solo_se_importa_directamente_en_capas_de_bajo_nivel():
    src_root = Path(__file__).resolve().parents[2] / "TLLDCD" / "src"
    allowed = {
        Path("STM_HRTS/estado/__init__.py"),
        Path("STM_HRTS/estado/world_security.py"),
        Path("STM_HRTS/estado/lucia_world_facade.py"),
    }
    violations = []
    for source in src_root.rglob("*.py"):
        relative = source.relative_to(src_root)
        if relative in allowed or "__pycache__" in relative.parts:
            continue
        # 2026-12-14 (F12): Actualizaciones/ guarda snapshots congelados de
        # releases (gitignored, p. ej. DAOLCDM...v2.9.7.exe/fuentes_devdao) que
        # duplican las capas permitidas; no son código vivo del árbol.
        if "Actualizaciones" in relative.parts:
            continue
        tree = ast.parse(source.read_text(encoding="utf-8-sig"), filename=str(source))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                module = node.module or ""
                direct_import = (module.endswith("estado.world_store")
                                 or module == "STM_HRTS.estado" and any(
                                     alias.name in {"WorldStore", "*"} for alias in node.names
                                 ))
                relative_store_import = node.level > 0 and module == "world_store"
            elif isinstance(node, ast.Import):
                direct_import = any(alias.name.endswith("estado.world_store") for alias in node.names)
                relative_store_import = False
            else:
                continue
            if direct_import or relative_store_import:
                violations.append(relative.as_posix())
                break
    assert violations == []
