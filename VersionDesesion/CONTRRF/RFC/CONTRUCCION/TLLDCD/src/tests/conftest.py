"""Configuracion comun de la suite de pruebas.

Registra los marcadores propios para que pytest no los trate como errores de
configuracion (por ejemplo ``godot`` en la puerta headless del mundo).
"""
from __future__ import annotations


def pytest_configure(config) -> None:
    config.addinivalue_line(
        "markers",
        "godot: pruebas que requieren un motor Godot headless y un PCK exportado",
    )
