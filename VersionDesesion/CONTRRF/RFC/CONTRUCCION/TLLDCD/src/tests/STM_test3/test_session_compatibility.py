"""Regressions for the inert legacy session compatibility module."""
from __future__ import annotations

import ast
from pathlib import Path


SRC_DIR = Path(__file__).resolve().parents[2]
SESSION_MODULE = SRC_DIR / "STM_HRTS" / "STM_DEF" / "utils" / "session.py"


def test_legacy_session_module_stays_inert_and_minimal() -> None:
    tree = ast.parse(SESSION_MODULE.read_text(encoding="utf-8"))

    # Permit only documentation, the future-annotations directive, and the
    # compatibility timeout constant. This prevents executable loaders or IO
    # from returning through the legacy import path.
    for node in tree.body:
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            continue  # module docstring
        if isinstance(node, ast.ImportFrom) and node.module == "__future__":
            assert [alias.name for alias in node.names] == ["annotations"]
            continue
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "__all__"
            for target in node.targets
        ):
            assert isinstance(node.value, ast.List)
            assert [item.value for item in node.value.elts] == ["DEFAULT_TIMEOUT"]
            continue
        if isinstance(node, ast.Assign):
            assert len(node.targets) == 1
            assert isinstance(node.targets[0], ast.Name)
            assert node.targets[0].id == "DEFAULT_TIMEOUT"
            assert isinstance(node.value, ast.Constant) and node.value.value == 20
            continue
        raise AssertionError(f"Unexpected executable statement: {type(node).__name__}")


def test_legacy_session_exports_only_the_timeout_constant() -> None:
    source = SESSION_MODULE.read_text(encoding="utf-8")
    assert 'DEFAULT_TIMEOUT = 20' in source
    assert '__all__ = ["DEFAULT_TIMEOUT"]' in source
