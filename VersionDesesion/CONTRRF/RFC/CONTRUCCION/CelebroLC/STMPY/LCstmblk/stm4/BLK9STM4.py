"""BLK9STM4 - Nucleo principal refactorizado con importaciones perezosas y bloque SHA-256.

Objetivo del modulo:
  - Centralizar en la clase principal ``NeuronaPrincipal`` el acceso a los
    subsistemas ``stm1``, ``stm2``, ``stm3`` y ``stm4`` mediante carga perezosa
    (sin ejecutar importaciones pesadas al importar este archivo).
  - Crear y verificar bloques con hash SHA-256 listos para la blockchain local.
  - Mantener el modulo autonomo, eficiente y preparado para importar, sin
    importarlo automaticamente en ningun otro sitio.
"""
from __future__ import annotations

import ast
import atexit
import hashlib
import importlib
import importlib.util
import inspect
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, ClassVar

__all__ = ["NeuronaPrincipal"]

STMPY_DIR: Path = Path(__file__).resolve().parent.parent


class NeuronaPrincipal:
    """Clase principal del modulo BLK9STM4.

    Reune:
      - Gestion eficiente y perezosa de importaciones (con respaldo por ruta y
        cache) delegando en ``stm4.BLK8STM4.RefuerzoImportaciones`` si esta
        disponible.
      - ``BloqueSHA256``: creacion, serializacion y verificacion de bloques
        con hash SHA-256 para la blockchain local.
      - Acceso bajo demanda a los subsistemas ``EntornoVirtual``,
        ``GenerarBloqueLC``, ``ModulosSTM1``, ``ModulosSTM2``, ``NucleoSTM2`` y
        ``ModulosSTM3``.
    """

    NOMBRE: ClassVar[str] = "NeuronaPrincipal"
    CAPA_OCULTA: ClassVar[int] = 4

    _cache_modulos: ClassVar[dict[str, Any]] = {}
    _errores_importacion: ClassVar[dict[str, str]] = {}
    _refuerzo: ClassVar[Any] = None

    # ------------------------------------------------------------ rutas
    @staticmethod
    def raiz_stmpy() -> Path:
        """Devuelve la carpeta raiz de STMPY."""
        return STMPY_DIR

    @classmethod
    def raiz_celebro(cls) -> Path:
        """Devuelve la raiz de CelebroLC."""
        actual = cls.raiz_stmpy()
        for base in (actual, *actual.parents):
            if (base / "STMPY" / "BKLC.py").is_file():
                return base
        return actual.parent

    # ---------------------------------------------------- importaciones
    @classmethod
    def _obtener_refuerzo(cls) -> Any:
        """Carga de forma perezosa ``stm4.BLK8STM4.RefuerzoImportaciones``."""
        if cls._refuerzo is not None:
            return cls._refuerzo
        ruta = cls.raiz_stmpy() / "stm4" / "BLK8STM4.py"
        if not ruta.is_file():
            return None
        try:
            spec = importlib.util.spec_from_file_location("stm4.BLK8STM4", ruta)
            if spec is None or spec.loader is None:
                return None
            modulo = importlib.util.module_from_spec(spec)
            sys.modules["stm4.BLK8STM4"] = modulo
            spec.loader.exec_module(modulo)
            cls._refuerzo = modulo.RefuerzoImportaciones.subrutina(cls.raiz_stmpy())
        except Exception as err:
            cls._errores_importacion["stm4.BLK8STM4"] = f"{type(err).__name__}: {err}"
            return None
        return cls._refuerzo

    @classmethod
    def importar_modulo(
        cls,
        nombre: str,
        ruta: str | Path | None = None,
        recargar: bool = False,
    ) -> Any:
        """Importa un modulo con cache, reintento y respaldo por ruta exacta."""
        if not recargar and nombre in cls._cache_modulos:
            return cls._cache_modulos[nombre]

        raiz = str(cls.raiz_stmpy())
        if raiz not in sys.path:
            sys.path.insert(0, raiz)

        try:
            if recargar and nombre in sys.modules:
                modulo = importlib.reload(sys.modules[nombre])
            else:
                modulo = importlib.import_module(nombre)
        except Exception as err:
            if ruta is not None:
                archivo = Path(ruta)
                if archivo.is_file():
                    spec = importlib.util.spec_from_file_location(nombre, archivo)
                    if spec is not None and spec.loader is not None:
                        modulo = importlib.util.module_from_spec(spec)
                        sys.modules[nombre] = modulo
                        spec.loader.exec_module(modulo)
                        cls._cache_modulos[nombre] = modulo
                        cls._errores_importacion.pop(nombre, None)
                        return modulo
            cls._errores_importacion[nombre] = f"{type(err).__name__}: {err}"
            raise

        cls._cache_modulos[nombre] = modulo
        cls._errores_importacion.pop(nombre, None)
        return modulo

    @classmethod
    def cargar_grupo(cls, grupo: str) -> dict[str, Any]:
        """Carga los modulos de un grupo (stm1, stm2, stm3 o stm4)."""
        refuerzo = cls._obtener_refuerzo()
        if refuerzo is not None:
            return refuerzo.cargar_grupo(grupo)
        carpeta = cls.raiz_stmpy() / grupo
        cargados: dict[str, Any] = {}
        if not carpeta.is_dir():
            return cargados
        for archivo in sorted(carpeta.glob("*.py")):
            if archivo.name.startswith("_"):
                continue
            nombre = f"{grupo}.{archivo.stem}"
            try:
                cargados[nombre] = cls.importar_modulo(nombre, ruta=archivo)
            except Exception as err:
                cls._errores_importacion[nombre] = f"{type(err).__name__}: {err}"
        return cargados

    @classmethod
    def errores_importacion(cls) -> dict[str, str]:
        """Devuelve una copia de los errores de importacion registrados."""
        return dict(cls._errores_importacion)

    # ---------------------------------------------- blockchain SHA-256
    class BloqueSHA256:
        """Crea y verifica bloques con hash SHA-256 para la blockchain local."""

        HASH_GENESIS: ClassVar[str] = "0" * 64

        @staticmethod
        def calcular_hash(
            indice: int,
            timestamp: str,
            datos: Any,
            hash_anterior: str,
        ) -> str:
            """Calcula el hash SHA-256 determinista del contenido del bloque."""
            carga = {
                "indice": indice,
                "timestamp": timestamp,
                "datos": datos,
                "hash_anterior": hash_anterior,
            }
            serializado = json.dumps(
                carga,
                sort_keys=True,
                ensure_ascii=False,
                separators=(",", ":"),
                default=str,
            ).encode("utf-8")
            return hashlib.sha256(serializado).hexdigest()

        @classmethod
        def crear(
            cls,
            datos: Any,
            hash_anterior: str = HASH_GENESIS,
            indice: int = 0,
            timestamp: str | None = None,
        ) -> dict[str, Any]:
            """Genera un bloque listo para la blockchain local."""
            marca_tiempo = timestamp or datetime.now(timezone.utc).isoformat()
            digest = cls.calcular_hash(indice, marca_tiempo, datos, hash_anterior)
            return {
                "indice": indice,
                "timestamp": marca_tiempo,
                "hash_anterior": hash_anterior,
                "datos": datos,
                "hash": digest,
            }

        @classmethod
        def verificar(cls, bloque: dict[str, Any]) -> bool:
            """Verifica que el hash SHA-256 coincida con el contenido del bloque."""
            try:
                esperado = cls.calcular_hash(
                    indice=bloque["indice"],
                    timestamp=bloque["timestamp"],
                    datos=bloque["datos"],
                    hash_anterior=bloque["hash_anterior"],
                )
            except KeyError:
                return False
            return bloque.get("hash") == esperado

        @classmethod
        def guardar(cls, bloque: dict[str, Any], ruta: str | Path) -> Path:
            """Guarda un bloque en disco en formato JSON UTF-8."""
            destino = Path(ruta)
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(
                json.dumps(bloque, indent=2, ensure_ascii=False, default=str),
                encoding="utf-8",
            )
            return destino

    @classmethod
    def crear_bloque(
        cls,
        datos: Any,
        hash_anterior: str = BloqueSHA256.HASH_GENESIS,
        indice: int = 0,
        guardar: bool = False,
        ruta: str | Path | None = None,
    ) -> dict[str, Any]:
        """Atajo para crear (y opcionalmente guardar) un bloque SHA-256."""
        bloque = cls.BloqueSHA256.crear(
            datos=datos,
            hash_anterior=hash_anterior,
            indice=indice,
        )
        if guardar:
            destino = Path(ruta) if ruta is not None else (
                cls.raiz_stmpy() / "ConsTructorBKPRCN" / "ctrmd" / "bloque_blk9stm4.json"
            )
            cls.BloqueSHA256.guardar(bloque, destino)
        return bloque

    # ---------------------------------------- utilidades de descripcion
    @classmethod
    def _describir_archivo_py(
        cls,
        ruta: Path,
        carpeta: str,
        nombre: str,
        modulo: Any | None = None,
    ) -> dict[str, Any]:
        """Analiza un archivo Python por AST y opcionalmente por introspeccion."""
        entrada: dict[str, Any] = {
            "modulo": nombre,
            "archivo": f"{carpeta}/{nombre}.py",
            "ruta": str(ruta),
            "importado": modulo is not None,
            "descripcion": "",
            "funciones": {},
            "clases": {},
        }
        try:
            arbol = ast.parse(ruta.read_text(encoding="utf-8"))
        except (OSError, SyntaxError) as err:
            entrada["error"] = f"{type(err).__name__}: {err}"
            return entrada

        texto_doc = (ast.get_docstring(arbol) or "").strip()
        entrada["descripcion"] = texto_doc.splitlines()[0] if texto_doc else ""
        for nodo in arbol.body:
            if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)) and not nodo.name.startswith("_"):
                argumentos = ", ".join(a.arg for a in nodo.args.args)
                entrada["funciones"][nodo.name] = f"{nodo.name}({argumentos})"
            elif isinstance(nodo, ast.ClassDef):
                entrada["clases"][nodo.name] = {
                    hijo.name: f"{hijo.name}({', '.join(a.arg for a in hijo.args.args)})"
                    for hijo in nodo.body
                    if isinstance(hijo, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and not hijo.name.startswith("_")
                }

        if modulo is not None:
            for atributo in dir(modulo):
                if atributo.startswith("_") or atributo in entrada["funciones"]:
                    continue
                valor = getattr(modulo, atributo)
                if not (inspect.isfunction(valor) or inspect.ismethod(valor)):
                    continue
                try:
                    firma = str(inspect.signature(valor))
                except (TypeError, ValueError):
                    firma = "(...)"
                entrada["funciones"][atributo] = f"{atributo}{firma}"
        return entrada

    # ------------------------------------------ subsistemas bajo demanda
    class EntornoVirtual:
        """Acceso perezoso a ``stm4.BLK1STM4`` para activar el venv del proyecto."""

        @classmethod
        def modulo(cls) -> Any:
            return NeuronaPrincipal.importar_modulo(
                "stm4.BLK1STM4",
                ruta=STMPY_DIR / "stm4" / "BLK1STM4.py",
            )

        @classmethod
        def activar(cls, raiz_proyecto: str | Path | None = None) -> bool:
            return cls.modulo().activar_entorno(raiz_proyecto)

    class GenerarBloqueLC:
        """Acceso perezoso a ``Bloque.GenerarBloqueLC``."""

        @classmethod
        def cargar(cls) -> Any:
            return NeuronaPrincipal.importar_modulo("Bloque.GenerarBloqueLC")

        @classmethod
        def generar(cls, sesion_uuid: str = "bklc-inventario") -> Any:
            return cls.cargar().generar(sesion_uuid)

    class _NucleoSTM:
        """Base reutilizable para los grupos stm1, stm2 y stm3."""

        CARPETA: ClassVar[str] = ""
        NOMBRES: ClassVar[tuple[str, ...]] = ()
        CAPACIDADES: ClassVar[dict[str, tuple[str, str, str]]] = {}

        @classmethod
        def _ruta_grupo(cls) -> Path:
            return STMPY_DIR / cls.CARPETA

        @classmethod
        def _ruta_modulo(cls, nombre: str) -> Path:
            return cls._ruta_grupo() / f"{nombre}.py"

        @classmethod
        def cargar(cls, nombre: str | None = None, recargar: bool = False) -> Any:
            if nombre is None:
                return {n: cls.cargar(n, recargar=recargar) for n in cls.NOMBRES}
            if nombre not in cls.NOMBRES:
                raise KeyError(
                    f"Modulo {cls.CARPETA} desconocido: {nombre}. Usa uno de {cls.NOMBRES}"
                )
            return NeuronaPrincipal.importar_modulo(
                f"{cls.CARPETA}.{nombre}",
                ruta=cls._ruta_modulo(nombre),
                recargar=recargar,
            )

        @classmethod
        def describir(cls) -> dict[str, Any]:
            resultado: dict[str, Any] = {}
            for nombre in cls.NOMBRES:
                try:
                    mod = cls.cargar(nombre)
                except Exception:
                    mod = None
                resultado[nombre] = NeuronaPrincipal._describir_archivo_py(
                    cls._ruta_modulo(nombre),
                    cls.CARPETA,
                    nombre,
                    modulo=mod,
                )
            return resultado

        @classmethod
        def info(cls) -> dict[str, Any]:
            descripcion = cls.describir()
            return {
                "modulo": f"NeuronaPrincipal.{cls.__name__}",
                "ruta": str(cls._ruta_grupo()),
                "total_modulos": len(cls.NOMBRES),
                "total_funciones": sum(len(d["funciones"]) for d in descripcion.values()),
                "total_clases": sum(len(d["clases"]) for d in descripcion.values()),
                "capacidades": len(cls.CAPACIDADES),
                "errores": NeuronaPrincipal.errores_importacion(),
            }

        @classmethod
        def capacidades(cls) -> dict[str, dict[str, str]]:
            return {
                nombre: {"modulo": modulo, "tipo": tipo, "objetivo": objetivo}
                for nombre, (modulo, tipo, objetivo) in cls.CAPACIDADES.items()
            }

        @classmethod
        def ejecutar(cls, capacidad: str, *args: Any, **kwargs: Any) -> Any:
            if capacidad not in cls.CAPACIDADES:
                raise KeyError(
                    f"Capacidad {cls.__name__} desconocida: {capacidad}. "
                    f"Disponibles: {tuple(cls.CAPACIDADES)}"
                )
            nombre, tipo, objetivo = cls.CAPACIDADES[capacidad]
            modulo = cls.cargar(nombre)
            if tipo == "funcion":
                return getattr(modulo, objetivo)(*args, **kwargs)
            partes = objetivo.split(".")
            instancia = getattr(modulo, partes[0])()
            if len(partes) == 1:
                return instancia
            return getattr(instancia, partes[1])(*args, **kwargs)

    class ModulosSTM1(_NucleoSTM):
        """Nucleo stm1: los 10 bloques iniciales del sistema."""

        CARPETA = "stm1"
        NOMBRES = tuple(f"BLK{i}STM1" for i in range(1, 11))
        CAPACIDADES = {
            "cli_defensa": ("BLK1STM1", "clase", "CLI"),
            "cli_escaneo": ("BLK2STM1", "clase", "CLI"),
            "app_defensa": ("BLK3STM1", "clase", "AplicacionCLI"),
            "compatibilidad": ("BLK4STM1", "clase", "TablaCompatibilidad"),
            "subsistemas": ("BLK5STM1", "clase", "GestorSubsistemas"),
            "plataforma": ("BLK6STM1", "clase", "DetectorPlataforma"),
            "marcado": ("BLK7STM1", "clase", "AnalizadorMarcado"),
            "bytecode": ("BLK8STM1", "clase", "MetadatosBytecode"),
            "osx": ("BLK9STM1", "clase", "SoporteOSX"),
            "constructor": ("BLK10STM1", "clase", "ConsTructorBKPRCN"),
        }

    class NucleoSTM2(_NucleoSTM):
        """Nucleo stm2: los 10 modulos auxiliares del sistema."""

        CARPETA = "stm2"
        NOMBRES = tuple(f"BLK{i}STM2" for i in range(1, 11))
        CAPACIDADES = {
            "avisos": ("BLK1STM2", "clase", "GestorAvisos"),
            "filtros": ("BLK2STM2", "clase", "GestorFiltros"),
            "io": ("BLK3STM2", "clase", "GestorIO"),
            "blockchain_estado": ("BLK4STM2", "funcion", "estado_blockchain"),
            "blockchain_proceso": ("BLK5STM2", "clase", "GestorProcesoBlockchain"),
            "requisitos": ("BLK6STM2", "clase", "VerificadorRequisitos"),
            "dependencias": ("BLK7STM2", "clase", "GestorDependenciasDev"),
            "entorno_python": ("BLK8STM2", "clase", "EntornoPythonDev"),
            "config_dev": ("BLK9STM2", "clase", "CentralizadorConfigDev"),
            "vscode": ("BLK10STM2", "clase", "ActualizadorVSCode"),
        }

    class ModulosSTM2(_NucleoSTM):
        """Subsistema stm2 (BLK4STM2..BLK10STM2) con emision de bloque SHA-256."""

        CARPETA = "stm2"
        NOMBRES = tuple(f"BLK{i}STM2" for i in range(4, 11))
        NOMBRE_BLOQUE: ClassVar[str] = "bloque_modulos_stm2.json"

        @classmethod
        def _ruta_ctrmd(cls) -> Path:
            return STMPY_DIR / "ConsTructorBKPRCN" / "ctrmd"

        @classmethod
        def _registrar_cierre(cls) -> None:
            if not getattr(sys, "_modulos_stm2_ctrmd_registrado", False):
                atexit.register(cls.cerrar_ctrmd)
                setattr(sys, "_modulos_stm2_ctrmd_registrado", True)

        @classmethod
        def cerrar_ctrmd(cls) -> None:
            """Borra el JSON temporal creado por esta clase en ctrmd."""
            try:
                (cls._ruta_ctrmd() / cls.NOMBRE_BLOQUE).unlink(missing_ok=True)
            except OSError:
                pass

        @classmethod
        def crear_bloque(
            cls,
            guardar: bool = True,
            hash_anterior: str = "0" * 64,
            indice: int = 0,
        ) -> dict[str, Any]:
            """Crea un bloque SHA-256 con el resumen de BLK4STM2..BLK10STM2."""
            descripcion = cls.describir()
            total_funciones = sum(
                len(info["funciones"]) + sum(len(m) for m in info["clases"].values())
                for info in descripcion.values()
            )
            datos = {
                "tipo": "modulos_stm2",
                "modulo": "NeuronaPrincipal.ModulosSTM2",
                "total_modulos": len(descripcion),
                "total_funciones": total_funciones,
                "modulos": descripcion,
                "errores": NeuronaPrincipal.errores_importacion(),
            }
            bloque = NeuronaPrincipal.crear_bloque(
                datos=datos,
                hash_anterior=hash_anterior,
                indice=indice,
            )
            resultado: dict[str, Any] = {
                "bloque": bloque,
                "valida": NeuronaPrincipal.BloqueSHA256.verificar(bloque),
                "rutas": {},
            }
            if guardar:
                cls._registrar_cierre()
                ruta_bloque = cls._ruta_ctrmd() / cls.NOMBRE_BLOQUE
                NeuronaPrincipal.BloqueSHA256.guardar(resultado, ruta_bloque)
                resultado["rutas"] = {"bloque": str(ruta_bloque)}
            return resultado

    class ModulosSTM3(_NucleoSTM):
        """Subsistema stm3: los 10 modulos de capacidades de LucIA."""

        CARPETA = "stm3"
        NOMBRES = tuple(f"BLK{i}STM3" for i in range(1, 11))
        CAPACIDADES = {
            "empaquetar_runtime": ("BLK1STM3", "clase", "EmpaquetadorRuntimeLucIA.ejecutar"),
            "comparar_renders": ("BLK2STM3", "clase", "GeneradorComparacion.ejecutar"),
            "construir_rig": ("BLK3STM3", "clase", "NeuronaConstruccionRig.ejecutar"),
            "informe_entorno": ("BLK4STM3", "clase", "InformeGeneralEntorno.ejecutar"),
            "revisar_red": ("BLK5STM3", "funcion", "revisar"),
            "sincronizar_red": ("BLK5STM3", "clase", "SincronizadorRedNeuronal.ejecutar"),
            "accesores": ("BLK6STM3", "clase", "AccesoresSBSTM"),
            "autodiagnostico": ("BLK7STM3", "funcion", "ejecutar_diagnostico"),
            "datos_autodiagnostico": ("BLK7STM3", "funcion", "obtener_datos_diagnostico"),
            "comandos_refactor": ("BLK8STM3", "clase", "ComandosRefactorSBSTM"),
            "registrar_comandos": ("BLK8STM3", "funcion", "registrar_comandos_subsistema_neural"),
            "despachar_comando": ("BLK9STM3", "funcion", "despachar"),
            "ayuda_comandos": ("BLK9STM3", "funcion", "ayuda_texto"),
            "analizar_emocion": ("BLK10STM3", "funcion", "analizar_emocion"),
            "prosodia": ("BLK10STM3", "funcion", "modular_prosodia"),
        }
