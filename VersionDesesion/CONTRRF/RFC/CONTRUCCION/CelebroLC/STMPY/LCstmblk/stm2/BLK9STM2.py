"""
BLK9STM2 - Centralizacion de configuracion (.github y .trae) en .dev.

Que hace:
  - Trae la carpeta .github (workflows) de la raiz del repositorio a .dev/.github.
  - Trae la carpeta .trae (reglas del asistente) de la raiz a .dev/.trae.
  - Si la carpeta canónica de .dev ya existe, fusiona la copia de la raiz sobre
    ella y elimina la copia suelta de la raiz.
  - Aplica salvaguardas Zero-Trust: valida que origen y destino queden dentro
    del repositorio y rechaza enlaces simbolicos.

Estructura:
  - `CentralizadorConfigDev`: clase principal. Usa una sola funcion interna
    `_traer_carpeta()` para .github y .trae, sin duplicar codigo.
  - `CentralizadorConfigDev.RegistroCtrmd`: clase anidada que escribe el
    registro de la operacion en ctrmd solo en tiempo de ejecucion y lo borra
    al cerrar el proceso.

Se puede importar sin ejecutar nada: solo define clases y funciones.
No se importa en ningun otro archivo del proyecto.
"""

from __future__ import annotations

# ------------------------------------------------------------------ imports
import atexit  # borrado del registro al cerrar el proceso
import shutil  # copiar, mover y borrar carpetas
import sys  # registro de modulos
from datetime import datetime  # marca de tiempo del registro
from pathlib import Path  # rutas de modulos y ficheros
from typing import Any  # tipos genericos

# ------------------------------------------------------------------ rutas
_BASE = Path(__file__).resolve().parent
_STMPY_DIR = _BASE.parent
def _layout() -> tuple[Path, Path]:
    """Devuelve (raiz, sistema) segun la ubicacion real del proyecto."""
    padre = _STMPY_DIR.parent
    if (padre / ".dev").is_dir() or (padre / "python").is_dir():
        return padre, padre
    sistema = padre.parent
    return sistema.parents[3], sistema


REPO_ROOT, _CONTRUCCION = _layout()

DEV_DIR: Path = _CONTRUCCION / ".dev"
GITHUB_RAIZ: Path = REPO_ROOT / ".github"
GITHUB_DIR: Path = DEV_DIR / ".github"
TRAE_RAIZ: Path = REPO_ROOT / ".trae"
TRAE_DIR: Path = DEV_DIR / ".trae"

# Carpeta de artefactos de runtime del STM.
CTRMD_DIR: Path = _STMPY_DIR / "ConsTructorBKPRCN" / "ctrmd"
NOMBRE_REGISTRO: str = "centralizacion_config.txt"

__all__ = [
    "DEV_DIR",
    "GITHUB_DIR",
    "TRAE_DIR",
    "CentralizadorConfigDev",
    "traer_github_config",
    "traer_trae_config",
]


# ================================================================== clase principal
class CentralizadorConfigDev:
    """Centraliza .github y .trae de la raiz del repo dentro de .dev.

    Funciones especificas:
      - `traer_github_config()`: trae .github a .dev/.github.
      - `traer_trae_config()`: trae .trae a .dev/.trae.
      - `asegurar_ruta_en_repositorio(ruta)`: valida que la ruta no salga
        de la raiz del repositorio.
      - `_traer_carpeta(nombre, origen, destino)`: logica comun, sin
        duplicar codigo, para las dos carpetas.

    Clase anidada:
      - `RegistroCtrmd`: guarda el registro en ctrmd durante la ejecucion
        y lo borra al cerrar el proceso.
    """

    class RegistroCtrmd:
        """Escribe un registro en ctrmd y lo borra al cerrar la sesion."""

        def __init__(self, carpeta: Path = CTRMD_DIR, nombre: str = NOMBRE_REGISTRO) -> None:
            self.carpeta = Path(carpeta)
            self.ruta = self.carpeta / nombre
            self.activo = False

        def _asegurar(self) -> None:
            if not self.activo:
                self.carpeta.mkdir(parents=True, exist_ok=True)
                atexit.register(self.cerrar)
                self.activo = True

        def escribir(self, lineas: list[str]) -> None:
            """Abre el registro si hace falta y anade las lineas con hora."""
            self._asegurar()
            hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with self.ruta.open("a", encoding="utf-8") as archivo:
                for linea in lineas:
                    archivo.write(f"[{hora}] {linea}\n")

        def cerrar(self) -> None:
            """Borra el registro creado por este modulo."""
            if self.activo:
                try:
                    self.ruta.unlink(missing_ok=True)
                except OSError:
                    pass
                self.activo = False

    def __init__(
        self,
        dev_dir: Path | str | None = None,
        repo_root: Path | str | None = None,
        carpeta_registro: Path | str | None = None,
    ) -> None:
        self.DEV_DIR = Path(dev_dir).resolve() if dev_dir is not None else DEV_DIR
        self.REPO_ROOT = Path(repo_root).resolve() if repo_root is not None else REPO_ROOT
        carpeta = Path(carpeta_registro) if carpeta_registro is not None else CTRMD_DIR
        self.registro = self.RegistroCtrmd(carpeta=carpeta)

    # -------------------------------------------------------------- utilidades
    def asegurar_ruta_en_repositorio(self, ruta: Path | str) -> bool:
        """Comprueba que una ruta resuelta quede dentro de la raiz del repo."""
        try:
            candidata = Path(ruta).resolve()
            return candidata == self.REPO_ROOT or self.REPO_ROOT in candidata.parents
        except (OSError, RuntimeError, ValueError):
            return False

    def _traer_carpeta(self, nombre: str, origen: Path, destino: Path) -> bool:
        """Trae o fusiona una carpeta de configuracion con salvaguardas."""
        origen = origen.resolve()
        destino = destino.resolve()

        # Validar que ambas rutas pertenezcan de forma estricta a REPO_ROOT.
        if not (
            self.asegurar_ruta_en_repositorio(origen)
            and self.asegurar_ruta_en_repositorio(destino)
        ):
            raise PermissionError(
                f"[VIOLACIÓN DE FRONTERA] Ruta de {nombre} inválida o fuera del repositorio."
            )

        movido = False
        mensajes: list[str] = []

        if origen.is_symlink():
            # Salvaguarda: un enlace simbolico podria apuntar fuera del repositorio.
            try:
                origen.unlink()
                movido = True
                mensajes.append(f"[OK] Enlace simbólico {nombre} eliminado de la raíz: {origen}")
            except OSError as err:
                mensajes.append(f"[AVISO] Error al eliminar symlink {nombre}: {err}")
        elif origen.is_dir():
            try:
                if destino.exists():
                    # Fusionar la copia suelta de la raiz sobre la canonica de .dev.
                    shutil.copytree(origen, destino, dirs_exist_ok=True)
                    shutil.rmtree(origen)
                else:
                    destino.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(origen), str(destino))
                movido = True
                mensajes.append(f"[OK] {nombre} traído a: {destino}")
                mensajes.append(f"[OK] Copia suelta eliminada de la raíz: {origen}")
            except OSError as err:
                mensajes.append(f"[AVISO] Error al mover {nombre} de raíz a .dev: {err}")
        elif not destino.is_dir():
            destino.mkdir(parents=True, exist_ok=True)
            movido = True
            mensajes.append(f"[OK] {nombre} inicializado en: {destino}")

        for mensaje in mensajes:
            print(mensaje)
        if mensajes:
            self.registro.escribir(mensajes)
        return movido

    # -------------------------------------------------------------- funciones publicas
    def traer_github_config(self) -> bool:
        """Trae .github (workflows) desde la raiz del repositorio hacia .dev/.github."""
        return self._traer_carpeta(
            ".github",
            self.REPO_ROOT / ".github",
            self.DEV_DIR / ".github",
        )

    def traer_trae_config(self) -> bool:
        """Trae .trae (reglas del asistente) desde la raiz hacia .dev/.trae."""
        return self._traer_carpeta(
            ".trae",
            self.REPO_ROOT / ".trae",
            self.DEV_DIR / ".trae",
        )


# ================================================================== funciones de modulo
def traer_github_config() -> bool:
    """Trae .github (workflows) desde la raiz del repositorio hacia .dev/.github."""
    return CentralizadorConfigDev().traer_github_config()


def traer_trae_config() -> bool:
    """Trae .trae (reglas del asistente) desde la raiz hacia .dev/.trae."""
    return CentralizadorConfigDev().traer_trae_config()


# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.
if __name__ == "__main__":
    gestor = CentralizadorConfigDev()
    print("github:", gestor.traer_github_config())
    print("trae:", gestor.traer_trae_config())
    print("registro:", gestor.registro.ruta)
