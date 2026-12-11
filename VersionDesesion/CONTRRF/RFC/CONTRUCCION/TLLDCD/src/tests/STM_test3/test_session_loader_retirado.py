"""H1 (P0-3): el cargador remoto de STM_DEF sigue retirado.

`STM_HRTS/STM_DEF/utils/session.py` descargaba el `input` de una transaccion de
Ethereum y lo ejecutaba con `node` al importar el paquete (EtherHiding: codigo
remoto en la cadena). Se elimino en `d32217f2`; esta prueba impide que vuelva
por copia, import relativo o re-export, y deja la auditoria pedida en la review
del PR #174 como comprobacion automatica en cada ejecucion de la suite.

Las apariciones de `ethplorer` en `STM_DEF` son indicadores de compromiso del
propio subsistema defensivo, no cargadores: esta prueba solo mira `session`.
"""
from __future__ import annotations

import ast
import hashlib
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[2]
STM_DEF_DIR = SRC_DIR / "STM_HRTS" / "STM_DEF"
SESSION_PY = STM_DEF_DIR / "utils" / "session.py"
INIT_OPENCODE = SRC_DIR / "STM_HRTS" / "opencode" / "init"

# Solo el bundle revisado. Si cambia, se reconstruye desde su fuente y se
# actualiza este hash tras revisar el diff; nunca se acepta a ciegas.
HASHES_INIT_PERMITIDOS = {
    "c4bb2c5b493ab8f46bdeff62d5d11ace0cadb6a18a9a97f1f36fa737f2ba0528",
}

TEXTOS_PROHIBIDOS = (
    "STM_DEF.utils.session",
    "STM_DEF.utils import session",
    "from .session import",
    "from .utils import session",
)


def _modulos_importados(archivo: Path) -> list[str]:
    try:
        arbol = ast.parse(archivo.read_text(encoding="utf-8-sig", errors="replace"))
    except SyntaxError:
        return []
    nombres: list[str] = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            nombres.extend(alias.name for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom):
            base = nodo.module or ""
            nombres.extend(f"{base}.{alias.name}" if base else alias.name
                           for alias in nodo.names)
    return nombres


def test_session_py_no_existe():
    assert not SESSION_PY.exists(), (
        "STM_DEF/utils/session.py ha reaparecido: es el cargador remoto retirado en d32217f2"
    )


def test_opencode_init_es_el_artefacto_revisado():
    assert INIT_OPENCODE.is_file(), "falta STM_HRTS/opencode/init"
    digest = hashlib.sha256(INIT_OPENCODE.read_bytes()).hexdigest()
    assert digest in HASHES_INIT_PERMITIDOS, (
        "opencode/init cambió y no es el artefacto revisado; "
        f"hash actual {digest}. Reconstruye el bundle desde su fuente antes de "
        "actualizar la allowlist."
    )


def test_ningun_modulo_importa_session():
    infractores: list[str] = []
    for archivo in SRC_DIR.rglob("*.py"):
        for modulo in _modulos_importados(archivo):
            if modulo == "session" or modulo.endswith(".session"):
                infractores.append(f"{archivo.relative_to(SRC_DIR).as_posix()}: {modulo}")
    assert not infractores, "imports al cargador retirado:\n" + "\n".join(infractores)


def test_sin_referencias_textuales_al_cargador():
    infractores: list[str] = []
    for archivo in SRC_DIR.rglob("*.py"):
        if archivo == Path(__file__).resolve():
            continue  # sus propios literales describen los patrones prohibidos
        texto = archivo.read_text(encoding="utf-8-sig", errors="replace")
        for patron in TEXTOS_PROHIBIDOS:
            if patron in texto:
                infractores.append(f"{archivo.relative_to(SRC_DIR).as_posix()}: {patron}")
    assert not infractores, "referencias al cargador retirado:\n" + "\n".join(infractores)
