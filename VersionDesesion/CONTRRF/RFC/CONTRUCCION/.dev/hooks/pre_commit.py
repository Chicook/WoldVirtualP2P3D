#!/usr/bin/env python3
"""Guard de pre-commit de WoldVirtualP2P3D.

Comprueba solo lo que se va a commitear:
  - `STM_DEF/utils/session.py` no puede volver (cargador remoto retirado).
  - `opencode/init` solo se acepta con el hash revisado.
  - Nada de binarios de más de 5 MB.
  - Un fichero nuevo no puede colisionar por mayúsculas con otro ya versionado.

Uso:
    python .dev/hooks/pre_commit.py        # desde cualquier ruta del repo
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

MAX_BYTES = 5 * 1024 * 1024
SESSION_REL = "STM_HRTS/STM_DEF/utils/session.py"
INIT_REL = "VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/opencode/init"
HASHES_INIT_PERMITIDOS = {
    "c4bb2c5b493ab8f46bdeff62d5d11ace0cadb6a18a9a97f1f36fa737f2ba0528",
}


def _git(*args: str) -> bytes:
    return subprocess.run(
        ["git", *args], capture_output=True, check=False
    ).stdout


def _raiz() -> Path:
    salida = _git("rev-parse", "--show-toplevel").decode(errors="replace").strip()
    return Path(salida or ".").resolve()


def _staged(raiz: Path) -> list[str]:
    crudo = _git("diff", "--cached", "--name-only", "--diff-filter=ACM")
    return [linea for linea in crudo.decode(errors="replace").splitlines() if linea.strip()]


def _versionados(raiz: Path) -> set[str]:
    crudo = _git("ls-files")
    return {linea for linea in crudo.decode(errors="replace").splitlines() if linea}


def revisar(raiz: Path | None = None) -> list[str]:
    raiz = raiz or _raiz()
    errores: list[str] = []
    staged = _staged(raiz)
    versionados = _versionados(raiz)
    por_minusculas: dict[str, set[str]] = {}
    for ruta in versionados:
        por_minusculas.setdefault(ruta.lower(), set()).add(ruta)

    for ruta in staged:
        normal = ruta.replace("\\", "/")
        if normal.endswith(SESSION_REL):
            errores.append(f"{normal}: cargador remoto retirado; no puede volver al árbol")
            continue

        if normal == INIT_REL:
            contenido = _git("show", f":{normal}")
            digest = hashlib.sha256(contenido).hexdigest()
            if digest not in HASHES_INIT_PERMITIDOS:
                errores.append(
                    f"{normal}: hash {digest} no está en la allowlist; "
                    "reconstruye el bundle desde su fuente y revisa el diff"
                )

        tamano = len(_git("show", f":{normal}"))
        if tamano > MAX_BYTES:
            errores.append(f"{normal}: {tamano} B supera el límite de 5 MB")

        gemelos = por_minusculas.get(normal.lower(), set()) - {normal}
        if gemelos:
            errores.append(
                f"{normal}: colisión de mayúsculas con {', '.join(sorted(gemelos))}"
            )

    return errores


def main() -> int:
    errores = revisar()
    if not errores:
        print("[pre-commit] OK: sin session.py, init revisado, tamaños y mayúsculas correctos.")
        return 0

    print("[pre-commit] BLOQUEADO:", file=sys.stderr)
    for error in errores:
        print(f"  - {error}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
