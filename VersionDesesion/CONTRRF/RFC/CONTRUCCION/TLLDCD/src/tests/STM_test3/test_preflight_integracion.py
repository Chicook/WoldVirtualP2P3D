"""F20 · Preflight de integración: simulación de merges y auditoría de deuda."""
from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[2]
RAIZ = SRC_DIR.parents[5]


def _cargar_herramienta():
    ruta = RAIZ / "tools" / "preflight_integracion.py"
    spec = importlib.util.spec_from_file_location("preflight_integracion", ruta)
    modulo = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(modulo)
    return modulo


preflight = _cargar_herramienta()


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )


def _commit(repo: Path, mensaje: str) -> None:
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.com",
         "commit", "-q", "-m", mensaje)


def _repo_nuevo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "symbolic-ref", "HEAD", "refs/heads/main")
    return repo


def test_zona_de_clasifica_rutas():
    assert preflight.zona_de("VersionDesesion/X/.dev/.github/workflows/ci.yml") == "CI/workflows"
    assert preflight.zona_de(".github/workflows/ci.yml") == "CI/workflows"
    assert preflight.zona_de("VersionDesesion/X/.dev/gestor_entorno.py") == ".dev/estado-herramientas"
    assert preflight.zona_de("VersionDesesion/X/TLLDCD/src/VERSION.json") == "VERSION.json"
    assert preflight.zona_de(
        "VersionDesesion/X/TLLDCD/src/VSC#/Visor3Ddesarrollo/RedP2P/P2PNodo.cs"
    ) == "VSC# C#/MSBuild"
    assert preflight.zona_de(
        "VersionDesesion/X/TLLDCD/src/MTBGT/WoldVirtualP2P3D/gdscrip/Red.gd"
    ) == "MTBGT 3D/GDScript"
    assert preflight.zona_de("otro/archivo.txt") == "otros"


def test_simular_merge_limpio(tmp_path: Path):
    repo = _repo_nuevo(tmp_path)
    (repo / "a.txt").write_text("a\n", encoding="utf-8")
    _commit(repo, "base")
    _git(repo, "checkout", "-q", "-b", "feature")
    (repo / "b.txt").write_text("b\n", encoding="utf-8")
    _commit(repo, "feature")
    _git(repo, "checkout", "-q", "main")

    res = preflight.simular_merge(repo, "main", "feature")
    assert res["conflictos"] == 0
    assert res["rutas"] == []
    assert res["ahead"] == 1 and res["behind"] == 0
    assert preflight.main(["--raiz", str(repo), "--base", "main", "--head", "feature"]) == 0


def test_simular_merge_detecta_conflicto_en_fuente(tmp_path: Path):
    repo = _repo_nuevo(tmp_path)
    objetivo = Path(
        "VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/"
        "HerraMientas/MainWindow.xaml.cs"
    )
    (repo / objetivo).parent.mkdir(parents=True)
    (repo / objetivo).write_text("clase A\n", encoding="utf-8")
    _commit(repo, "base")

    _git(repo, "checkout", "-q", "-b", "feature")
    (repo / objetivo).write_text("clase B\n", encoding="utf-8")
    _commit(repo, "cambio feature")

    _git(repo, "checkout", "-q", "main")
    (repo / objetivo).write_text("clase C\n", encoding="utf-8")
    _commit(repo, "cambio main")

    res = preflight.simular_merge(repo, "main", "feature")
    assert res["conflictos"] == 1
    assert res["rutas"] == [objetivo.as_posix()]
    assert res["zonas"] == {"VSC# C#/MSBuild": 1}
    assert res["tipos"].get("content") == 1
    assert res["ahead"] == 1 and res["behind"] == 1
    assert preflight.main(["--raiz", str(repo), "--base", "main", "--head", "feature"]) == 1


def test_simular_merge_detecta_modify_delete(tmp_path: Path):
    repo = _repo_nuevo(tmp_path)
    archivo = Path("VersionDesesion/X/.dev/gestor_entorno.py")
    (repo / archivo).parent.mkdir(parents=True)
    (repo / archivo).write_text("v1\n", encoding="utf-8")
    _commit(repo, "base")

    _git(repo, "checkout", "-q", "-b", "feature")
    (repo / archivo).write_text("v2 feature\n", encoding="utf-8")
    _commit(repo, "modifica feature")

    _git(repo, "checkout", "-q", "main")
    (repo / archivo).unlink()
    _commit(repo, "borra main")

    res = preflight.simular_merge(repo, "main", "feature")
    assert res["conflictos"] == 1
    assert res["rutas"] == [archivo.as_posix()]
    assert res["zonas"] == {".dev/estado-herramientas": 1}
    assert res["tipos"].get("modify/delete") == 1


def test_auditar_arbol_detecta_artefactos_y_workflows_espejo(tmp_path: Path, capsys):
    repo = _repo_nuevo(tmp_path)
    raiz = repo / "VersionDesesion" / "X" / "TLLDCD" / "src"
    ci = repo / ".github" / "workflows" / "ci.yml"
    ci.parent.mkdir(parents=True)
    ci.write_text("name: canonico\n", encoding="utf-8")
    espejo_div = repo / "VersionDesesion" / "X" / ".dev" / ".github" / "workflows" / "ci.yml"
    espejo_div.parent.mkdir(parents=True)
    espejo_div.write_text("name: distinto\n", encoding="utf-8")
    espejo_ok = repo / "VersionDesesion" / "X" / ".dev" / "SubSistemaRTS" / ".github" / "workflows" / "stm_def.yml"
    espejo_ok.parent.mkdir(parents=True)
    espejo_ok.write_text("name: canonico\n", encoding="utf-8")
    canon_ok = repo / ".github" / "workflows" / "stm_def.yml"
    canon_ok.write_text("name: canonico\n", encoding="utf-8")

    artefactos = [
        repo / "VersionDesesion" / "X" / ".dev" / "_mw_mergebase.cs",
        repo / "VersionDesesion" / "X" / ".dev" / "CopiaDeReferencia" / "copia.txt",
        repo / "VersionDesesion" / "X" / ".dev" / "CS" / "runtime" / "blocks.json",
    ]
    for a in artefactos:
        a.parent.mkdir(parents=True, exist_ok=True)
        a.write_text("x\n", encoding="utf-8")
    legitimo = repo / "VersionDesesion" / "X" / ".dev" / "CS" / "scripts" / "Compilar.ps1"
    legitimo.parent.mkdir(parents=True)
    legitimo.write_text("Write-Host ok\n", encoding="utf-8")
    _commit(repo, "arbol de prueba")

    res = preflight.auditar_arbol(repo)
    rutas_art = set(res["artefactos"])
    assert "VersionDesesion/X/.dev/_mw_mergebase.cs" in rutas_art
    assert "VersionDesesion/X/.dev/CopiaDeReferencia/copia.txt" in rutas_art
    assert "VersionDesesion/X/.dev/CS/runtime/blocks.json" in rutas_art
    assert "VersionDesesion/X/.dev/CS/scripts/Compilar.ps1" not in rutas_art
    estados = {e["ruta"]: e["estado"] for e in res["workflows_espejo"]}
    assert estados["VersionDesesion/X/.dev/.github/workflows/ci.yml"] == "divergente"
    assert estados["VersionDesesion/X/.dev/SubSistemaRTS/.github/workflows/stm_def.yml"] == "identico"

    codigo = preflight.main(["--raiz", str(repo), "--auditar", "--json"])
    assert codigo == 1
    salida = json.loads(capsys.readouterr().out)
    assert salida["total_artefactos"] == 3
    assert salida["total_espejos"] == 2
    assert preflight.main(["--raiz", str(repo), "--auditar", "--solo-informe"]) == 0


def test_referencia_invalida_devuelve_error():
    assert preflight.main(["--raiz", str(RAIZ), "--base", "no-existe-ramax", "--head", "HEAD"]) == 2
