"""BLK5STM4 - Subsistema de pesos neuronales (PSNRLS) autonomo.

Objetivo del modulo:
  - Reunir en ``ConsTructorBKPRCN/PSNRLS`` todos los pesos neuronales del
    sistema: neurona principal, conversor PSNRCV, carpetas ``PSNRL``,
    ``PSNRLS`` y ``.modelos``, ``LCtrabajando``, ``STM_CH``, ``STMIPFS`` y
    ``ctrmd``.
  - Copiar solo los ficheros de pesos, evitar copias repetidas comparando
    tamano y fecha, y reubicar los pesos externos cuando se pide ``mover``.
  - Redirigir en memoria la escritura de pesos de los modulos cargados y
    desviar los snapshots de ``LCtrabajando`` hacia PSNRLS.
  - Mantener un indice y un resumen del contenido de PSNRLS.

Estructura:
  - ``PesosNeuronalesSTMLC``: clase principal con la API publica del
    subsistema (``destino``, ``origenes``, ``es_peso``, ``enviar_archivo``,
    ``enviar_desde_carpetas``, ``redirigir``, ``reubicar``,
    ``enviar_desde_neurona``, ``enviar_desde_conversor``,
    ``enviar_desde_ficha``, ``inventario``, ``enviar_todo`` y ``resumen``).
  - ``PesosNeuronalesSTMLC.Subrutina``: clase anidada de subrutina que
    fusiona el recorrido de origenes, el calculo de etiquetas, el nombre de
    destino y la copia incremental. La usan ``enviar_desde_carpetas``,
    ``reubicar``, ``enviar_archivo`` y ``_redirigir_lctrabajando`` para no
    repetir el mismo trabajo.

El modulo no importa ``BKLC.py`` ni ejecuta acciones al importarse. Se puede
importar sin errores y queda preparado para usarse cuando se decida enlazarlo.
"""
from __future__ import annotations

import json
import os
import re
import shutil as _shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Iterator, Sequence

__all__ = [
    "PesosNeuronalesSTMLC",
    "PesosNeuronalesSTM4",
]

_BASE_DIR: Path = Path(__file__).resolve().parent.parent
STMPY_DIR: Path = _BASE_DIR.parent if _BASE_DIR.name == "LCstmblk" else _BASE_DIR


def _raiz_celebro() -> Path:
    """Devuelve la raiz de CelebroLC (E:/CelebroLC o el layout anterior)."""
    actual = Path(__file__).resolve().parent
    for base in (actual, *actual.parents):
        if (base / "STMPY" / "BKLC.py").is_file():
            return base
    for base in (actual, *actual.parents):
        if (base / "VersionDesesion" / "CONTRRF" / "RFC" / "CONTRUCCION"
                / "CelebroLC").is_dir():
            return (base / "VersionDesesion" / "CONTRRF" / "RFC"
                    / "CONTRUCCION" / "CelebroLC")
    return actual.parent


def _raiz_sistema() -> Path:
    """Devuelve la carpeta del sistema (E:/CelebroLC o CONTRUCCION)."""
    root = _raiz_celebro()
    if (root / "STMPY").is_dir() and (root / ".dev").is_dir():
        return root
    return root.parent


def _tll_src() -> Path:
    """Devuelve la carpeta TLLDCD/src del layout actual."""
    base = _raiz_sistema()
    for candidata in (
        base / "TLLDCD" / "src",
        base / "STMPY" / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD" / "src",
    ):
        if candidata.is_dir():
            return candidata
    return base / "TLLDCD" / "src"


def _sanear_texto(texto: Any) -> str:
    """Convierte un texto en etiqueta valida para un nombre de fichero."""
    return re.sub(r"[^A-Za-z0-9]+", "_", str(texto)).strip("_")[:60] or "origen"


class PesosNeuronalesSTMLC:
    """Subsistema de pesos: reune en PSNRLS todos los pesos del sistema.

    Destino unico: ``CelebroLC/STMPY/ConsTructorBKPRCN/PSNRLS``.

    Conserva la API publica de la clase original de ``BKLC.py`` y concentra
    el recorrido y la copia en la clase anidada ``Subrutina``.
    """

    NOMBRE = "ConsTructorBKPRCN/PSNRLS"
    INDICE = "_indice_pesos_stmlc.json"
    SUFIJOS_PESO = (".npz", ".pkl", ".pt", ".pth")
    CLAVES_JSON = (
        "peso", "psnrl", "neurona", "red_neuronal", "checkpoint", "refuerzo"
    )
    CARPETAS_PESO = ("PSNRL", "PSNRLS", ".modelos")
    MOVER_CARPETAS = ("PSNRL", "PSNRLS", ".modelos", "LCtrabajando")
    EXCLUIR = {
        "python", "3.15", "python-3.14.7", "venv", ".venv", "site-packages",
        "__pycache__", ".git", "node_modules", "lucIA", ".dev",
        "Lib", "Include", "obj", "bin",
    }
    MAX_BYTES = 512 * 1024 * 1024

    # ------------------------------------------------------------ subrutina
    class Subrutina:
        """Subrutina comun de recorrido, etiqueta y copia de pesos.

        Fusiona el barrido de origenes, el calculo de la etiqueta relativa,
        la construccion del nombre de destino y la copia incremental. Evita
        repetir el mismo codigo en las funciones de envio y reubicacion.
        """

        def __init__(
            self,
            base: str | Path,
            destino: str | Path | None = None,
            excluir: Iterable[str] = (),
        ) -> None:
            self.base: Path = Path(base)
            self.destino: Path | None = (
                Path(destino) if destino is not None else None
            )
            self.excluir: frozenset[str] = frozenset(excluir)
            self._vistos: set[Path] = set()

        def etiqueta(self, origen: str | Path) -> str:
            """Devuelve la etiqueta relativa a la base o el nombre de la carpeta."""
            ruta = Path(origen)
            try:
                return str(ruta.resolve().relative_to(self.base.resolve()))
            except (ValueError, OSError):
                return ruta.name

        def archivos(self, origen: str | Path) -> Iterator[Path]:
            """Recorre un origen una sola vez y omite rutas ya vistas."""
            for raiz, dirs, ficheros in os.walk(origen):
                dirs[:] = [d for d in dirs if d not in self.excluir]
                for nombre in sorted(ficheros):
                    fichero = Path(raiz) / nombre
                    try:
                        resuelto = fichero.resolve()
                    except OSError:
                        continue
                    if resuelto in self._vistos:
                        continue
                    self._vistos.add(resuelto)
                    yield fichero

        def recorrer(
            self,
            origenes: Iterable[Path],
            filtro: Callable[[Path], bool] | None = None,
        ) -> Iterator[tuple[Path, str]]:
            """Devuelve (fichero, etiqueta) para todos los origenes indicados."""
            self._vistos = set()
            for origen in origenes:
                etiqueta = self.etiqueta(origen)
                for fichero in self.archivos(origen):
                    if filtro is None or filtro(fichero):
                        yield fichero, etiqueta

        @staticmethod
        def nombre_destino(
            origen: str | Path,
            destino_dir: Path,
            etiqueta: str = "",
        ) -> Path:
            """Construye el nombre de destino en PSNRLS con prefijo de origen."""
            origen = Path(origen)
            if not etiqueta:
                return destino_dir / origen.name
            prefijo = _sanear_texto(etiqueta) + "__"
            return destino_dir / (prefijo + origen.name)

        @staticmethod
        def copiar_si_cambia(origen: Path, destino: Path) -> tuple[str, int]:
            """Copia con copy2 solo si cambia el tamano o la fecha.

            Devuelve ``(estado, bytes)`` con estado ``"igual"`` o ``"copiado"``.
            Deja subir las excepciones OSError para que el llamador decida.
            """
            fuente = origen.stat()
            if destino.is_file():
                actual = destino.stat()
                if (actual.st_size == fuente.st_size
                        and actual.st_mtime_ns == fuente.st_mtime_ns):
                    return "igual", int(fuente.st_size)
            _shutil.copy2(str(origen), str(destino))
            return "copiado", int(fuente.st_size)

    # ------------------------------------------------------------ rutas
    @staticmethod
    def _stmpy() -> Path:
        """Devuelve la carpeta de BKLC.py (CelebroLC/STMPY)."""
        return STMPY_DIR

    @classmethod
    def _construccion(cls) -> Path:
        """Devuelve la carpeta del sistema (E:/CelebroLC o CONTRUCCION)."""
        return _raiz_sistema()

    @classmethod
    def destino(cls) -> Path:
        """Devuelve la carpeta PSNRLS y la crea si no existe."""
        carpeta = cls._stmpy() / "ConsTructorBKPRCN" / "PSNRLS"
        carpeta.mkdir(parents=True, exist_ok=True)
        return carpeta

    @staticmethod
    def _sanear(texto: Any) -> str:
        """Convierte un texto en etiqueta valida para un nombre de fichero."""
        return _sanear_texto(texto)

    @classmethod
    def es_peso(cls, ruta: Any) -> bool:
        """True si `ruta` es un fichero de pesos neuronales."""
        try:
            ruta = Path(ruta)
            if not ruta.is_file() or ruta.name == cls.INDICE:
                return False
            nombre = ruta.name.lower()
            sufijo = ruta.suffix.lower()
            if sufijo in cls.SUFIJOS_PESO:
                return True
            if sufijo == ".json":
                return any(clave in nombre for clave in cls.CLAVES_JSON)
            return False
        except OSError:
            return False

    @classmethod
    def origenes(cls) -> list[Path]:
        """Devuelve las carpetas del sistema donde aparecen pesos."""
        base = cls._construccion()
        destino = cls.destino().resolve()
        encontrados: list[Path] = []
        vistos: set[Path] = set()

        def _anadir(carpeta: Path) -> None:
            try:
                resuelta = Path(carpeta).resolve()
            except OSError:
                return
            if (Path(carpeta).is_dir() and resuelta != destino
                    and resuelta not in vistos
                    and destino not in resuelta.parents):
                vistos.add(resuelta)
                encontrados.append(Path(carpeta))

        for raiz, dirs, _ in os.walk(base):
            dirs[:] = [d for d in dirs if d not in cls.EXCLUIR]
            ruta = Path(raiz)
            try:
                if ruta.resolve() == destino:
                    dirs[:] = []
                    continue
            except OSError:
                continue
            if ruta.name in cls.CARPETAS_PESO:
                _anadir(ruta)
                dirs[:] = []

        tll_src = _tll_src()
        for extra in (
            base / "LCtrabajando",
            base / "TLLDCD" / "src" / "STM_CH",
            base / "TLLDCD" / "src" / "STMIPFS" / "SBSTMPYIPFS",
            base / "TLLDCD" / "src" / "STMIPFS" / ".ipfs" / "datos",
            base / "CelebroLC" / "STMPY" / "ConsTructorBKPRCN" / "ctrmd",
            base / "STMPY" / "ConstruccionDeVersionLC" / "PRY" / "LCtrabajando",
            tll_src / "STM_CH",
            tll_src / "STMIPFS" / "SBSTMPYIPFS",
            tll_src / "STMIPFS" / ".ipfs" / "datos",
            base / "STMPY" / "ConsTructorBKPRCN" / "ctrmd",
        ):
            _anadir(extra)
        return encontrados

    # ------------------------------------------------------------ envio
    @classmethod
    def enviar_archivo(cls, ruta: Any, etiqueta: str = "") -> dict[str, Any]:
        """Copia un fichero de pesos a PSNRLS con prefijo de su origen."""
        origen = Path(ruta)
        try:
            if not cls.es_peso(origen):
                return {
                    "ok": False, "origen": str(origen),
                    "estado": "omitido", "motivo": "no es fichero de pesos",
                }
            destino_dir = cls.destino()
            if origen.resolve().parent == destino_dir.resolve():
                return {
                    "ok": True, "origen": str(origen), "destino": str(origen),
                    "estado": "ya_en_destino", "bytes": origen.stat().st_size,
                }
            datos = origen.stat()
            if datos.st_size > cls.MAX_BYTES:
                return {
                    "ok": False, "origen": str(origen), "estado": "omitido",
                    "motivo": f"demasiado grande ({datos.st_size} bytes)",
                }
            destino = cls.Subrutina.nombre_destino(origen, destino_dir, etiqueta)
            estado, bytes_ = cls.Subrutina.copiar_si_cambia(origen, destino)
            return {
                "ok": True, "origen": str(origen), "destino": str(destino),
                "estado": estado, "bytes": bytes_,
            }
        except Exception as error:
            return {
                "ok": False, "origen": str(origen), "estado": "error",
                "motivo": f"{type(error).__name__}: {error}",
            }

    @classmethod
    def enviar_desde_carpetas(cls) -> dict[str, Any]:
        """Barre los origenes del sistema y copia sus pesos en PSNRLS."""
        base = cls._construccion()
        destino = cls.destino()
        origenes = cls.origenes()
        copiados: list[str] = []
        iguales: list[str] = []
        errores: list[dict[str, Any]] = []
        subrutina = cls.Subrutina(base, destino, cls.EXCLUIR)
        for fichero, etiqueta in subrutina.recorrer(
            origenes, filtro=cls.es_peso
        ):
            res = cls.enviar_archivo(fichero, etiqueta)
            if res.get("ok") and res.get("estado") == "copiado":
                copiados.append(res["destino"])
            elif res.get("ok") and res.get("estado") == "igual":
                iguales.append(res["destino"])
            elif res.get("estado") == "error":
                errores.append(res)
        cls._escribir_indice()
        return {
            "ok": not errores,
            "carpetas": [str(o) for o in origenes],
            "copiados": len(copiados),
            "iguales": len(iguales),
            "errores": errores,
            "total": len(cls.inventario()),
            "destino": str(destino),
        }

    @classmethod
    def redirigir(cls) -> dict[str, Any]:
        """Redirige la escritura de pesos de los modulos cargados a PSNRLS.

        Cambia en memoria las constantes de carpeta de pesos de los modulos
        ya importados (``subsistema_neural.PSNRL_DIR``,
        ``pesos_ipfs.PSNRL``, ``STM_herramientas.rutas.PSNRL_DIR``) para que
        los pesos que generen aparezcan directamente en PSNRLS.
        """
        destino = cls.destino()
        cambios: list[str] = []
        planes = (
            ("subsistema_neural", "PSNRL_DIR"),
            ("pesos_ipfs", "PSNRL"),
            ("rutas", "PSNRL_DIR"),
        )
        for nombre, atributo in planes:
            for clave, modulo in list(sys.modules.items()):
                if modulo is None:
                    continue
                if clave != nombre and not clave.endswith("." + nombre):
                    continue
                if nombre == "rutas" and "STM_herramientas" not in clave:
                    continue
                if not hasattr(modulo, atributo):
                    continue
                try:
                    if Path(getattr(modulo, atributo)).resolve() == destino.resolve():
                        continue
                    setattr(modulo, atributo, destino)
                    cambios.append(f"{clave}.{atributo}")
                except Exception:
                    continue
        try:
            cambios.extend(cls._redirigir_lctrabajando(destino))
        except Exception:
            pass
        return {"ok": True, "destino": str(destino), "redirigidos": cambios}

    @classmethod
    def _redirigir_lctrabajando(cls, destino: Path) -> list[str]:
        """Desvia a PSNRLS los snapshots de pesos que se escriben en LCtrabajando.

        Envuelve ``EntrenadorPesosRuntime.guardar_pesos_runtime`` del modulo
        ``subsistema_neural`` cargado: el snapshot que escribe en LCtrabajando
        se copia a PSNRLS y se borra de LCtrabajando.
        """
        cambios: list[str] = []
        for clave, modulo in list(sys.modules.items()):
            if modulo is None:
                continue
            if (clave != "subsistema_neural"
                    and not clave.endswith(".subsistema_neural")):
                continue
            entrenador = getattr(modulo, "EntrenadorPesosRuntime", None)
            if entrenador is None:
                continue
            original = getattr(entrenador, "guardar_pesos_runtime", None)
            if original is None:
                continue
            if getattr(original, "_destino_psnrls", None) == destino:
                continue

            def _guardar(
                self,
                pesos,
                metadatos,
                _original=original,
                _destino=destino,
            ):
                rutas = dict(_original(self, pesos, metadatos) or {})
                for nombre in ("npz_trabajando", "json_trabajando"):
                    ruta = rutas.get(nombre)
                    if not ruta:
                        continue
                    origen = Path(ruta)
                    copia = _destino / origen.name
                    try:
                        if not origen.is_file():
                            continue
                        cls.Subrutina.copiar_si_cambia(origen, copia)
                        origen.unlink()
                        rutas[nombre] = str(copia)
                    except OSError:
                        continue
                return rutas

            setattr(_guardar, "_destino_psnrls", destino)
            try:
                setattr(entrenador, "guardar_pesos_runtime", _guardar)
                cambios.append(
                    f"{clave}.EntrenadorPesosRuntime.guardar_pesos_runtime"
                )
            except Exception:
                continue
        return cambios

    @classmethod
    def _es_movible(cls, origen: Path) -> bool:
        """True si `origen` esta en una carpeta de pesos fuera de CelebroLC."""
        try:
            resuelto = origen.resolve()
        except OSError:
            return False
        celebro = _raiz_celebro()
        if resuelto == celebro or celebro in resuelto.parents:
            return False
        return any(parte in cls.MOVER_CARPETAS for parte in resuelto.parts)

    @classmethod
    def reubicar(cls, mover: bool = True) -> dict[str, Any]:
        """Cambia la ubicacion de los pesos: de su origen a PSNRLS.

        Barre los origenes. Copia cada peso a PSNRLS si aun no esta y, con
        ``mover=True``, borra el fichero de origen solo si la copia en PSNRLS
        existe y tiene el mismo tamano. Mueve los pesos de ``PSNRL``,
        ``PSNRLS``, ``.modelos`` y ``LCtrabajando`` que esten fuera de
        CelebroLC; los de dentro de CelebroLC solo se copian.
        """
        base = cls._construccion()
        destino = cls.destino()
        movidos: list[dict[str, str]] = []
        copiados = 0
        errores: list[dict[str, Any]] = []
        subrutina = cls.Subrutina(base, destino, cls.EXCLUIR)

        def _filtro(fichero: Path) -> bool:
            return cls.es_peso(fichero) and cls._es_movible(fichero)

        for fichero, etiqueta in subrutina.recorrer(cls.origenes(), _filtro):
            res = cls.enviar_archivo(fichero, etiqueta)
            if not res.get("ok"):
                errores.append(res)
                continue
            copia = Path(res["destino"])
            if copia.resolve().parent != destino.resolve():
                continue
            if res.get("estado") == "copiado":
                copiados += 1
            if not mover:
                continue
            try:
                if copia.stat().st_size != fichero.stat().st_size:
                    continue
                fichero.unlink()
                movidos.append({"origen": str(fichero), "destino": str(copia)})
            except OSError as error:
                errores.append({
                    "ok": False, "origen": str(fichero), "estado": "error",
                    "motivo": f"{type(error).__name__}: {error}",
                })
        cls._escribir_indice()
        return {
            "ok": not errores, "mover": mover, "copiados": copiados,
            "movidos": len(movidos), "detalle": movidos[:50],
            "errores": errores, "destino": str(destino),
            "total": len(cls.inventario()),
        }

    @classmethod
    def enviar_desde_neurona(cls, neurona: Any) -> dict[str, Any]:
        """Guarda en PSNRLS los pesos y las neuronas de `NeuronaPrincipal`."""
        if neurona is None:
            return {"ok": False, "motivo": "neurona no indicada"}
        try:
            ruta_pesos = neurona.guardar_pesos()
            carpeta = neurona.guardar_neuronas()
            fichas_red = 0
            red = getattr(neurona, "red", None)
            if red is not None:
                fichas_red = len(red.guardar(carpeta))
            return {
                "ok": True, "pesos": str(ruta_pesos),
                "carpeta": str(carpeta), "red_neuronal": fichas_red,
            }
        except Exception as error:
            return {"ok": False, "motivo": f"{type(error).__name__}: {error}"}

    @classmethod
    def enviar_desde_conversor(
        cls,
        conversor: Any = None,
        etiqueta: str = "blockchain_ledger",
    ) -> dict[str, Any]:
        """Guarda en PSNRLS los pesos del conversor PSNRCV y su RF_EN/RF_SL."""
        if conversor is None:
            return {"ok": False, "motivo": "conversor no indicado"}
        try:
            resultado = conversor.persistir_pesos_en_psnrl(
                etiqueta=etiqueta, psnrl_dir=cls.destino()
            )
            if isinstance(resultado, (tuple, list)):
                rutas = [str(r) for r in resultado]
            else:
                rutas = [str(resultado)]
            return {"ok": True, "etiqueta": etiqueta, "rutas": rutas}
        except Exception as error:
            return {
                "ok": False, "etiqueta": etiqueta,
                "motivo": f"{type(error).__name__}: {error}",
            }

    @classmethod
    def enviar_desde_ficha(
        cls,
        etiqueta: str,
        datos: dict[str, Any],
    ) -> dict[str, Any]:
        """Escribe en PSNRLS una ficha JSON con pesos o metadatos."""
        try:
            destino = cls.destino() / f"ficha_{cls._sanear(etiqueta)}.json"
            ficha = {
                "origen": "PesosNeuronalesSTMLC",
                "etiqueta": etiqueta,
                "fecha": datetime.now(timezone.utc).isoformat(),
                "datos": datos if isinstance(datos, dict) else {"valor": datos},
            }
            destino.write_text(
                json.dumps(ficha, indent=2, ensure_ascii=False, default=str),
                encoding="utf-8",
            )
            cls._escribir_indice()
            return {"ok": True, "destino": str(destino)}
        except Exception as error:
            return {"ok": False, "motivo": f"{type(error).__name__}: {error}"}

    # ------------------------------------------------------------ inventario
    @classmethod
    def inventario(cls) -> list[dict[str, Any]]:
        """Lista los ficheros de pesos que hay en PSNRLS."""
        carpeta = cls.destino()
        fichas: list[dict[str, Any]] = []
        try:
            hijos = sorted(carpeta.iterdir(), key=lambda p: p.name.lower())
        except OSError:
            return fichas
        for hijo in hijos:
            if not hijo.is_file() or hijo.name == cls.INDICE:
                continue
            try:
                fichas.append({
                    "fichero": hijo.name, "bytes": hijo.stat().st_size
                })
            except OSError:
                continue
        return fichas

    @classmethod
    def _escribir_indice(cls) -> Path:
        """Escribe en PSNRLS el indice con todos los pesos reunidos."""
        carpeta = cls.destino()
        fichas = cls.inventario()
        indice = {
            "origen": "PesosNeuronalesSTMLC",
            "fecha": datetime.now(timezone.utc).isoformat(),
            "destino": str(carpeta),
            "total": len(fichas),
            "bytes": sum(f["bytes"] for f in fichas),
            "ficheros": fichas,
        }
        ruta = carpeta / cls.INDICE
        ruta.write_text(
            json.dumps(indice, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return ruta

    @classmethod
    def enviar_todo(
        cls,
        neurona: Any = None,
        conversor: Any = None,
        etiqueta_conversor: str = "blockchain_ledger",
        fichas: dict[str, Any] | None = None,
        mover: bool = True,
    ) -> dict[str, Any]:
        """Envia a PSNRLS todos los pesos neuronales disponibles del sistema.

        Orden: redirige la escritura de pesos de los modulos cargados,
        guarda neurona principal y su RedNeuronal, conversor PSNRCV y su
        RF_EN/RF_SL, fichas sueltas, barrido de carpetas y, con ``mover=True``,
        reubica los pesos de su origen a PSNRLS.
        """
        resultado: dict[str, Any] = {
            "ok": True, "destino": str(cls.destino())
        }
        try:
            resultado["redireccion"] = cls.redirigir()
        except Exception as error:
            resultado["redireccion"] = {
                "ok": False, "motivo": f"{type(error).__name__}: {error}"
            }
        if neurona is not None:
            resultado["neurona"] = cls.enviar_desde_neurona(neurona)
        if conversor is not None:
            resultado["conversor"] = cls.enviar_desde_conversor(
                conversor, etiqueta_conversor
            )
        if fichas:
            resultado["fichas"] = [
                cls.enviar_desde_ficha(etiqueta, datos)
                for etiqueta, datos in fichas.items()
            ]
        resultado["carpetas"] = cls.enviar_desde_carpetas()
        if mover:
            try:
                resultado["reubicacion"] = cls.reubicar(mover=True)
            except Exception as error:
                resultado["reubicacion"] = {
                    "ok": False, "motivo": f"{type(error).__name__}: {error}"
                }
        resultado["total"] = len(cls.inventario())
        for parte in ("neurona", "conversor", "reubicacion"):
            if (isinstance(resultado.get(parte), dict)
                    and not resultado[parte].get("ok")):
                resultado["ok"] = False
        if isinstance(resultado.get("fichas"), list):
            resultado["ok"] = (
                resultado["ok"]
                and all(f.get("ok") for f in resultado["fichas"])
            )
        return resultado

    @classmethod
    def resumen(cls) -> dict[str, Any]:
        """Devuelve el resumen de los pesos reunidos en PSNRLS."""
        fichas = cls.inventario()
        return {
            "nombre": cls.NOMBRE,
            "destino": str(cls.destino()),
            "total": len(fichas),
            "bytes": sum(f["bytes"] for f in fichas),
            "ficheros": [f["fichero"] for f in fichas],
        }


# Alias corto para autocompletado y uso directo desde stm4.
PesosNeuronalesSTM4 = PesosNeuronalesSTMLC
