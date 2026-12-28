"""Pruebas del puente conversacional LucIA <-> RFPRMN (F6-02).

El puente real importa un agente con dependencias pesadas (Ollama, RFPRMN).
Aquí se inyecta un agente falso para fijar el contrato:

- ``detectar`` reconoce la acción y la ruta sin ejecutar nada.
- ``atender`` solo ejecuta si el agente acepta, y devuelve un resumen serializable.
- ``refactoriza`` sin ruta se resuelve con autoanálisis, no con un error.
- Un fallo del agente no tumba el chat: se devuelve ``ok: False`` con motivo.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

SRC_DIR = Path(__file__).resolve().parents[2]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from STMGNRL.SistemaGeneral.STMMDL import MDstm4  # noqa: E402


class AgenteFalso:
    """Doble del agente RFPRMN: registra llamadas y permite forzar cada salida."""

    def __init__(
        self,
        aplicado: bool = True,
        utilidad: float = 0.9,
        motivo: str = "aplicado",
        error: str = "",
    ) -> None:
        self.aplicado = aplicado
        self.utilidad = utilidad
        self.motivo = motivo
        self.error = error
        self.llamadas: list[tuple[str, str, object]] = []

    def decidir(self, accion: str, ruta: object) -> tuple[bool, float, str]:
        self.llamadas.append(("decidir", accion, ruta))
        if self.error:
            raise RuntimeError(self.error)
        return self.aplicado, self.utilidad, self.motivo

    def ejecutar(self, accion: str, ruta: object) -> bool:
        self.llamadas.append(("ejecutar", accion, ruta))
        return self.aplicado

    def autoanalisis(self) -> dict:
        self.llamadas.append(("autoanalisis", "", None))
        return {"deuda": 0, "archivos": 0}


def _puente(agente: object | None = None) -> MDstm4.LucIAPuenteComandos:
    """Construye el puente sin ejecutar el import real del agente."""
    puente = object.__new__(MDstm4.LucIAPuenteComandos)
    puente._agente = agente  # type: ignore[attr-defined]
    puente._error = ""  # type: ignore[attr-defined]
    puente._constructor = None  # type: ignore[attr-defined]
    return puente


@pytest.fixture
def archivo(tmp_path, monkeypatch):
    """Un archivo .py dentro de las bases que consulta ``_ruta_en``."""
    monkeypatch.setattr(MDstm4, "CONTRRF_DIR", tmp_path)
    monkeypatch.setattr(MDstm4, "SRC_DIR", tmp_path)
    ruta = tmp_path / "demo.py"
    ruta.write_text("x = 1\n", encoding="utf-8")
    return ruta


def test_sin_peticion_devuelve_none() -> None:
    assert _puente(AgenteFalso()).detectar("hola, ¿cómo estás?") is None


def test_detecta_accion_y_ruta(archivo: Path) -> None:
    deteccion = _puente(AgenteFalso()).detectar("refactoriza demo.py")

    assert deteccion is not None
    assert deteccion["accion"] == "refactorizar"
    assert Path(deteccion["ruta"]) == archivo


def test_atender_ejecuta_si_el_agente_acepta(archivo: Path) -> None:
    agente = AgenteFalso(aplicado=True, utilidad=0.91, motivo="mejora medida")
    resultado = _puente(agente).atender("refactoriza demo.py")

    assert resultado is not None
    assert resultado["ok"] is True
    assert resultado["accion"] == "refactorizar"
    assert resultado["utilidad"] == 0.91
    assert resultado["motivo"] == "mejora medida"
    assert [llamada[0] for llamada in agente.llamadas] == ["decidir", "ejecutar"]


def test_atender_no_ejecuta_si_el_agente_rechaza(archivo: Path) -> None:
    agente = AgenteFalso(aplicado=False, utilidad=0.2, motivo="riesgo alto")
    resultado = _puente(agente).atender("refactoriza demo.py")

    assert resultado is not None
    assert resultado["ok"] is False
    assert resultado["utilidad"] == 0.2
    assert [llamada[0] for llamada in agente.llamadas] == ["decidir"]


def test_atender_contiene_el_error_del_agente(archivo: Path) -> None:
    agente = AgenteFalso(error="fallo simulado")
    resultado = _puente(agente).atender("refactoriza demo.py")

    assert resultado is not None
    assert resultado["ok"] is False
    assert "fallo simulado" in resultado["motivo"]


def test_refactorizate_sin_ruta_usa_autoanalisis() -> None:
    agente = AgenteFalso()
    resultado = _puente(agente).atender("refactorízate")

    assert resultado is not None
    assert resultado["ok"] is True
    assert resultado["accion"] == "autoanalisis"
    assert resultado["datos"]["deuda"] == 0
    assert agente.llamadas[0][0] == "autoanalisis"


def test_capacidades_sin_agente_no_promete_ejecutar() -> None:
    texto = _puente(None).capacidades()

    assert "No tienes la máquina" in texto
    assert "RFPRMN" not in texto


def test_capacidades_con_agente_declara_rfprmn() -> None:
    texto = _puente(AgenteFalso()).capacidades()

    assert "RFPRMN" in texto
    assert "refactorizar" in texto
