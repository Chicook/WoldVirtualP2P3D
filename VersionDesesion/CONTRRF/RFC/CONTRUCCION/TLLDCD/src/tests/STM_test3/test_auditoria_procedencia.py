"""Política de auditoría de procedencia con manifiestos sintéticos inertes."""
from __future__ import annotations

import copy
import json
import subprocess

import pytest

from STM_HRTS.STM_DEF.auditoria_procedencia import (
    auditar_evidencia,
    capturar_identidad_commit,
    leer_y_auditar_evidencia,
)
from modulos.conflictos import provenance as implementacion_dev


SHA_RESULTADO = "a" * 40
SHA_BASE = "b" * 40


def _evidencia_valida() -> dict:
    return {
        "schema_version": 1,
        "result_sha": SHA_RESULTADO,
        "commit": {
            "sha": SHA_RESULTADO,
            "author": "reviewed-author",
            "committer": "reviewed-committer",
            "identity_reviewed": True,
            "credential_audit": {
                "exposure_assessed": True,
                "material_in_report": False,
                "rotation": "completed",
            },
            "related_history": {
                "same_actor_reviewed": True,
                "opencode_paths_reviewed": True,
                "range": "b43a9f03..current-head",
            },
            "session_module_absent": True,
            "session_import_absent": True,
        },
        "opencode_init": {
            "decision": "removed",
            "path_absent": True,
            "entrypoint_clean": True,
        },
        "deletions": {
            "baseline_commit": SHA_BASE,
            "reported_count": 2,
            "verified_count": 2,
            "count_reconciled": True,
            "paths": [
                {
                    "path": "assets/duplicate.bin",
                    "deleted_sha256": "c" * 64,
                    "reference_sha256": "c" * 64,
                    "classification": "identical",
                },
                {
                    "path": "src/legacy.py",
                    "deleted_sha256": "d" * 64,
                    "reference_sha256": "e" * 64,
                    "classification": "code_divergent",
                    "review_disposition": "keep_reference",
                },
            ],
        },
        "ci": {
            "run_id": 84,
            "status": "completed",
            "event": "push",
            "run_url": "https://github.com/example/repo/actions/runs/84",
            "head_sha": SHA_RESULTADO,
            "required_jobs": ["python", "security"],
            "jobs": [
                {"name": "python", "status": "completed", "conclusion": "success"},
                {"name": "security", "status": "completed", "conclusion": "success"},
            ],
        },
        "pr_scope": {
            "files": [
                {"path": "src/security.py", "scope": "calidad_seguridad"},
                {"path": "tests/test_security.py", "scope": "calidad_seguridad"},
            ],
        },
        "release": {"decision": "not_publishing"},
        "chain_counters": [
            {"label": "DAO local", "source": "dao", "data_origin": "dao-ledger"},
            {"label": "RPC 8545", "source": "rpc_8545", "data_origin": "json-rpc"},
        ],
    }


def test_evidencia_completa_y_coherente_supera_politica() -> None:
    assert auditar_evidencia is implementacion_dev.auditar_evidencia
    resultado = auditar_evidencia(_evidencia_valida())

    assert resultado["aceptado"] is True
    assert resultado["bloqueos"] == []
    assert len(resultado["comprobaciones_ok"]) == 15


def test_evidencia_ausente_falla_cerrado_sin_reflejar_datos() -> None:
    resultado = auditar_evidencia({"api_token": "no-debe-aparecer-en-salida"})

    assert resultado["aceptado"] is False
    assert "sin_campos_de_credencial" in resultado["bloqueos"]
    assert "ci_remoto_real_en_sha_resultante" in resultado["bloqueos"]
    assert "no-debe-aparecer-en-salida" not in repr(resultado)


def test_rechaza_campo_de_token_sin_reflejar_el_valor() -> None:
    evidencia = _evidencia_valida()
    evidencia["api_token"] = "ghp-valor-ficticio-que-no-debe-reflejarse"

    resultado = auditar_evidencia(evidencia)

    assert resultado["aceptado"] is False
    assert "sin_campos_de_credencial" in resultado["bloqueos"]
    assert "ghp-valor-ficticio-que-no-debe-reflejarse" not in repr(resultado)


def test_documento_malformado_con_tipos_no_hashables_bloquea_sin_excepcion() -> None:
    evidencia = _evidencia_valida()
    evidencia["ci"]["event"] = ["push"]
    evidencia["pr_scope"]["files"][0]["scope"] = ["calidad_seguridad"]
    evidencia["commit"]["credential_audit"]["rotation"] = ["completed"]

    resultado = auditar_evidencia(evidencia)

    assert resultado["aceptado"] is False
    assert "ci_remoto_real_en_sha_resultante" in resultado["bloqueos"]
    assert "alcance_pr_separado" in resultado["bloqueos"]
    assert "credenciales_auditadas_sin_valores" in resultado["bloqueos"]


def test_boolean_no_se_acepta_como_version_entera_del_esquema() -> None:
    evidencia = _evidencia_valida()
    evidencia["schema_version"] = True

    resultado = auditar_evidencia(evidencia)

    assert "schema_version" in resultado["bloqueos"]


def test_lector_rechaza_claves_json_duplicadas(tmp_path) -> None:
    archivo = tmp_path / "duplicate.json"
    archivo.write_text('{"schema_version":1,"schema_version":1}', encoding="utf-8")

    resultado = leer_y_auditar_evidencia(archivo)

    assert resultado["aceptado"] is False


def test_init_reconstruido_requiere_fuente_y_hash_publicado_coincidente() -> None:
    evidencia = _evidencia_valida()
    evidencia["opencode_init"] = {
        "decision": "rebuilt",
        "source_reviewed": True,
        "source_ref": "source-commit:abc1234",
        "artifact_sha256": "f" * 64,
        "published_sha256": "0" * 64,
    }

    assert "opencode_init_con_procedencia" in auditar_evidencia(evidencia)["bloqueos"]


def test_borrados_exigen_reconciliar_conteo_hashes_y_assets_unicos() -> None:
    evidencia = _evidencia_valida()
    evidencia["deletions"]["reported_count"] = 284
    evidencia["deletions"]["paths"][0]["classification"] = "unique_asset"

    resultado = auditar_evidencia(evidencia)

    assert "conteo_borrados_reconciliado" in resultado["bloqueos"]
    assert "hashes_borrados_y_unicidad" in resultado["bloqueos"]


def test_ci_debe_ser_real_requerido_y_corresponder_al_sha_resultante() -> None:
    evidencia = _evidencia_valida()
    evidencia["ci"]["head_sha"] = SHA_BASE
    evidencia["ci"]["jobs"][1]["conclusion"] = "failure"

    assert "ci_remoto_real_en_sha_resultante" in auditar_evidencia(evidencia)["bloqueos"]


def test_separacion_pr_rechaza_mezcla_de_higiene_y_seguridad() -> None:
    evidencia = _evidencia_valida()
    evidencia["pr_scope"]["files"].append(
        {"path": "archive/duplicate.py", "scope": "limpieza_duplicados"}
    )

    assert "alcance_pr_separado" in auditar_evidencia(evidencia)["bloqueos"]


def test_release_rechaza_tag_existente_o_hash_de_asset_distinto() -> None:
    evidencia = _evidencia_valida()
    evidencia["release"] = {
        "decision": "publishing",
        "tag": "v3.0.0",
        "tag_previously_exists": True,
        "tag_target_sha": SHA_RESULTADO,
        "artifacts": [
            {"name": "viewer.zip", "sha256": "1" * 64, "published_sha256": "2" * 64}
        ],
    }

    assert "tag_y_hashes_trazables" in auditar_evidencia(evidencia)["bloqueos"]


def test_contadores_ethereum_no_pueden_compartir_origen_o_etiqueta() -> None:
    evidencia = _evidencia_valida()
    evidencia["chain_counters"][1]["source"] = "dao"
    evidencia["chain_counters"][1]["label"] = "DAO local"

    assert "contadores_blockchain_distinguidos" in auditar_evidencia(evidencia)["bloqueos"]


def test_lector_json_limita_tamano_y_no_retorna_el_documento(tmp_path) -> None:
    archivo = tmp_path / "evidence.json"
    archivo.write_text(json.dumps(_evidencia_valida()), encoding="utf-8")
    resultado = leer_y_auditar_evidencia(archivo)
    assert resultado["aceptado"] is True
    assert "credential_audit" not in repr(resultado)


def test_captura_identidad_git_es_de_solo_lectura_y_revision_validada(tmp_path) -> None:
    subprocess.run(["git", "init", str(tmp_path)], check=True, capture_output=True)
    archivo = tmp_path / "sample.txt"
    archivo.write_text("fixture", encoding="utf-8")
    subprocess.run(["git", "-C", str(tmp_path), "add", "sample.txt"], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(tmp_path), "-c", "user.name=Fixture Author",
         "-c", "user.email=fixture@example.invalid", "commit", "-m", "fixture"],
        check=True, capture_output=True,
    )
    revision = subprocess.run(
        ["git", "-C", str(tmp_path), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()

    identidad = capturar_identidad_commit(tmp_path, revision)

    assert identidad["sha"] == revision
    assert identidad["author"] == "Fixture Author"
    assert identidad["committer"] == "Fixture Author"
    with pytest.raises(ValueError, match="formato inválido"):
        capturar_identidad_commit(tmp_path, "HEAD; dangerous")
