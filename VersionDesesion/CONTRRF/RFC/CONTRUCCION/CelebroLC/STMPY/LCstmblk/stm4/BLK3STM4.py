"""BLK3STM4 - Inventario de archivos fuente y articulo del proyecto LC.

Objetivo del modulo:
  - Recorrer la raiz del proyecto y listar los archivos fuente (.py, .cs,
    .gd y .gdshader) con su lenguaje, tamano y SHA-256.
  - Crear la carpeta de sesion ``EnTreNamientoLC_<uuid>`` en E:/CelebroLC y
    escribir en ella ``ArChivosLC.json`` con el inventario.
  - Verificar el JSON, ejecutar una prueba rapida y registrar un bloque en
    la blockchain con el resumen, ademas de generar el articulo .md.

Clases y funciones especificas:
  - ``EscanerArchivos``: un solo recorrido con ``os.scandir`` que cuenta
    lenguajes, calcula hashes y evita recorrer carpetas excluidas.
  - ``ArticuloArChivosLC``: resumen por directorio y articulo .md.
  - ``ArChivosLC``: fachada con la API publica del inventario
    (``listar_archivos``, ``generar_json``, ``verificar_json``,
    ``prueba_rapida`` y ``registrar_bloque``), mas la clase anidada
    ``EnTreNamientoLC`` para la carpeta de sesion.

El modulo no se importa en ningun otro archivo. Se puede importar sin
ejecutar nada; ``BlockchainSTM`` solo se carga al llamar a
``registrar_bloque``.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, ClassVar, Mapping

__all__ = [
    "ArChivosLC",
    "EscanerArchivos",
    "ArticuloArChivosLC",
    "crear_inventario",
]

STMPY_DIR: Path = Path(__file__).resolve().parent.parent


def _raiz_celebro() -> Path:
    """Devuelve la raiz de CelebroLC (layout E:/CelebroLC o anterior)."""
    actual = Path(__file__).resolve().parent
    for base in (actual, *actual.parents):
        if (base / "STMPY" / "BKLC.py").is_file():
            return base
    return actual.parent.parent if actual.name == "stm4" else actual


class EscanerArchivos:
    """Recorre una raiz y devuelve el inventario de archivos fuente.

    Fusiona en un solo recorrido el listado, el conteo por lenguaje y el
    calculo de SHA-256. No lee archivos de carpetas excluidas.
    """

    EXTENSIONES: ClassVar[dict[str, str]] = {
        ".py": "python",
        ".cs": "csharp",
        ".gd": "gdscript",
        ".gdshader": "gdshader",
    }
    CARPETAS_EXCLUIDAS: ClassVar[frozenset[str]] = frozenset(
        {
            "venv",
            ".venv",
            "__pycache__",
            ".git",
            ".godot",
            "bin",
            "obj",
            "ConsTructorBKPRCN",
            "node_modules",
            "lucIA",
            "python",
            "3.15",
            "site-packages",
            "CopiaDeReferencia",
        }
    )
    TAMANO_BLOQUE: ClassVar[int] = 65536

    def __init__(
        self,
        raiz: str | Path,
        extensiones: Mapping[str, str] | None = None,
        excluidas: frozenset[str] | set[str] | None = None,
        calcular_sha256: bool = True,
    ) -> None:
        self.raiz: Path = Path(raiz).resolve()
        self.extensiones: Mapping[str, str] = (
            self.EXTENSIONES if extensiones is None else extensiones
        )
        self.excluidas: frozenset[str] = (
            self.CARPETAS_EXCLUIDAS
            if excluidas is None
            else frozenset(excluidas)
        )
        self.calcular_sha256: bool = bool(calcular_sha256)

    @staticmethod
    def _sha256(ruta: Path) -> str | None:
        """Devuelve el SHA-256 del archivo o None si no se puede leer."""
        resumen = hashlib.sha256()
        try:
            with ruta.open("rb") as fichero:
                for bloque in iter(
                    lambda: fichero.read(EscanerArchivos.TAMANO_BLOQUE), b""
                ):
                    resumen.update(bloque)
        except OSError:
            return None
        return resumen.hexdigest()

    def listar(self) -> list[dict[str, Any]]:
        """Devuelve el inventario ordenado por ruta relativa."""
        raiz = self.raiz
        extensiones = self.extensiones
        excluidas = self.excluidas
        calcular = self.calcular_sha256
        resultado: list[dict[str, Any]] = []
        pendientes: list[Path] = [raiz]

        while pendientes:
            carpeta = pendientes.pop()
            try:
                with os.scandir(carpeta) as entradas:
                    for entrada in entradas:
                        try:
                            if entrada.is_dir(follow_symlinks=False):
                                if entrada.name not in excluidas:
                                    pendientes.append(Path(entrada.path))
                                continue
                            if not entrada.is_file(follow_symlinks=False):
                                continue
                        except OSError:
                            continue

                        ruta = Path(entrada.path)
                        sufijo = ruta.suffix.lower()
                        if sufijo not in extensiones:
                            continue

                        try:
                            if entrada.is_symlink():
                                ruta.resolve().relative_to(raiz)
                            relativa = ruta.relative_to(raiz)
                            longitud = entrada.stat(follow_symlinks=False).st_size
                        except (ValueError, OSError):
                            continue

                        archivo: dict[str, Any] = {
                            "ruta": relativa.as_posix(),
                            "lenguaje": extensiones[sufijo],
                            "bytes": int(longitud),
                        }
                        if calcular:
                            resumen = self._sha256(ruta)
                            if resumen is None:
                                continue
                            archivo["sha256"] = resumen
                        resultado.append(archivo)
            except OSError:
                continue

        resultado.sort(key=lambda e: e["ruta"])
        return resultado

    def resumen_lenguajes(self, archivos: list[dict[str, Any]]) -> dict[str, int]:
        """Cuenta archivos por lenguaje con las cuatro claves siempre."""
        resumen = {lenguaje: 0 for lenguaje in self.extensiones.values()}
        for archivo in archivos:
            lenguaje = archivo["lenguaje"]
            resumen[lenguaje] = resumen.get(lenguaje, 0) + 1
        for lenguaje in ("python", "csharp", "gdscript", "gdshader"):
            resumen.setdefault(lenguaje, 0)
        return resumen


class ArticuloArChivosLC:
    """Resumen por directorio y articulo .md del inventario."""

    DIRECTORIOS: ClassVar[tuple[str, ...]] = (
        ".dev",
        "STMPY",
        "STMPY/ConstruccionDeVersionLC/RFC/TLLDCD/src",
        "STMPY/RedNeuronal",
        "EnTreNamientoLC_bklc-inventario",
    )
    NOMBRES_CORTOS: ClassVar[dict[str, str]] = {
        ".dev": ".dev",
        "STMPY": "STMPY",
        "STMPY/ConstruccionDeVersionLC/RFC/TLLDCD/src": "TLLDCD/src",
        "STMPY/RedNeuronal": "RedNeuronal",
        "EnTreNamientoLC_bklc-inventario": "EnTreNamientoLC",
    }
    DESCRIPCIONES: ClassVar[dict[str, str]] = {
        ".dev": (
            "Entorno de desarrollo: gestor de rutas, documentacion y "
            "herramientas bajo E:/CelebroLC/.dev."
        ),
        "STMPY": (
            "Nucleo del sistema neuronal. Contiene BKLC.py (blockchain "
            "local, neurona principal, subsistemas), stm1, stm2, stm3 y "
            "las carpetas de trabajo."
        ),
        "STMPY/ConstruccionDeVersionLC/RFC/TLLDCD/src": (
            "Codigo fuente del sistema (STM, visor 3D y subsistemas) dentro "
            "de ConstruccionDeVersionLC/RFC/TLLDCD/src."
        ),
        "STMPY/RedNeuronal": (
            "Red neuronal del sistema (ENRN, RF_EN, RF_SL, RNP, SLRN)."
        ),
        "EnTreNamientoLC_bklc-inventario": (
            "Carpeta de sesion con el inventario de archivos, la cadena y "
            "el articulo generado."
        ),
    }

    def __init__(
        self,
        inventario: Mapping[str, Any],
        resumen_dirs: Mapping[str, Mapping[str, Any]],
        bloque: Any,
        cadena_path: str | Path,
        cadena_valida: bool,
    ) -> None:
        self.inventario: Mapping[str, Any] = inventario
        self.resumen_dirs: Mapping[str, Mapping[str, Any]] = resumen_dirs
        self.bloque: Any = bloque
        self.cadena_path: str | Path = cadena_path
        self.cadena_valida: bool = bool(cadena_valida)

    @classmethod
    def resumen_directorios(
        cls, archivos: list[dict[str, Any]]
    ) -> dict[str, dict[str, Any]]:
        """Cuenta archivos y lenguajes por directorio en un solo recorrido."""
        resumen: dict[str, dict[str, Any]] = {
            directorio: {"total": 0, "lenguajes": {}}
            for directorio in cls.DIRECTORIOS
        }
        for archivo in archivos:
            ruta = archivo["ruta"]
            lenguaje = archivo["lenguaje"]
            for directorio in cls.DIRECTORIOS:
                if ruta.startswith(directorio):
                    info = resumen[directorio]
                    info["total"] += 1
                    lenguajes = info["lenguajes"]
                    lenguajes[lenguaje] = lenguajes.get(lenguaje, 0) + 1
        return resumen

    def lineas(self) -> list[str]:
        """Devuelve las lineas del articulo markdown."""
        inv = self.inventario
        archivos = inv["archivos"]
        resumen_lenguajes = inv["resumen_lenguajes"]
        bloque = self.bloque
        uuid_sesion = inv["uuid"]
        articulo: list[str] = [
            "# ArChivosLC - Inventario y Analisis del Codigo del Proyecto",
            "",
            f"**UUID de sesion:** `{uuid_sesion}`",
            f"**Generado (UTC):** {inv['generado_utc']}",
            f"**Raiz analizada:** `{inv['raiz']}`",
            f"**Total de archivos de codigo:** {len(archivos)}",
            "",
            "## Resumen por lenguaje",
            "",
            "| Lenguaje | Archivos |",
            "|----------|----------|",
        ]
        articulo.extend(
            f"| {lenguaje} | {cantidad} |"
            for lenguaje, cantidad in resumen_lenguajes.items()
        )
        articulo.extend(
            [
                "",
                "## Carpetas excluidas",
                "",
                ", ".join(inv["excluidos_carpetas"]),
                "",
                "## Analisis por directorio",
                "",
            ]
        )
        for directorio in self.DIRECTORIOS:
            info = self.resumen_dirs[directorio]
            articulo.extend(
                [
                    f"### {self.NOMBRES_CORTOS[directorio]}",
                    f"_Ruta: `{directorio}`_",
                    "",
                    self.DESCRIPCIONES.get(directorio, ""),
                    "",
                    f"- Archivos de codigo: {info['total']}",
                ]
            )
            articulo.extend(
                f"  - {lenguaje}: {cantidad}"
                for lenguaje, cantidad in info["lenguajes"].items()
            )
            articulo.append("")
        articulo.extend(
            [
                "## Descripcion del sistema BKLC",
                "",
                "BKLC (Blockchain Local) es el nucleo del sistema. Define:",
                "",
                "- **CadenaBlockchain**: cadena de bloques SHA-256 enlazados por hash, con bloque genesis.",
                "- **BlockchainSTM**: cadena principal que carga los 10 modulos de stm1 (BLK1STM1..BLK10STM1), cada uno con su descripcion, uso y hash propio.",
                "- **NeuronaPrincipal**: neurona artificial con vector de entrada, pesos, entrenamiento 50/50 CPU/GPU, y subsistemas.",
                "- **ArChivosLC**: inventario de archivos de codigo del proyecto (este documento).",
                "- **CicloInforme**: convierte INFO_<uuid>.md en pesos neuronales y genera CICLO_<uuid>.py.",
                "- **LC_constructor**: flujo actual; crea la estructura en ConstruccionDeVersionLC/RFC/TLLDCD (carpetas, archivos de codigo y codigo copiado). El flujo anterior de archivos vacios por lenguaje queda comentado.",
                "- **Documentacion**: genera INFO_<uuid>.md con la definicion del codigo en espanol e ingles.",
                "",
                "## Subsistemas de NeuronaPrincipal",
                "",
                "1. **Neurona principal**: vector, pesos, entrenamiento, salida.",
                "2. **PesosNeuronalesSTMLC**: envio de pesos a la cadena.",
                "3. **CicloInforme**: conversion de .md a pesos y generacion de CICLO_<uuid>.py.",
                "4. **Documentacion**: generacion de INFO_<uuid>.md.",
                "5. **ArChivosLC**: inventario de archivos de codigo (este).",
                "",
                "## Registro en blockchain",
                "",
                f"- Bloque creado: indice {bloque.indice}",
                f"- Hash del bloque: `{bloque.hash}`",
                f"- Hash previo: `{bloque.hash_previo}`",
                f"- Cadena guardada en: `{self.cadena_path}`",
                f"- Validez de la cadena: {self.cadena_valida}",
                "",
                "## Archivos de codigo registrados (muestra)",
                "",
                "Primeros 20 archivos del inventario:",
                "",
            ]
        )
        articulo.extend(
            f"- `{archivo['ruta']}` ({archivo['lenguaje']}, {archivo['bytes']} bytes)"
            for archivo in archivos[:20]
        )
        articulo.extend(["", "---", "", "Fin del articulo / End of article"])
        return articulo

    def texto(self) -> str:
        """Devuelve el articulo completo como texto."""
        return "\n".join(self.lineas())

    def escribir(self, ruta_md: str | Path) -> Path:
        """Escribe el articulo en disco y devuelve la ruta."""
        ruta = Path(ruta_md)
        ruta.write_text(self.texto(), encoding="utf-8")
        return ruta


class ArChivosLC:
    """Subsistema de inventario de archivos fuente de una sesion.

    Crea la carpeta de sesion ``EnTreNamientoLC_<uuid>`` dentro de la raiz
    del proyecto y escribe en ella ``ArChivosLC.json`` con la lista filtrada
    de archivos fuente (.py, .cs, .gd y .gdshader) y sus metadatos.

    Uso::

        from stm4.BLK3STM4 import ArChivosLC

        ruta_json = ArChivosLC.generar_json(raiz, sesion_uuid)
    """

    EXTENSIONES: ClassVar[dict[str, str]] = EscanerArchivos.EXTENSIONES
    CARPETAS_EXCLUIDAS: ClassVar[frozenset[str]] = (
        EscanerArchivos.CARPETAS_EXCLUIDAS
    )
    NOMBRE_JSON: ClassVar[str] = "ArChivosLC.json"
    CARPETAS_EXCLUIDAS_VERIFICACION: ClassVar[frozenset[str]] = frozenset(
        {
            "venv",
            ".venv",
            "__pycache__",
            ".git",
            ".godot",
            "bin",
            "obj",
            "ConsTructorBKPRCN",
            "node_modules",
        }
    )

    class EnTreNamientoLC:
        """Carpeta de sesion ``raiz/EnTreNamientoLC_<uuid>``."""

        __slots__ = ("raiz", "sesion_uuid", "ruta")

        def __init__(self, raiz: str | Path, sesion_uuid: str) -> None:
            self.raiz: Path = Path(raiz).resolve()
            self.sesion_uuid: str = str(sesion_uuid)
            self.ruta: Path = self.raiz / ("EnTreNamientoLC_" + self.sesion_uuid)

        def crear(self) -> Path:
            """Crea la carpeta de sesion y la devuelve."""
            self.ruta.mkdir(parents=True, exist_ok=True)
            return self.ruta

        def resolver(self) -> Path:
            """Devuelve la ruta de la carpeta de sesion."""
            return self.ruta

    # Alias de compatibilidad.
    CarpetaSesion = EnTreNamientoLC

    @classmethod
    def _raiz_proyecto(cls) -> Path:
        """Devuelve la raiz de CelebroLC (E:/CelebroLC o layout anterior)."""
        return _raiz_celebro()

    def __init__(
        self, raiz: str | Path | None = None, sesion_uuid: str | None = None
    ) -> None:
        if raiz is None:
            raiz = type(self)._raiz_proyecto()
        self.raiz: Path = Path(raiz).resolve()
        self.sesion_uuid: str = (
            str(sesion_uuid) if sesion_uuid is not None else str(uuid.uuid4())
        )

    @classmethod
    def _dentro_de_raiz(cls, ruta: str | Path, raiz: str | Path) -> bool:
        """True si la ruta resuelta queda dentro de la raiz."""
        try:
            Path(ruta).resolve().relative_to(Path(raiz).resolve())
            return True
        except (ValueError, OSError):
            return False

    @classmethod
    def listar_archivos(
        cls, raiz: str | Path, calcular_sha256: bool = True
    ) -> list[dict[str, Any]]:
        """Lista los archivos fuente de la raiz con metadatos y SHA-256."""
        return EscanerArchivos(
            raiz,
            cls.EXTENSIONES,
            cls.CARPETAS_EXCLUIDAS,
            calcular_sha256=calcular_sha256,
        ).listar()

    @classmethod
    def generar_json(
        cls,
        raiz: str | Path | None = None,
        sesion_uuid: str | None = None,
        calcular_sha256: bool = True,
        excluidos_carpetas: list[str] | None = None,
    ) -> Path:
        """Escanea la raiz y escribe ``ArChivosLC.json`` en la sesion."""
        if raiz is None:
            raiz = cls._raiz_proyecto()
        raiz_escaneo = Path(raiz).resolve()
        if sesion_uuid is None:
            sesion_uuid = str(uuid.uuid4())
        if excluidos_carpetas is None:
            excluidos_carpetas = sorted(cls.CARPETAS_EXCLUIDAS)

        # La carpeta de sesion se crea siempre en la raiz de CelebroLC.
        carpeta = cls.EnTreNamientoLC(cls._raiz_proyecto(), sesion_uuid)
        carpeta.crear()
        escaner = EscanerArchivos(
            raiz_escaneo,
            cls.EXTENSIONES,
            cls.CARPETAS_EXCLUIDAS,
            calcular_sha256=calcular_sha256,
        )
        archivos = escaner.listar()
        documento = {
            "uuid": str(sesion_uuid),
            "generado_utc": datetime.now(timezone.utc).isoformat(),
            "raiz": raiz_escaneo.name or raiz_escaneo.as_posix(),
            "resumen_lenguajes": escaner.resumen_lenguajes(archivos),
            "excluidos_carpetas": list(excluidos_carpetas),
            "archivos": archivos,
        }
        destino = carpeta.resolver() / cls.NOMBRE_JSON
        destino.write_text(
            json.dumps(documento, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return destino

    def construir(self) -> Path:
        """Genera el JSON de inventario usando la raiz y sesion de la instancia."""
        return type(self).generar_json(self.raiz, self.sesion_uuid)

    @staticmethod
    def verificar_json(
        ruta_json: str | Path,
        carpetas_excluidas: set[str] | frozenset[str] | None = None,
    ) -> bool:
        """Valida la estructura del JSON de inventario."""
        if carpetas_excluidas is None:
            carpetas_excluidas = ArChivosLC.CARPETAS_EXCLUIDAS_VERIFICACION
        ruta = Path(ruta_json)
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        assert "uuid" in datos
        assert "archivos" in datos
        for archivo in datos["archivos"]:
            partes = Path(archivo["ruta"]).parts
            assert not (set(partes) & carpetas_excluidas), archivo["ruta"]
            assert archivo["lenguaje"] in (
                "python",
                "csharp",
                "gdscript",
                "gdshader",
            )
        return True

    @classmethod
    def prueba_rapida(
        cls, raiz: str | Path | None = None, sesion_uuid: str | None = None
    ) -> dict[str, Any]:
        """Crea un inventario de prueba, lo verifica y limpia la prueba."""
        if raiz is None:
            try:
                raiz = Path(tempfile.mkdtemp(prefix="archivos_lc_"))
            except (FileNotFoundError, PermissionError, OSError):
                raiz = (
                    _raiz_celebro()
                    / "tmp"
                    / ("archivos_lc_" + str(uuid.uuid4()))
                )
                raiz.mkdir(parents=True, exist_ok=True)
        else:
            raiz = Path(raiz)
        raiz.mkdir(parents=True, exist_ok=True)
        if sesion_uuid is None:
            sesion_uuid = str(uuid.uuid4())

        (raiz / "ejemplo.py").write_text("print('hola')\n", encoding="utf-8")
        sub = raiz / "sub"
        sub.mkdir(exist_ok=True)
        (sub / "script.cs").write_text("class X {}\n", encoding="utf-8")
        (sub / "juego.gd").write_text("extends Node\n", encoding="utf-8")
        (sub / "shader.gdshader").write_text(
            "shader_type canvas_item;\n", encoding="utf-8"
        )
        excl = raiz / "__pycache__"
        excl.mkdir(exist_ok=True)
        (excl / "basura.py").write_text("x=1\n", encoding="utf-8")

        destino = cls.generar_json(raiz, sesion_uuid)
        cls.verificar_json(destino)
        datos = json.loads(destino.read_text(encoding="utf-8"))
        rutas = [a["ruta"] for a in datos["archivos"]]
        assert "ejemplo.py" in rutas
        assert "sub/script.cs" in rutas
        assert "sub/juego.gd" in rutas
        assert "sub/shader.gdshader" in rutas
        assert not any("__pycache__" in r for r in rutas)

        resultado: dict[str, Any] = {
            "ok": True,
            "json": str(destino),
            "archivos": len(rutas),
        }
        try:
            import shutil

            shutil.rmtree(raiz)
        except OSError:
            pass
        return resultado

    @classmethod
    def registrar_bloque(
        cls, sesion_uuid: str = "bklc-inventario"
    ) -> dict[str, Any]:
        """Crea un bloque en la blockchain y el articulo .md del inventario."""
        raiz_proyecto = cls._raiz_proyecto()
        carpeta_sesion = raiz_proyecto / f"EnTreNamientoLC_{sesion_uuid}"
        carpeta_sesion.mkdir(parents=True, exist_ok=True)
        json_path = carpeta_sesion / cls.NOMBRE_JSON
        if not json_path.exists():
            json_path = cls.generar_json(None, sesion_uuid, calcular_sha256=True)
        inventario: dict[str, Any] = json.loads(
            json_path.read_text(encoding="utf-8")
        )

        resumen_dirs = ArticuloArChivosLC.resumen_directorios(
            inventario["archivos"]
        )

        # Import perezoso: reutiliza BKLC si ya esta cargado (script o import).
        modulo_bklc = sys.modules.get("BKLC") or sys.modules.get("__main__")
        blockchain_cls = getattr(modulo_bklc, "BlockchainSTM", None)
        if blockchain_cls is None:
            if str(STMPY_DIR) not in sys.path:
                sys.path.insert(0, str(STMPY_DIR))
            from BKLC import BlockchainSTM as blockchain_cls

        bc = blockchain_cls()
        cadena_path = carpeta_sesion / "cadena_ArChivosLC.json"
        if cadena_path.exists():
            try:
                bc.cargar(cadena_path)
            except Exception:
                pass

        resumen_lenguajes = inventario["resumen_lenguajes"]
        datos_bloque = {
            "tipo": "ArChivosLC",
            "modulo": "ArChivosLC",
            "descripcion": (
                f"Inventario de {len(inventario['archivos'])} archivos de codigo "
                f"(python {resumen_lenguajes.get('python', 0)}, "
                f"csharp {resumen_lenguajes.get('csharp', 0)}, "
                f"gdscript {resumen_lenguajes.get('gdscript', 0)}, "
                f"gdshader {resumen_lenguajes.get('gdshader', 0)}) "
                f"en {inventario['raiz']}"
            ),
            "uuid_sesion": sesion_uuid,
            "carpeta": str(carpeta_sesion),
            "json": str(json_path),
            "resumen_lenguajes": resumen_lenguajes,
            "total_archivos": len(inventario["archivos"]),
            "directorios": resumen_dirs,
            "generado_utc": inventario["generado_utc"],
            "excluidos_carpetas": inventario["excluidos_carpetas"],
        }
        bloque = bc.cadena.agregar_bloque(datos_bloque)
        bc.guardar(cadena_path)

        md_path = carpeta_sesion / f"ARTICULO_ArChivosLC_{sesion_uuid}.md"
        ArticuloArChivosLC(
            inventario,
            resumen_dirs,
            bloque,
            cadena_path,
            bc.validar(),
        ).escribir(md_path)

        return {
            "bloque": bloque.indice,
            "hash": bloque.hash,
            "cadena": str(cadena_path),
            "articulo": str(md_path),
            "total_archivos": len(inventario["archivos"]),
        }


def crear_inventario(
    raiz: str | Path | None = None,
    sesion_uuid: str | None = None,
    calcular_sha256: bool = True,
) -> dict[str, Any]:
    """Funcion de modulo: crea el inventario y devuelve ruta y resumen.

    Atajo comodo para quien importa el modulo: fusiona ``generar_json`` y la
    lectura del resumen en una sola llamada.
    """
    ruta = ArChivosLC.generar_json(
        raiz, sesion_uuid, calcular_sha256=calcular_sha256
    )
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    return {
        "ruta": str(ruta),
        "uuid": datos["uuid"],
        "total_archivos": len(datos["archivos"]),
        "resumen_lenguajes": datos["resumen_lenguajes"],
    }
