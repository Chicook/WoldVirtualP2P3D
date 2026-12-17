"""Pruebas del detector Git con repositorios descartables y logs sintéticos."""
from __future__ import annotations

import subprocess
from pathlib import Path
import json

import pytest

from modulos.detector_conflictos import (
    analizar_salida_verificacion,
    detectar_marcadores_conflicto,
    diagnosticar,
    simular_merge,
)
from modulos.conflictos.log_parser import redactar


DEV_ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("fixture", json.loads(
    (DEV_ROOT / "tests/fixtures/diagnostics/logs.json").read_text(encoding="utf-8")
)["fixtures"], ids=lambda fixture: fixture["id"])
def test_fixtures_logs_python_canonicos(fixture: dict) -> None:
    result = analizar_salida_verificacion(fixture["log"], fuente=fixture["source"])
    assert result["errores"] == fixture["expected_errors"]
    assert result["advertencias"] == fixture["expected_warnings"]
    assert sorted({item["codigo"] for item in result["hallazgos"]}) == sorted(fixture["expected_codes"])
    serialized = json.dumps(result, ensure_ascii=False)
    assert all(value not in serialized for value in fixture["must_not_contain"])


def test_redaction_uses_stable_root_tokens_for_machine_specific_paths() -> None:
    assert redactar(r"D:\a\private-user\workspace\file.cs") == "[PATH]"
    assert redactar("/home/runner/private-user/workspace/file.cs") == "[PATH]"


def test_legacy_module_remains_compatible_facade() -> None:
    from modulos import detector_conflictos as legacy

    assert legacy.simular_merge is simular_merge
    assert legacy.analizar_salida_verificacion is analizar_salida_verificacion


def test_fixtures_compartidos_tienen_paridad_python_csharp() -> None:
    proyecto = DEV_ROOT / "DiagnosticoRepositorio" / "DiagnosticoRepositorio.csproj"
    fixtures = json.loads(
        (DEV_ROOT / "tests/fixtures/diagnostics/logs.json").read_text(encoding="utf-8")
    )["fixtures"]
    for fixture in fixtures:
        python_resultado = analizar_salida_verificacion(fixture["log"], fuente=fixture["source"])
        proceso = subprocess.run(
            ["dotnet", "run", "--project", str(proyecto), "--configuration", "Release",
             "--no-build", "--", "verify-log-fixture", fixture["id"]],
            capture_output=True, text=True, timeout=90, check=False,
        )
        assert proceso.returncode == 0, proceso.stderr
        csharp_resultado = json.loads(proceso.stdout)
        assert csharp_resultado["errores"] == python_resultado["errores"]
        assert csharp_resultado["advertencias"] == python_resultado["advertencias"]
        assert sorted(item["codigo"] for item in csharp_resultado["hallazgos"]) == sorted(
            item["codigo"] for item in python_resultado["hallazgos"]
        )
        for secreto in fixture["must_not_contain"]:
            assert secreto not in proceso.stdout


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def _repo_con_dos_ramas(tmp_path: Path, *, conflicto: bool) -> tuple[Path, str, str]:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.name", "Synthetic Test")
    _git(repo, "config", "user.email", "synthetic@example.invalid")
    (repo / "source.py").write_text("primero\ncentro\ntercero\n", encoding="utf-8")
    _git(repo, "add", "source.py")
    _git(repo, "commit", "-qm", "base")
    base = _git(repo, "rev-parse", "HEAD")

    _git(repo, "checkout", "-qb", "base-side")
    (repo / "source.py").write_text(
        "lado base\ncentro\ntercero\n" if conflicto else "primero modificado\ncentro\ntercero\n",
        encoding="utf-8",
    )
    _git(repo, "commit", "-qam", "change base side")
    base_side = _git(repo, "rev-parse", "HEAD")

    _git(repo, "checkout", "-q", base)
    _git(repo, "checkout", "-qb", "head-side")
    (repo / "source.py").write_text(
        "lado head\ncentro\ntercero\n" if conflicto else "primero\ncentro\ntercero modificado\n",
        encoding="utf-8",
    )
    _git(repo, "commit", "-qam", "change head side")
    head_side = _git(repo, "rev-parse", "HEAD")
    return repo, base_side, head_side


def test_simula_conflicto_real_sin_cambiar_refs_index_ni_checkout(tmp_path) -> None:
    repo, base, head = _repo_con_dos_ramas(tmp_path, conflicto=True)
    estado_antes = _git(repo, "status", "--porcelain")
    refs_antes = _git(repo, "show-ref")
    rama_antes = _git(repo, "branch", "--show-current")

    resultado = simular_merge(repo, base, head)

    assert resultado["estado"] == "conflictos"
    assert resultado["conflictos"] == ["source.py"]
    assert resultado["solapamientos"] == ["source.py"]
    assert _git(repo, "status", "--porcelain") == estado_antes
    assert _git(repo, "show-ref") == refs_antes
    assert _git(repo, "branch", "--show-current") == rama_antes


def test_reporte_distingue_solapamiento_autocombinable_de_conflicto(tmp_path) -> None:
    repo, base, head = _repo_con_dos_ramas(tmp_path, conflicto=False)

    resultado = simular_merge(repo, base, head)

    assert resultado["estado"] == "limpio"
    assert resultado["conflictos"] == []
    assert resultado["solapamientos"] == ["source.py"]
    assert resultado["revision_semantica"] == ["source.py"]


def test_detecta_marcadores_en_fuentes_y_omite_entorno_virtual(tmp_path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    fuente = repo / "src" / "sample.cs"
    fuente.parent.mkdir()
    fuente.write_text("class C {\n<<<<<<< HEAD\n=======\n>>>>>>> other\n}\n", encoding="utf-8")
    ignorado = repo / ".dev" / "venv" / "generated.py"
    ignorado.parent.mkdir(parents=True)
    ignorado.write_text("<<<<<<< generated\n", encoding="utf-8")
    _git(repo, "add", "src/sample.cs")

    resultado = detectar_marcadores_conflicto(repo)

    assert [(h["ruta"], h["linea"]) for h in resultado["hallazgos"]] == [
        ("src/sample.cs", 2), ("src/sample.cs", 3), ("src/sample.cs", 4)
    ]
    assert resultado["incompleto"] is False


def test_analiza_errores_warnings_pytest_y_redacta_secrets() -> None:
    salida = "\n".join([
        r"D:\a\repo\MainWindow.xaml.cs(2057,17): error CS0103: Name 'token=ghp_abcdefghijklmnopqrstuvwxyz123456' missing",
        "Services.cs(10,3): warning CS8602: possible null dereference",
        "FAILED tests/test_sample.py::test_case - AssertionError: failed",
        "1 failed, 4 passed in 0.2s",
    ])

    resultado = analizar_salida_verificacion(salida, fuente="synthetic-ci")

    assert resultado["errores"] == 2
    assert resultado["advertencias"] == 1
    assert {h["codigo"] for h in resultado["hallazgos"]} == {
        "CS0103", "CS8602", "PYTEST_FAILED"
    }
    assert "ghp_abcdefghijklmnopqrstuvwxyz123456" not in repr(resultado)
    assert "token=[REDACTED]" in repr(resultado)


def test_resumen_combina_conflictos_marcadores_y_fallos_de_ci(tmp_path) -> None:
    repo, base, head = _repo_con_dos_ramas(tmp_path, conflicto=True)
    (repo / "unresolved.py").write_text("<<<<<<< HEAD\n", encoding="utf-8")

    resultado = diagnosticar(repo, base, head, {"ci": "error CS0103: unresolved name"})

    assert resultado["bloquea"] is True
    assert resultado["merge"]["conflictos"] == ["source.py"]
    assert resultado["marcadores_checkout"]["hallazgos"]
    assert resultado["checks"]["ci"]["errores"] == 1
