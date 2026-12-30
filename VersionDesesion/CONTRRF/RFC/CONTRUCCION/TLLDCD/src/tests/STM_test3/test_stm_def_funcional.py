"""Casos sintéticos de las funciones puras de STM_DEF.

No ejecuta procesos, red, blockchain, cuarentena ni acciones del sistema.
"""
from __future__ import annotations

from STM_HRTS.STM_DEF.deteccion import (
    analizar_comando,
    analizar_entropia,
    analizar_fichero,
    analizar_texto,
    allowlist_obsoleta,
    entropia_shannon,
)
from STM_HRTS.STM_DEF.modelos import ALTA, LIMPIO, MEDIA, Hallazgo, Informe, clasificar


def test_text_analyzer_counts_repeated_indicator_from_inert_fixture() -> None:
    hallazgos = analizar_texto("api.ethplorer.io\napi.ethplorer.io", origen="fixture")

    assert len(hallazgos) == 1
    assert hallazgos[0].id == "c2.ethplorer"
    assert hallazgos[0].origen == "fixture"
    assert hallazgos[0].linea == 1
    assert hallazgos[0].repeticiones == 2


def test_command_analyzer_detects_without_executing_fixture() -> None:
    hallazgos = analizar_comando(["node", "init"])

    assert [hallazgo.id for hallazgo in hallazgos] == ["cmd.nodeinit"]
    assert all(hallazgo.linea == 0 for hallazgo in hallazgos)


def test_eval_detector_distinguishes_declarations_from_calls() -> None:
    declaration = analizar_texto("func eval(expression: String):\n    pass")
    invocation = analizar_texto("eval(expression)")

    assert all(hallazgo.id != "js.eval" for hallazgo in declaration)
    assert [hallazgo.id for hallazgo in invocation] == ["js.eval"]


def test_entropy_helpers_and_long_text_heuristic() -> None:
    assert entropia_shannon("") == 0.0
    assert entropia_shannon("aaaa") == 0.0
    assert analizar_entropia("A" * 1600) == []

    synthetic = "".join(chr(codepoint) for codepoint in range(33, 127)) * 20
    hallazgos = analizar_entropia(synthetic, origen="synthetic-fixture")
    assert len(hallazgos) == 1
    assert hallazgos[0].id == "heur.entropia"
    assert hallazgos[0].origen == "synthetic-fixture"


def test_file_analyzer_reads_only_a_temporary_text_fixture(tmp_path) -> None:
    fixture = tmp_path / "sample.txt"
    fixture.write_text("api.ethplorer.io", encoding="utf-8")

    hallazgos = analizar_fichero(fixture)

    assert [hallazgo.id for hallazgo in hallazgos] == ["c2.ethplorer"]


def test_report_scoring_and_verdict_are_deterministic() -> None:
    assert clasificar(0) == LIMPIO
    assert clasificar(60) == ALTA

    report = Informe(hallazgos=[Hallazgo("synthetic", ALTA, "fixture")])
    assert report.puntos() == 40
    assert report.veredicto() == MEDIA


def test_detection_allowlist_contains_no_stale_paths() -> None:
    assert allowlist_obsoleta() == ()
