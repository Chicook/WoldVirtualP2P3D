"""Security regression checks for the local OpenCode launcher."""
from __future__ import annotations

import json
from pathlib import Path


SRC_DIR = Path(__file__).resolve().parents[2]
OPENCODE_DIR = SRC_DIR / "STM_HRTS" / "opencode"


def test_start_does_not_execute_an_init_script() -> None:
    package = json.loads((OPENCODE_DIR / "package.json").read_text(encoding="utf-8"))

    assert package.get("scripts", {}).get("start") == "./opencode.bat"
    assert not (OPENCODE_DIR / "init").exists()
