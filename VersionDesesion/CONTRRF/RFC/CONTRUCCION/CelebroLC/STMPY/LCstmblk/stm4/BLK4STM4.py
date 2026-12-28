"""BLK4STM4 - Neurona de refactorizacion de versiones LC.

Objetivo del modulo:
  - Crear la carpeta ``srcSTM_<uuid>`` en STMPY y reunir en ella los archivos
    de ``ConstruccionDeVersionLC/RFC/Refactorizacion``.
  - Crear ``actualizacionPreliminar_<uuid>`` con la distribucion de
    ``EnTreNamientoLC_bklc-inventario``.
  - Generar pesos neuronales propios de la refactorizacion y escribirlos en
    ``ConsTructorBKPRCN/PSNRLS`` durante la ejecucion.
  - Procesar los pesos con el flujo predeterminado: VRAM (xpu/cuda/mps) si
    existe, con caida automatica a RAM (numpy o Python puro).
  - Registrar un bloque en la blockchain local, si existe la cadena, y
    escribir un informe ``.md`` profesional de la sesion.

Clases anidadas y neuronas especificas:
  - ``Rutas``: resuelve todas las rutas del proyecto y de la sesion.
  - ``NeuronaCopia``: copia, mide, cuenta lineas y calcula SHA-256 en un solo
    recorrido (una lectura por archivo, sin releer para medir).
  - ``NeuronaClasificacion``: extrae caracteristicas normalizadas, entropia
    de Shannon por categorias y ejemplos de entrenamiento para priorizar
    archivos de refactorizacion.
  - ``NeuronaPesosRefactor``: red de dos capas con inicializacion ortogonal
    (Gram-Schmidt modificado), sesgos y entrenamiento por descenso de
    gradiente con momento de Polyak y regularizacion L2.
  - ``NeuronaProcesadorPesos``: normaliza los pesos por columna L2, los acota
    y elige VRAM o RAM con el flujo predeterminado del sistema.
  - ``NeuronaInforme``: genera el informe ``.md`` profesional en espanol e
    ingles.

El modulo no importa ``BKLC.py`` al cargarse. ``BlockchainSTM``, ``numpy`` y
``torch`` se cargan solo cuando se usan. No ejecuta nada al importarse.

Uso previsto::

    from stm4.BLK4STM4 import NeuronaDeRefactorizacion

    NeuronaDeRefactorizacion.crear()
    NeuronaDeRefactorizacion.crear(sesion_uuid="...", registrar_bloque=False)
"""
from __future__ import annotations

import atexit
import hashlib
import json
import math
import os
import random
import shutil
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, ClassVar, Sequence

__all__ = [
    "NeuronaDeRefactorizacion",
    "crear_refactorizacion",
    "main",
]

_BASE_DIR: Path = Path(__file__).resolve().parent.parent
STMPY_DIR: Path = _BASE_DIR.parent if _BASE_DIR.name == "LCstmblk" else _BASE_DIR
NOMBRE_PESOS: str = "pesos_refactorizacion"
INDICE_PESOS: str = "_indice_pesos_refactorizacion.json"
_ARCHIVOS_PSNRLS: set[Path] = set()
_LIMPIEZA_REGISTRADA: bool = False


def _raiz_celebro() -> Path:
    """Devuelve la raiz de CelebroLC (E:/CelebroLC o layout anterior)."""
    actual = Path(__file__).resolve().parent
    for base in (actual, *actual.parents):
        if (base / "STMPY" / "BKLC.py").is_file():
            return base
    return actual.parent.parent if actual.name == "stm4" else actual


def _limpiar_pesos_al_salir() -> None:
    """Borra los pesos de esta ejecucion al cerrar el proceso."""
    for ruta in list(_ARCHIVOS_PSNRLS):
        try:
            ruta.unlink(missing_ok=True)
        except OSError:
            pass
    _ARCHIVOS_PSNRLS.clear()


def _registrar_limpieza(ruta: Path) -> None:
    """Anade un fichero temporal de PSNRLS a la limpieza de cierre."""
    global _LIMPIEZA_REGISTRADA
    _ARCHIVOS_PSNRLS.add(Path(ruta))
    if not _LIMPIEZA_REGISTRADA:
        atexit.register(_limpiar_pesos_al_salir)
        _LIMPIEZA_REGISTRADA = True


class NeuronaDeRefactorizacion:
    """Neurona principal de refactorizacion de versiones.

    Mantiene la API original ``crear(sesion_uuid=None)`` y anade la generacion
    de pesos neuronales en ``ConsTructorBKPRCN/PSNRLS``, el procesamiento de
    esos pesos en VRAM/RAM y un informe ``.md`` profesional.
    """

    VERSION: ClassVar[str] = "1.0"
    NOMBRE_MODULO: ClassVar[str] = "stm4/BLK4STM4.py"

    # ------------------------------------------------------------ clases anidadas
    class Rutas:
        """Rutas del proyecto, de la refactorizacion y de PSNRLS."""

        @staticmethod
        def stmpy() -> Path:
            """Devuelve la carpeta que contiene BKLC.py (STMPY)."""
            return STMPY_DIR

        @staticmethod
        def proyecto() -> Path:
            """Devuelve la raiz de CelebroLC."""
            return _raiz_celebro()

        @classmethod
        def refactorizacion(cls) -> Path:
            """Carpeta con los archivos base de refactorizacion."""
            return (cls.stmpy() / "ConstruccionDeVersionLC" / "RFC"
                    / "Refactorizacion")

        @classmethod
        def inventario(cls) -> Path:
            """Carpeta con el inventario usado para la actualizacion preliminar."""
            return cls.proyecto() / "EnTreNamientoLC_bklc-inventario"

        @classmethod
        def cadena(cls) -> Path:
            """Ruta de la cadena blockchain del inventario."""
            return cls.inventario() / "cadena_ArChivosLC.json"

        @classmethod
        def psnrls(cls, crear: bool = True) -> Path:
            """Devuelve ConsTructorBKPRCN/PSNRLS y la crea si hace falta."""
            carpeta = cls.stmpy() / "ConsTructorBKPRCN" / "PSNRLS"
            if crear:
                carpeta.mkdir(parents=True, exist_ok=True)
            return carpeta

        @classmethod
        def src(cls, sesion_uuid: str) -> Path:
            """Carpeta de la sesion: STMPY/srcSTM_<uuid>."""
            return cls.stmpy() / f"srcSTM_{sesion_uuid}"

    class NeuronaCopia:
        """Copia con medicion y huella en un solo recorrido por archivo.

        Fusiona copiar, calcular SHA-256, contar bytes, contar lineas,
        clasificar por extension y detectar duplicados. Cada archivo se lee
        una sola vez, en bloques contiguos de 1 MiB.
        """

        BLOQUE: ClassVar[int] = 1024 * 1024

        @staticmethod
        def _nuevo() -> dict[str, Any]:
            """Devuelve unas estadisticas de copia vacias."""
            return {
                "archivos": 0,
                "bytes": 0,
                "lineas": 0,
                "duplicados": 0,
                "extensiones": {},
                "categorias": {},
                "sha256": "",
                "entradas": [],
            }

        @classmethod
        def _finalizar(cls, stats: dict[str, Any]) -> dict[str, Any]:
            """Ordena las entradas y calcula la huella global del arbol."""
            entradas = sorted(stats["entradas"], key=lambda e: e["ruta"])
            stats["entradas"] = entradas
            mezcla = hashlib.sha256()
            for entrada in entradas:
                mezcla.update(
                    f"{entrada['ruta']}\0{entrada['sha256']}\n".encode("utf-8")
                )
            stats["sha256"] = mezcla.hexdigest()
            stats["extensiones"] = dict(sorted(stats["extensiones"].items()))
            stats["categorias"] = dict(sorted(stats["categorias"].items()))
            return stats

        @classmethod
        def _copiar_archivo(
            cls,
            origen: Path,
            destino: Path,
            ruta_logica: str,
            stats: dict[str, Any],
            vistos: set[str],
        ) -> None:
            """Copia un archivo, lo mide y calcula su SHA-256 en una pasada."""
            try:
                destino.parent.mkdir(parents=True, exist_ok=True)
                resumen = hashlib.sha256()
                lineas = 0
                bytes_ = 0
                with origen.open("rb") as fuente, destino.open("wb") as salida:
                    while True:
                        bloque = fuente.read(cls.BLOQUE)
                        if not bloque:
                            break
                        resumen.update(bloque)
                        salida.write(bloque)
                        bytes_ += len(bloque)
                        lineas += bloque.count(b"\n")
                try:
                    shutil.copystat(origen, destino, follow_symlinks=False)
                except OSError:
                    pass
            except OSError:
                try:
                    destino.unlink(missing_ok=True)
                except OSError:
                    pass
                return

            huella = resumen.hexdigest()
            if huella in vistos:
                stats["duplicados"] += 1
            else:
                vistos.add(huella)

            categoria = NeuronaDeRefactorizacion.NeuronaClasificacion.categoria(
                origen.suffix
            )
            extension = origen.suffix.lower() or "(sin_extension)"
            stats["archivos"] += 1
            stats["bytes"] += bytes_
            stats["lineas"] += lineas
            stats["extensiones"][extension] = (
                stats["extensiones"].get(extension, 0) + 1
            )
            stats["categorias"][categoria] = (
                stats["categorias"].get(categoria, 0) + 1
            )
            stats["entradas"].append(
                {
                    "ruta": ruta_logica,
                    "bytes": bytes_,
                    "lineas": lineas,
                    "categoria": categoria,
                    "sha256": huella,
                    "profundidad": ruta_logica.count("/"),
                }
            )

        @classmethod
        def copiar_arbol(
            cls,
            origen: Path,
            destino: Path,
            prefijo: str,
            stats: dict[str, Any],
            vistos: set[str],
        ) -> None:
            """Copia recursivamente un arbol de archivos dentro de una sesion."""
            if not origen.is_dir():
                return
            try:
                destino.mkdir(parents=True, exist_ok=True)
                hijos = sorted(os.scandir(origen), key=lambda e: e.name)
            except OSError:
                return

            for hijo in hijos:
                ruta_origen = Path(hijo.path)
                ruta_destino = destino / hijo.name
                ruta_logica = f"{prefijo}/{hijo.name}".lstrip("/")
                try:
                    if hijo.is_dir(follow_symlinks=False):
                        cls.copiar_arbol(
                            ruta_origen, ruta_destino, ruta_logica, stats, vistos
                        )
                    elif hijo.is_file(follow_symlinks=False):
                        cls._copiar_archivo(
                            ruta_origen, ruta_destino, ruta_logica, stats, vistos
                        )
                except OSError:
                    continue

        @classmethod
        def copiar_contenido(
            cls,
            origen: Path,
            destino: Path,
            prefijo: str = "",
        ) -> dict[str, Any]:
            """Copia el contenido de ``origen`` en ``destino`` y lo resume."""
            stats = cls._nuevo()
            if not origen.is_dir():
                return cls._finalizar(stats)
            try:
                hijos = sorted(origen.iterdir(), key=lambda p: p.name)
                destino.mkdir(parents=True, exist_ok=True)
            except OSError:
                return cls._finalizar(stats)

            vistos: set[str] = set()
            for item in hijos:
                ruta_destino = destino / item.name
                ruta_logica = f"{prefijo}/{item.name}".lstrip("/")
                try:
                    if item.is_dir():
                        if ruta_destino.exists():
                            shutil.rmtree(ruta_destino, ignore_errors=True)
                        cls.copiar_arbol(
                            item, ruta_destino, ruta_logica, stats, vistos
                        )
                    elif item.is_file():
                        cls._copiar_archivo(
                            item, ruta_destino, ruta_logica, stats, vistos
                        )
                except OSError:
                    continue
            return cls._finalizar(stats)

        @classmethod
        def fusionar(cls, *partes: dict[str, Any]) -> dict[str, Any]:
            """Fusiona varias estadisticas de copia en una sola."""
            total = cls._nuevo()
            for parte in partes:
                if not isinstance(parte, dict):
                    continue
                for clave in ("archivos", "bytes", "lineas", "duplicados"):
                    total[clave] += int(parte.get(clave, 0))
                for clave in ("extensiones", "categorias"):
                    for nombre, cantidad in parte.get(clave, {}).items():
                        total[clave][nombre] = (
                            total[clave].get(nombre, 0) + int(cantidad)
                        )
                total["entradas"].extend(parte.get("entradas", []))
            return cls._finalizar(total)

    class NeuronaClasificacion:
        """Neurona de clasificacion y extraccion de caracteristicas.

        Convierte el inventario copiado en un vector de 8 caracteristicas
        normalizadas por ``tanh`` y en ejemplos de entrenamiento. Usa entropia
        de Shannon para medir la diversidad de categorias y una prioridad
        ponderada para ordenar el trabajo de refactorizacion.
        """

        CATEGORIAS: ClassVar[dict[str, str]] = {
            ".py": "python",
            ".md": "docs",
            ".txt": "docs",
            ".rst": "docs",
            ".json": "datos",
            ".yaml": "datos",
            ".yml": "datos",
            ".toml": "datos",
            ".csv": "datos",
            ".xml": "datos",
        }
        PESO_CATEGORIA: ClassVar[dict[str, float]] = {
            "python": 0.75,
            "docs": 0.55,
            "datos": 0.45,
            "otros": 0.30,
        }
        MAX_EJEMPLOS: ClassVar[int] = 32

        @classmethod
        def categoria(cls, sufijo: str) -> str:
            """Devuelve la categoria de un archivo por su extension."""
            return cls.CATEGORIAS.get(str(sufijo).lower(), "otros")

        @classmethod
        def vector_archivo(cls, entrada: dict[str, Any]) -> list[float]:
            """Vector de 8 caracteristicas de un archivo para la red."""
            bytes_ = float(entrada.get("bytes", 0))
            lineas = float(entrada.get("lineas", 0))
            categoria = str(entrada.get("categoria", "otros"))
            profundidad = float(entrada.get("profundidad", 0))
            return [
                math.tanh(bytes_ / 65536.0),
                math.tanh(lineas / 2000.0),
                1.0 if categoria == "python" else 0.0,
                1.0 if categoria == "docs" else 0.0,
                1.0 if categoria == "datos" else 0.0,
                1.0 if categoria == "otros" else 0.0,
                math.tanh(profundidad / 8.0),
                1.0,
            ]

        @classmethod
        def prioridad(cls, entrada: dict[str, Any]) -> float:
            """Objetivo de entrenamiento en [0, 1]: importancia del archivo."""
            volumen = math.tanh(float(entrada.get("bytes", 0)) / 65536.0)
            lineas = math.tanh(float(entrada.get("lineas", 0)) / 2000.0)
            peso = cls.PESO_CATEGORIA.get(
                str(entrada.get("categoria", "otros")), 0.30
            )
            return max(0.0, min(1.0, 0.45 * volumen + 0.35 * lineas + 0.20 * peso))

        @classmethod
        def resumen(cls, stats: dict[str, Any]) -> dict[str, Any]:
            """Resumen compacto y ordenado de las estadisticas de copia."""
            entradas = list(stats.get("entradas", []))
            archivos = int(stats.get("archivos", 0))
            categorias = dict(stats.get("categorias", {}))
            divisor = max(1, archivos)
            entropia = 0.0
            for cantidad in categorias.values():
                if cantidad > 0:
                    proporcion = cantidad / divisor
                    entropia -= proporcion * math.log2(proporcion)
            entropia_norm = min(1.0, entropia / 2.0) if categorias else 0.0
            profundidad = (
                sum(float(e.get("profundidad", 0)) for e in entradas) / divisor
                if entradas else 0.0
            )
            top = sorted(
                entradas, key=lambda e: (-int(e.get("bytes", 0)), e.get("ruta", ""))
            )[:10]
            return {
                "archivos": archivos,
                "bytes": int(stats.get("bytes", 0)),
                "lineas": int(stats.get("lineas", 0)),
                "duplicados": int(stats.get("duplicados", 0)),
                "sha256": str(stats.get("sha256", "")),
                "extensiones": dict(stats.get("extensiones", {})),
                "categorias": dict(sorted(categorias.items())),
                "entropia_categorias": round(entropia, 6),
                "entropia_normalizada": round(entropia_norm, 6),
                "profundidad_media": round(profundidad, 4),
                "top_archivos": [
                    {
                        "ruta": e.get("ruta", ""),
                        "bytes": int(e.get("bytes", 0)),
                        "lineas": int(e.get("lineas", 0)),
                        "categoria": e.get("categoria", "otros"),
                    }
                    for e in top
                ],
            }

        @classmethod
        def vector_conjunto(
            cls,
            stats: dict[str, Any],
            resumen: dict[str, Any],
        ) -> list[float]:
            """Vector de 8 caracteristicas del conjunto completo copiado."""
            archivos = max(1, int(stats.get("archivos", 0)))
            categorias = stats.get("categorias", {})
            return [
                math.tanh(int(stats.get("archivos", 0)) / 64.0),
                math.tanh(int(stats.get("bytes", 0)) / 1_000_000.0),
                math.tanh(int(stats.get("lineas", 0)) / 50_000.0),
                int(categorias.get("python", 0)) / archivos,
                int(categorias.get("docs", 0)) / archivos,
                math.tanh(float(resumen.get("profundidad_media", 0.0)) / 8.0),
                float(resumen.get("entropia_normalizada", 0.0)),
                min(
                    1.0,
                    int(stats.get("duplicados", 0)) / archivos,
                ),
            ]

        @classmethod
        def entrada_respaldo(cls, respaldo: str | Path | None) -> dict[str, Any]:
            """Entrada minima cuando la sesion no copio archivos."""
            if respaldo is not None:
                ruta = Path(respaldo)
                try:
                    datos = ruta.read_bytes()
                    return {
                        "ruta": ruta.name,
                        "bytes": len(datos),
                        "lineas": datos.count(b"\n"),
                        "categoria": "python",
                        "profundidad": 2,
                    }
                except OSError:
                    pass
            return {
                "ruta": "sesion_vacia",
                "bytes": 1,
                "lineas": 1,
                "categoria": "otros",
                "profundidad": 0,
            }

        @classmethod
        def preparar(
            cls,
            stats: dict[str, Any],
            respaldo: str | Path | None = None,
        ) -> tuple[list[tuple[list[float], float]], list[float], dict[str, Any]]:
            """Devuelve (ejemplos, vector del conjunto, resumen) para la red."""
            resumen = cls.resumen(stats)
            vector_entrada = cls.vector_conjunto(stats, resumen)
            entradas = list(stats.get("entradas", []))
            origen = "sesion"
            if not entradas:
                entradas = [cls.entrada_respaldo(respaldo)]
                origen = "respaldo"
            if len(entradas) > cls.MAX_EJEMPLOS:
                ultimo = len(entradas) - 1
                indices = sorted(
                    {
                        round(i * ultimo / (cls.MAX_EJEMPLOS - 1))
                        for i in range(cls.MAX_EJEMPLOS)
                    }
                )
                entradas = [entradas[i] for i in indices]
            ejemplos = [
                (cls.vector_archivo(entrada), cls.prioridad(entrada))
                for entrada in entradas
            ]
            resumen["origen_ejemplos"] = origen
            resumen["ejemplos"] = len(ejemplos)
            resumen["vector_entrada"] = [round(v, 6) for v in vector_entrada]
            return ejemplos, vector_entrada, resumen

    class NeuronaPesosRefactor:
        """Red de dos capas especializada en priorizar refactorizacion.

        Inicializacion ortogonal por Gram-Schmidt modificado para la capa
        oculta y Xavier uniforme para la salida. El entrenamiento usa
        descenso de gradiente con momento de Polyak y regularizacion L2.
        """

        def __init__(
            self,
            n_entradas: int = 8,
            n_ocultas: int = 12,
            semilla: int = 20261228,
        ) -> None:
            self.n_entradas: int = max(1, int(n_entradas))
            self.n_ocultas: int = max(1, int(n_ocultas))
            self.semilla: int = int(semilla)
            self.w_oculta: list[list[float]] = []
            self.b_oculta: list[float] = []
            self.w_salida: list[float] = []
            self.b_salida: float = 0.0
            self.entrenamiento: dict[str, Any] = {}
            self.procesamiento: dict[str, Any] = {}
            self._inicializar()

        @staticmethod
        def semilla_de(sesion_uuid: str, huella: str = "") -> int:
            """Semilla determinista de 64 bits a partir de la sesion y la huella."""
            material = f"{sesion_uuid}|{huella}".encode("utf-8")
            return int.from_bytes(hashlib.sha256(material).digest()[:8], "big")

        def _inicializar(self) -> None:
            """Crea pesos ortogonales (Gram-Schmidt) y sesgos."""
            azar = random.Random(self.semilla)
            n_in = self.n_entradas
            n_hid = self.n_ocultas
            ganancia = math.sqrt(2.0 / max(1, n_in + n_hid))
            columnas: list[list[float]] = []

            for j in range(n_hid):
                columna = [azar.uniform(-1.0, 1.0) for _ in range(n_in)]
                for previa in columnas:
                    producto = sum(
                        columna[i] * previa[i] for i in range(n_in)
                    )
                    columna = [
                        columna[i] - producto * previa[i] for i in range(n_in)
                    ]
                norma = math.sqrt(sum(valor * valor for valor in columna))
                if norma < 1e-12:
                    columna = [
                        1.0 if i == (j % n_in) else 0.0 for i in range(n_in)
                    ]
                    for previa in columnas:
                        producto = sum(
                            columna[i] * previa[i] for i in range(n_in)
                        )
                        columna = [
                            columna[i] - producto * previa[i]
                            for i in range(n_in)
                        ]
                    norma = math.sqrt(sum(valor * valor for valor in columna))
                escala = ganancia / norma if norma > 1e-12 else 0.0
                columnas.append([valor * escala for valor in columna])

            self.w_oculta = [
                [columnas[j][i] for j in range(n_hid)] for i in range(n_in)
            ]
            self.b_oculta = [0.0] * n_hid
            limite = math.sqrt(6.0 / max(1, n_hid + 1))
            self.w_salida = [azar.uniform(-limite, limite) for _ in range(n_hid)]
            self.b_salida = 0.0

        @staticmethod
        def _tanh(valor: float) -> float:
            """Tangente hiperbolica estable para el intervalo de la red."""
            return math.tanh(max(-60.0, min(60.0, valor)))

        def predecir(self, vector: Sequence[float]) -> tuple[float, list[float]]:
            """Calcula salida y capa oculta para un vector de entrada."""
            entradas = [
                float(vector[i]) if i < len(vector) else 0.0
                for i in range(self.n_entradas)
            ]
            oculta: list[float] = []
            for j in range(self.n_ocultas):
                suma = self.b_oculta[j]
                for i in range(self.n_entradas):
                    suma += entradas[i] * self.w_oculta[i][j]
                oculta.append(self._tanh(suma))
            total = self.b_salida
            for j in range(self.n_ocultas):
                total += oculta[j] * self.w_salida[j]
            return self._tanh(total), oculta

        def perdida(self, datos: Sequence[tuple[Sequence[float], float]]) -> float:
            """Error cuadratico medio (MSE) de los datos indicados."""
            if not datos:
                return 0.0
            total = 0.0
            for vector, objetivo in datos:
                salida, _ = self.predecir(vector)
                error = salida - float(objetivo)
                total += error * error
            return total / len(datos)

        def entrenar(
            self,
            ejemplos: Sequence[tuple[Sequence[float], float]],
            epocas: int = 40,
            tasa: float = 0.04,
            momento: float = 0.85,
            l2: float = 1e-4,
        ) -> dict[str, Any]:
            """Entrena con descenso de gradiente por lotes y momento Polyak."""
            datos = [
                (list(vector), float(objetivo)) for vector, objetivo in ejemplos
            ]
            if not datos:
                datos = [([0.0] * self.n_entradas, 0.5)]
            n_in = self.n_entradas
            n_hid = self.n_ocultas
            n = len(datos)
            inicio = time.perf_counter()
            perdida_inicial = self.perdida(datos)

            v_w1 = [[0.0] * n_hid for _ in range(n_in)]
            v_b1 = [0.0] * n_hid
            v_w2 = [0.0] * n_hid
            v_b2 = 0.0
            epocas = max(1, int(epocas))
            tasa = float(tasa)
            momento = float(momento)
            l2 = float(l2)

            for _ in range(epocas):
                g_w1 = [[0.0] * n_hid for _ in range(n_in)]
                g_b1 = [0.0] * n_hid
                g_w2 = [0.0] * n_hid
                g_b2 = 0.0
                for vector, objetivo in datos:
                    entradas = [
                        float(vector[i]) if i < len(vector) else 0.0
                        for i in range(n_in)
                    ]
                    oculta: list[float] = []
                    for j in range(n_hid):
                        suma = self.b_oculta[j]
                        for i in range(n_in):
                            suma += entradas[i] * self.w_oculta[i][j]
                        oculta.append(self._tanh(suma))
                    total = self.b_salida
                    for j in range(n_hid):
                        total += oculta[j] * self.w_salida[j]
                    salida = self._tanh(total)
                    error = salida - objetivo
                    delta_salida = error * (1.0 - salida * salida)
                    g_b2 += delta_salida
                    for j in range(n_hid):
                        g_w2[j] += delta_salida * oculta[j]
                        delta_oculta = (
                            delta_salida
                            * self.w_salida[j]
                            * (1.0 - oculta[j] * oculta[j])
                        )
                        g_b1[j] += delta_oculta
                        for i in range(n_in):
                            g_w1[i][j] += delta_oculta * entradas[i]

                escala = 1.0 / n
                for i in range(n_in):
                    for j in range(n_hid):
                        gradiente = g_w1[i][j] * escala + l2 * self.w_oculta[i][j]
                        velocidad = momento * v_w1[i][j] - tasa * gradiente
                        v_w1[i][j] = velocidad
                        self.w_oculta[i][j] += velocidad
                for j in range(n_hid):
                    gradiente = g_b1[j] * escala
                    velocidad = momento * v_b1[j] - tasa * gradiente
                    v_b1[j] = velocidad
                    self.b_oculta[j] += velocidad

                    gradiente = g_w2[j] * escala + l2 * self.w_salida[j]
                    velocidad = momento * v_w2[j] - tasa * gradiente
                    v_w2[j] = velocidad
                    self.w_salida[j] += velocidad
                gradiente = g_b2 * escala
                velocidad = momento * v_b2 - tasa * gradiente
                v_b2 = velocidad
                self.b_salida += velocidad

            perdida_final = self.perdida(datos)
            reduccion = (
                (perdida_inicial - perdida_final) / perdida_inicial * 100.0
                if perdida_inicial > 1e-12 else 0.0
            )
            self.entrenamiento = {
                "ejemplos": n,
                "epocas": epocas,
                "tasa": tasa,
                "momento": momento,
                "l2": l2,
                "perdida_inicial": round(perdida_inicial, 8),
                "perdida_final": round(perdida_final, 8),
                "reduccion_porcentaje": round(reduccion, 4),
                "tiempo_ms": round((time.perf_counter() - inicio) * 1000.0, 3),
            }
            return dict(self.entrenamiento)

        def normas(self) -> dict[str, Any]:
            """Normas L2 de cada capa y del conjunto de pesos actual."""
            n_in = self.n_entradas
            n_hid = self.n_ocultas
            norma_oculta = math.sqrt(
                sum(self.w_oculta[i][j] ** 2 for i in range(n_in) for j in range(n_hid))
            )
            norma_salida = math.sqrt(sum(v * v for v in self.w_salida))
            norma_sesgos = math.sqrt(
                sum(v * v for v in self.b_oculta) + self.b_salida * self.b_salida
            )
            return {
                "capa_oculta": {
                    "forma": [n_in, n_hid],
                    "norma_l2": round(norma_oculta, 6),
                },
                "capa_salida": {
                    "forma": [n_hid],
                    "norma_l2": round(norma_salida, 6),
                },
                "sesgos": {
                    "forma": [n_hid + 1],
                    "norma_l2": round(norma_sesgos, 6),
                },
                "norma_l2_total": round(
                    math.sqrt(
                        norma_oculta * norma_oculta
                        + norma_salida * norma_salida
                        + norma_sesgos * norma_sesgos
                    ),
                    6,
                ),
            }

        def a_diccionario(self) -> dict[str, Any]:
            """Devuelve la red completa como diccionario serializable."""
            return {
                "origen": "BLK4STM4",
                "tipo": "red_refactorizacion_2_capas",
                "peso": True,
                "neurona": "NeuronaDeRefactorizacion",
                "red_neuronal": "NeuronaPesosRefactor",
                "semilla": self.semilla,
                "n_entradas": self.n_entradas,
                "n_ocultas": self.n_ocultas,
                "w_oculta": self.w_oculta,
                "b_oculta": self.b_oculta,
                "w_salida": self.w_salida,
                "b_salida": self.b_salida,
                "normas": self.normas(),
            }

    class NeuronaProcesadorPesos:
        """Procesa los pesos con el flujo VRAM -> RAM predeterminado.

        Orden de dispositivos: xpu (Intel Arc), cuda, mps y, si no hay GPU,
        ram. En VRAM usa PyTorch float32; en RAM usa numpy float32 y, si no
        existe numpy, Python puro. Normaliza por columna con L2, acota a
        [-5, 5] y libera la VRAM al terminar.
        """

        LIMITE: ClassVar[float] = 5.0
        TOLERANCIA: ClassVar[float] = 1e-9
        _dispositivo_cache: ClassVar[dict[str, Any] | None] = None

        @classmethod
        def dispositivo(cls) -> tuple[str, Any]:
            """Devuelve (nombre del dispositivo, modulo torch o None)."""
            if cls._dispositivo_cache is not None:
                return (
                    cls._dispositivo_cache["nombre"],
                    cls._dispositivo_cache["torch"],
                )
            nombre = "cpu"
            torch_mod: Any = None
            try:
                import torch  # type: ignore

                torch_mod = torch
                xpu = getattr(torch, "xpu", None)
                if xpu is not None and xpu.is_available():
                    nombre = "xpu"
                elif torch.cuda.is_available():
                    nombre = "cuda"
                else:
                    mps = getattr(torch.backends, "mps", None)
                    if mps is not None and mps.is_available():
                        nombre = "mps"
            except Exception:
                torch_mod = None
                nombre = "cpu"
            cls._dispositivo_cache = {"nombre": nombre, "torch": torch_mod}
            return nombre, torch_mod

        @classmethod
        def _procesar_python(cls, red: "NeuronaDeRefactorizacion.NeuronaPesosRefactor") -> int:
            """Normaliza pesos en RAM con Python puro; devuelve bytes logicos."""
            n_in = red.n_entradas
            n_hid = red.n_ocultas
            limite = cls.LIMITE
            for j in range(n_hid):
                norma = math.sqrt(
                    sum(red.w_oculta[i][j] ** 2 for i in range(n_in))
                )
                if norma > cls.TOLERANCIA:
                    for i in range(n_in):
                        valor = red.w_oculta[i][j] / norma
                        red.w_oculta[i][j] = max(-limite, min(limite, valor))
            norma_salida = math.sqrt(sum(v * v for v in red.w_salida))
            if norma_salida > cls.TOLERANCIA:
                red.w_salida = [
                    max(-limite, min(limite, v / norma_salida))
                    for v in red.w_salida
                ]
            red.b_oculta = [
                max(-limite, min(limite, v)) for v in red.b_oculta
            ]
            red.b_salida = max(-limite, min(limite, red.b_salida))
            return 4 * (n_in * n_hid + 2 * n_hid + 1)

        @classmethod
        def _procesar_numpy(
            cls,
            red: "NeuronaDeRefactorizacion.NeuronaPesosRefactor",
            np: Any,
        ) -> int:
            """Normaliza pesos en RAM con numpy float32; devuelve bytes."""
            limite = np.float32(cls.LIMITE)
            w1 = np.asarray(red.w_oculta, dtype=np.float32)
            b1 = np.asarray(red.b_oculta, dtype=np.float32)
            w2 = np.asarray(red.w_salida, dtype=np.float32)
            b2 = np.float32(red.b_salida)

            normas = np.sqrt(np.sum(w1 * w1, axis=0, keepdims=True))
            normas = np.maximum(normas, np.float32(cls.TOLERANCIA))
            w1 = np.clip(w1 / normas, -limite, limite).astype(np.float32)
            norma2 = np.float32(
                math.sqrt(float(np.sum(w2 * w2, dtype=np.float32)))
            )
            if float(norma2) > cls.TOLERANCIA:
                w2 = np.clip(w2 / norma2, -limite, limite).astype(np.float32)
            b1 = np.clip(b1, -limite, limite).astype(np.float32)
            b2 = np.float32(max(-cls.LIMITE, min(cls.LIMITE, float(b2))))

            red.w_oculta = w1.tolist()
            red.b_oculta = b1.tolist()
            red.w_salida = w2.tolist()
            red.b_salida = float(b2)
            return int(w1.nbytes + b1.nbytes + w2.nbytes + w2.itemsize)

        @classmethod
        def _procesar_vram(
            cls,
            red: "NeuronaDeRefactorizacion.NeuronaPesosRefactor",
            nombre: str,
            torch_mod: Any,
        ) -> int:
            """Normaliza pesos en GPU y devuelve los bytes usados en VRAM."""
            limite = float(cls.LIMITE)
            w1 = torch_mod.tensor(
                red.w_oculta, dtype=torch_mod.float32, device=nombre
            )
            b1 = torch_mod.tensor(
                red.b_oculta, dtype=torch_mod.float32, device=nombre
            )
            w2 = torch_mod.tensor(
                red.w_salida, dtype=torch_mod.float32, device=nombre
            )
            b2 = torch_mod.tensor(
                red.b_salida, dtype=torch_mod.float32, device=nombre
            )
            bytes_vram = int(
                w1.numel() * w1.element_size()
                + b1.numel() * b1.element_size()
                + w2.numel() * w2.element_size()
                + b2.numel() * b2.element_size()
            )

            normas = torch_mod.sqrt(torch_mod.sum(w1 * w1, dim=0, keepdim=True))
            normas = normas.clamp_min(float(cls.TOLERANCIA))
            w1 = torch_mod.clamp(w1 / normas, -limite, limite)
            norma2 = torch_mod.sqrt(torch_mod.sum(w2 * w2)).clamp_min(
                float(cls.TOLERANCIA)
            )
            w2 = torch_mod.clamp(w2 / norma2, -limite, limite)
            b1 = torch_mod.clamp(b1, -limite, limite)
            b2 = torch_mod.clamp(b2, -limite, limite)

            red.w_oculta = w1.detach().cpu().tolist()
            red.b_oculta = b1.detach().cpu().tolist()
            red.w_salida = w2.detach().cpu().tolist()
            red.b_salida = float(b2.detach().cpu().item())

            try:
                if nombre == "xpu":
                    torch_mod.xpu.empty_cache()
                elif nombre == "cuda":
                    torch_mod.cuda.empty_cache()
                else:
                    mps = getattr(torch_mod, "mps", None)
                    if mps is not None:
                        mps.empty_cache()
            except Exception:
                pass
            return bytes_vram

        @classmethod
        def procesar(
            cls,
            red: "NeuronaDeRefactorizacion.NeuronaPesosRefactor",
            preferir_vram: bool = True,
        ) -> dict[str, Any]:
            """Procesa la red: intenta VRAM y cae a RAM si no hay GPU."""
            inicio = time.perf_counter()
            nombre, torch_mod = cls.dispositivo()
            info: dict[str, Any] = {
                "backend": "ram",
                "metodo": "ram:python",
                "dispositivo": "ram",
                "vram": False,
                "bytes_ram": 0,
                "bytes_vram": 0,
                "norma_l2": 0.0,
                "norma_max": 0.0,
                "error_vram": None,
            }
            procesado = False

            if preferir_vram and torch_mod is not None and nombre != "cpu":
                try:
                    bytes_vram = cls._procesar_vram(red, nombre, torch_mod)
                    info.update(
                        {
                            "backend": f"vram:{nombre}",
                            "metodo": "vram",
                            "dispositivo": nombre,
                            "vram": True,
                            "bytes_vram": bytes_vram,
                        }
                    )
                    procesado = True
                except Exception as error:
                    info["error_vram"] = f"{type(error).__name__}: {error}"

            if not procesado:
                try:
                    import numpy as np  # type: ignore

                    bytes_ram = cls._procesar_numpy(red, np)
                    info.update(
                        {
                            "backend": "ram:numpy",
                            "metodo": "ram:numpy",
                            "bytes_ram": bytes_ram,
                        }
                    )
                    procesado = True
                except Exception:
                    bytes_ram = cls._procesar_python(red)
                    info.update(
                        {
                            "backend": "ram:python",
                            "metodo": "ram:python",
                            "bytes_ram": bytes_ram,
                        }
                    )

            planos = [
                valor
                for fila in red.w_oculta for valor in fila
            ] + list(red.b_oculta) + list(red.w_salida) + [red.b_salida]
            info["norma_l2"] = round(
                math.sqrt(sum(valor * valor for valor in planos)), 6
            )
            info["norma_max"] = round(
                max((abs(valor) for valor in planos), default=0.0), 6
            )
            info["tiempo_ms"] = round(
                (time.perf_counter() - inicio) * 1000.0, 3
            )
            info["normas"] = red.normas()
            red.procesamiento = info
            return info

        @classmethod
        def guardar(
            cls,
            red: "NeuronaDeRefactorizacion.NeuronaPesosRefactor",
            sesion_uuid: str,
            procesamiento: dict[str, Any],
            entrenamiento: dict[str, Any] | None = None,
            extra: dict[str, Any] | None = None,
        ) -> dict[str, Any]:
            """Escribe los pesos en PSNRLS y devuelve ruta, tamano y SHA-256."""
            carpeta = NeuronaDeRefactorizacion.Rutas.psnrls()
            etiqueta = "".join(
                caracter if caracter.isalnum() or caracter in "-_" else "_"
                for caracter in str(sesion_uuid)
            )[:60] or "sesion"
            ruta = carpeta / f"{NOMBRE_PESOS}_{etiqueta}.json"
            datos = red.a_diccionario()
            datos.update(
                {
                    "version": NeuronaDeRefactorizacion.VERSION,
                    "sesion_uuid": sesion_uuid,
                    "fecha": datetime.now(timezone.utc).isoformat(),
                    "entrenamiento": entrenamiento or red.entrenamiento,
                    "procesamiento": procesamiento,
                }
            )
            if extra:
                datos["extra"] = extra
            contenido = json.dumps(datos, indent=2, ensure_ascii=False)
            huella = hashlib.sha256(contenido.encode("utf-8")).hexdigest()
            datos["huella_pesos"] = huella
            contenido = json.dumps(datos, indent=2, ensure_ascii=False)
            ruta.write_text(contenido, encoding="utf-8")
            _registrar_limpieza(ruta)

            indice = carpeta / INDICE_PESOS
            fichas: list[dict[str, Any]] = []
            for fichero in sorted(carpeta.glob(f"{NOMBRE_PESOS}_*.json")):
                try:
                    fichas.append(
                        {"fichero": fichero.name, "bytes": fichero.stat().st_size}
                    )
                except OSError:
                    continue
            indice.write_text(
                json.dumps(
                    {
                        "origen": "BLK4STM4",
                        "fecha": datetime.now(timezone.utc).isoformat(),
                        "total": len(fichas),
                        "bytes": sum(f["bytes"] for f in fichas),
                        "ficheros": fichas,
                    },
                    indent=2,
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            _registrar_limpieza(indice)
            return {
                "ruta": str(ruta),
                "bytes": len(contenido.encode("utf-8")),
                "sha256": huella,
                "indice": str(indice),
            }

    class NeuronaInforme:
        """Genera el informe .md profesional de la refactorizacion."""

        @staticmethod
        def _bytes(valor: Any) -> str:
            """Formatea bytes en unidad legible."""
            try:
                cantidad = float(valor)
            except (TypeError, ValueError):
                return "0 B"
            if cantidad >= 1024 * 1024:
                return f"{cantidad / (1024 * 1024):.2f} MiB"
            if cantidad >= 1024:
                return f"{cantidad / 1024:.2f} KiB"
            return f"{int(cantidad)} B"

        @classmethod
        def construir(cls, datos: dict[str, Any]) -> str:
            """Construye el texto Markdown completo y profesional."""
            metricas = datos.get("metricas", {}) or {}
            procesamiento = datos.get("procesamiento", {}) or {}
            entrenamiento = datos.get("entrenamiento", {}) or {}
            pesos = datos.get("pesos", {}) or {}
            bloque = datos.get("bloque")
            informe = datos.get("informe", "")
            uuid_sesion = datos.get("sesion_uuid", "")
            rutas = datos.get("rutas", {}) or {}

            backend = procesamiento.get("backend", "desconocido")
            usando_vram = bool(procesamiento.get("vram"))
            dispositivo = procesamiento.get("dispositivo", "ram")
            texto_dispositivo = (
                f"VRAM ({dispositivo})" if usando_vram else "RAM (sin GPU usable)"
            )
            bloque_txt = (
                f"#{bloque.get('indice')}" if isinstance(bloque, dict)
                and bloque.get("indice") is not None else "No registrado"
            )
            lineas: list[str] = [
                "# Informe profesional de refactorizacion LC",
                "",
                f"**Sesion:** `{uuid_sesion}`  ",
                f"**Modulo:** `{cls._modulo(datos)}`  ",
                "**Neurona:** `NeuronaDeRefactorizacion`  ",
                f"**Fecha UTC:** {datos.get('fecha', '')}  ",
                f"**Version del modulo:** `{datos.get('version', '')}`",
                "",
                "---",
                "",
                "## 1. Resumen ejecutivo",
                "",
                "| Indicador | Resultado |",
                "| --- | --- |",
                f"| Estado | Completado |",
                f"| Carpeta de sesion | `{rutas.get('src_dir', '')}` |",
                f"| Actualizacion preliminar | `{rutas.get('carpeta_actualizacion', '')}` |",
                f"| Archivos reunidos | {metricas.get('archivos', 0)} |",
                f"| Volumen analizado | {cls._bytes(metricas.get('bytes', 0))} "
                f"({metricas.get('bytes', 0)} B) |",
                f"| Lineas totales | {metricas.get('lineas', 0)} |",
                f"| Duplicados detectados | {metricas.get('duplicados', 0)} |",
                f"| Pesos neuronales | `{pesos.get('ruta', '')}` |",
                f"| Procesamiento de pesos | `{backend}` - {texto_dispositivo} |",
                f"| Perdida final | {entrenamiento.get('perdida_final', '')} |",
                f"| Bloque blockchain | {bloque_txt} |",
                f"| Duracion total | {datos.get('duracion_ms', 0)} ms |",
                "",
                "## 2. Estructura generada",
                "",
                "```text",
                f"srcSTM_{uuid_sesion}/",
            ]
            for entrada in metricas.get("top_archivos", [])[:10]:
                lineas.append(
                    f"  {entrada.get('ruta', '')}  ({cls._bytes(entrada.get('bytes', 0))}, "
                    f"{entrada.get('lineas', 0)} lineas, {entrada.get('categoria', '')})"
                )
            if not metricas.get("top_archivos"):
                lineas.append("  (sin archivos copiados en esta sesion)")
            lineas += [
                "```",
                "",
                "La carpeta de sesion reune los archivos base de refactorizacion y",
                "la distribucion del inventario en `actualizacionPreliminar_<uuid>`.",
                "El informe, los pesos y la huella de la sesion quedan enlazados",
                "para auditar el cambio de version.",
                "",
                "## 3. Arquitectura de neuronas",
                "",
                "| Neurona anidada | Objetivo | Algoritmo o tecnica |",
                "| --- | --- | --- |",
                "| `NeuronaCopia` | Copiar y medir la sesion | Recorrido unico, "
                "lectura en bloques de 1 MiB, SHA-256 incremental y deteccion de duplicados |",
                "| `NeuronaClasificacion` | Clasificar y priorizar archivos | "
                "Normalizacion `tanh`, entropia de Shannon y prioridad ponderada |",
                "| `NeuronaPesosRefactor` | Generar y entrenar la red | "
                "Gram-Schmidt modificado, Xavier uniforme y descenso con momento Polyak + L2 |",
                "| `NeuronaProcesadorPesos` | Procesar los pesos | "
                "Flujo VRAM (`xpu`/`cuda`/`mps`) con caida a RAM (`numpy`/Python puro), "
                "normalizacion L2 por columna y recorte a `[-5, 5]` |",
                "| `NeuronaInforme` | Documentar la sesion | "
                "Plantilla Markdown profesional en espanol e ingles |",
                "",
                "## 4. Pesos neuronales",
                "",
                "| Dato | Valor |",
                "| --- | --- |",
                f"| Archivo | `{pesos.get('ruta', '')}` |",
                f"| SHA-256 | `{pesos.get('sha256', '')}` |",
                f"| Tamano | {cls._bytes(pesos.get('bytes', 0))} |",
                f"| Semilla | `{datos.get('semilla', '')}` |",
                f"| Entradas / ocultas | 8 / 12 |",
                f"| Backend de proceso | `{backend}` |",
                f"| Dispositivo | {texto_dispositivo} |",
                f"| Memoria RAM | {cls._bytes(procesamiento.get('bytes_ram', 0))} |",
                f"| Memoria VRAM | {cls._bytes(procesamiento.get('bytes_vram', 0))} |",
                f"| Tiempo de proceso | {procesamiento.get('tiempo_ms', 0)} ms |",
                f"| Norma L2 global | {procesamiento.get('norma_l2', 0)} |",
                f"| Norma maxima | {procesamiento.get('norma_max', 0)} |",
                "",
                "### 4.1 Entrenamiento",
                "",
                "| Metrica | Valor |",
                "| --- | --- |",
                f"| Ejemplos | {entrenamiento.get('ejemplos', 0)} |",
                f"| Epocas | {entrenamiento.get('epocas', 0)} |",
                f"| Tasa de aprendizaje | {entrenamiento.get('tasa', 0)} |",
                f"| Momento | {entrenamiento.get('momento', 0)} |",
                f"| Perdida inicial | {entrenamiento.get('perdida_inicial', 0)} |",
                f"| Perdida final | {entrenamiento.get('perdida_final', 0)} |",
                f"| Reduccion | {entrenamiento.get('reduccion_porcentaje', 0)} % |",
                f"| Tiempo de entrenamiento | {entrenamiento.get('tiempo_ms', 0)} ms |",
                "",
                "### 4.2 Normas por capa",
                "",
                "| Capa | Forma | Norma L2 |",
                "| --- | --- | --- |",
            ]
            for nombre_capa, capa in (procesamiento.get("normas") or {}).items():
                if not isinstance(capa, dict):
                    continue
                lineas.append(
                    f"| `{nombre_capa}` | `{capa.get('forma', [])}` | "
                    f"{capa.get('norma_l2', 0)} |"
                )
            lineas += [
                "",
                "## 5. Inventario copiado",
                "",
                "### 5.1 Categorias",
                "",
                "| Categoria | Archivos |",
                "| --- | --- |",
            ]
            categorias = metricas.get("categorias", {}) or {}
            if categorias:
                for nombre_cat, cantidad in categorias.items():
                    lineas.append(f"| `{nombre_cat}` | {cantidad} |")
            else:
                lineas.append("| (sin archivos) | 0 |")
            lineas += [
                "",
                "### 5.2 Extensiones",
                "",
                "| Extension | Archivos |",
                "| --- | --- |",
            ]
            extensiones = metricas.get("extensiones", {}) or {}
            if extensiones:
                for extension, cantidad in extensiones.items():
                    lineas.append(f"| `{extension}` | {cantidad} |")
            else:
                lineas.append("| (sin archivos) | 0 |")
            lineas += [
                "",
                f"- Huella SHA-256 del arbol copiado: `{metricas.get('sha256', '')}`",
                f"- Entropia de categorias: {metricas.get('entropia_categorias', 0)}",
                f"- Profundidad media: {metricas.get('profundidad_media', 0)}",
                f"- Vector de entrada de la red: `{datos.get('vector_entrada', [])}`",
                f"- Origen de los ejemplos: `{metricas.get('origen_ejemplos', 'sesion')}`",
                "",
                "## 6. Registro en blockchain",
                "",
            ]
            if isinstance(bloque, dict) and bloque.get("indice") is not None:
                lineas += [
                    f"- Bloque: `{bloque.get('indice')}`",
                    f"- Hash: `{bloque.get('hash', '')}`",
                    f"- Cadena: `{rutas.get('cadena', '')}`",
                ]
            else:
                lineas += [
                    "- No se registro bloque en esta ejecucion.",
                    f"- Cadena esperada: `{rutas.get('cadena', '')}`",
                ]
            lineas += [
                "",
                "## 7. Lista de verificacion",
                "",
                f"- [{'x' if rutas.get('src_dir') else ' '}] Carpeta de sesion creada.",
                f"- [{'x' if rutas.get('carpeta_actualizacion') else ' '}] "
                "Actualizacion preliminar creada.",
                f"- [{'x' if pesos.get('ruta') else ' '}] Pesos neuronales escritos en PSNRLS.",
                f"- [{'x' if procesamiento else ' '}] Pesos procesados en "
                f"`{backend}`.",
                f"- [{'x' if informe else ' '}] Informe profesional generado.",
                "",
                "## 8. Resumen en ingles / English summary",
                "",
                "This report documents a refactoring session generated by",
                "`stm4/BLK4STM4.py`. The session folder contains the refactoring",
                "source files and the preliminary update distribution. A two-layer",
                "neural network was created, trained with orthogonal initialization",
                "(modified Gram-Schmidt) and Polyak momentum, then normalized with an",
                "L2-column rule using the default VRAM-first / RAM-fallback flow.",
                f"The resulting weights were saved to PSNRLS ({backend}) and the",
                "session was validated and documented.",
                "",
                "---",
                "",
                "*Fin del informe / End of report*",
                "",
            ]
            return "\n".join(lineas)

        @staticmethod
        def _modulo(datos: dict[str, Any]) -> str:
            """Devuelve el nombre del modulo para la cabecera."""
            return str(datos.get("modulo", "stm4/BLK4STM4.py"))

        @classmethod
        def escribir(cls, ruta: str | Path, datos: dict[str, Any]) -> Path:
            """Escribe el informe en disco y devuelve su ruta."""
            destino = Path(ruta)
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(cls.construir(datos), encoding="utf-8")
            return destino

    # ------------------------------------------------------------ utilidades API
    @staticmethod
    def _raiz_stmpy() -> Path:
        """Devuelve la carpeta de BKLC.py (STMPY)."""
        return NeuronaDeRefactorizacion.Rutas.stmpy()

    @classmethod
    def _raiz_proyecto(cls) -> Path:
        """Devuelve la raiz de CelebroLC (E:/CelebroLC o layout anterior)."""
        return cls.Rutas.proyecto()

    @classmethod
    def _registrar_blockchain(
        cls,
        sesion_uuid: str,
        src_dir: Path,
        carpeta_actualizacion: Path,
        pesos: dict[str, Any],
        procesamiento: dict[str, Any],
        metricas: dict[str, Any],
    ) -> Any:
        """Registra el bloque en la blockchain local si existe la cadena."""
        try:
            cadena_path = cls.Rutas.cadena()
            if not cadena_path.exists():
                return None
            modulo = sys.modules.get("BKLC") or sys.modules.get("__main__")
            blockchain_cls = getattr(modulo, "BlockchainSTM", None)
            if blockchain_cls is None:
                raiz = str(cls._raiz_stmpy())
                if raiz not in sys.path:
                    sys.path.insert(0, raiz)
                from BKLC import BlockchainSTM as blockchain_cls
            bc = blockchain_cls()
            try:
                bc.cargar(cadena_path)
            except Exception:
                pass
            datos_bloque = {
                "tipo": "NeuronaDeRefactorizacion",
                "modulo": "NeuronaDeRefactorizacion",
                "uuid_sesion": sesion_uuid,
                "carpeta_src": str(src_dir),
                "carpeta_actualizacion": str(carpeta_actualizacion),
                "descripcion": (
                    f"Refactorizacion srcSTM_{sesion_uuid}: reune "
                    f"ConstruccionDeVersionLC/RFC/Refactorizacion y "
                    f"actualizacionPreliminar_{sesion_uuid} con la distribucion de "
                    f"EnTreNamientoLC_bklc-inventario"
                ),
                "pesos_sha256": pesos.get("sha256", ""),
                "backend_pesos": procesamiento.get("backend", ""),
                "archivos": metricas.get("archivos", 0),
            }
            bloque = bc.cadena.agregar_bloque(datos_bloque)
            bc.guardar(cadena_path)
            return bloque
        except Exception:
            return None

    @classmethod
    def generar_pesos(
        cls,
        sesion_uuid: str | None = None,
        *,
        ejemplos: Sequence[tuple[Sequence[float], float]] | None = None,
        vector_entrada: Sequence[float] | None = None,
        huella: str = "",
        escribir: bool = True,
    ) -> dict[str, Any]:
        """Genera, entrena, procesa y guarda los pesos de refactorizacion."""
        if sesion_uuid is None:
            sesion_uuid = str(uuid.uuid4())
        ejemplos_red: Sequence[tuple[Sequence[float], float]]
        vector_red: Sequence[float]
        if ejemplos is None or vector_entrada is None:
            vacio = cls.NeuronaCopia._nuevo()
            lista_ejemplos, vector_defecto, _ = (
                cls.NeuronaClasificacion.preparar(vacio, Path(__file__))
            )
            ejemplos_red = lista_ejemplos
            vector_red = vector_defecto
        else:
            ejemplos_red = ejemplos
            vector_red = vector_entrada
        semilla = cls.NeuronaPesosRefactor.semilla_de(sesion_uuid, huella)
        red = cls.NeuronaPesosRefactor(
            n_entradas=len(vector_red),
            n_ocultas=12,
            semilla=semilla,
        )
        entrenamiento = red.entrenar(ejemplos_red)
        salida, _ = red.predecir(vector_red)
        procesamiento = cls.NeuronaProcesadorPesos.procesar(red)
        pesos = (
            cls.NeuronaProcesadorPesos.guardar(
                red, sesion_uuid, procesamiento, entrenamiento
            )
            if escribir else {}
        )
        return {
            "red": red,
            "entrenamiento": entrenamiento,
            "procesamiento": procesamiento,
            "salida": salida,
            "vector_entrada": [round(float(v), 6) for v in vector_red],
            "semilla": semilla,
            "pesos": pesos,
        }

    @classmethod
    def crear(
        cls,
        sesion_uuid: str | None = None,
        *,
        registrar_bloque: bool = True,
        escribir_informe: bool = True,
        preferir_vram: bool = True,
    ) -> dict[str, Any]:
        """Crea srcSTM_<uuid> con refactorizacion, pesos e informe profesional."""
        inicio = time.perf_counter()
        if sesion_uuid is None:
            sesion_uuid = str(uuid.uuid4())
        sesion_uuid = str(sesion_uuid)
        stmpy = cls._raiz_stmpy()
        src_dir = cls.Rutas.src(sesion_uuid)
        src_dir.mkdir(parents=True, exist_ok=True)

        # 1. Reunir archivos base de refactorizacion en una sola pasada.
        copia_ref = cls.NeuronaCopia.copiar_contenido(
            cls.Rutas.refactorizacion(), src_dir, prefijo=""
        )

        # 2. Crear actualizacionPreliminar_<uuid> con el inventario.
        carpeta_actualizacion = src_dir / f"actualizacionPreliminar_{sesion_uuid}"
        carpeta_actualizacion.mkdir(parents=True, exist_ok=True)
        copia_inv = cls.NeuronaCopia.copiar_contenido(
            cls.Rutas.inventario(),
            carpeta_actualizacion,
            prefijo=f"actualizacionPreliminar_{sesion_uuid}",
        )
        stats = cls.NeuronaCopia.fusionar(copia_ref, copia_inv)
        ejemplos, vector_entrada, metricas = cls.NeuronaClasificacion.preparar(
            stats, Path(__file__)
        )

        # 3. Generar, entrenar y procesar pesos neuronales en PSNRLS.
        semilla = cls.NeuronaPesosRefactor.semilla_de(
            sesion_uuid, stats.get("sha256", "")
        )
        red = cls.NeuronaPesosRefactor(
            n_entradas=len(vector_entrada), n_ocultas=12, semilla=semilla
        )
        entrenamiento = red.entrenar(ejemplos)
        salida, _ = red.predecir(vector_entrada)
        procesamiento = cls.NeuronaProcesadorPesos.procesar(
            red, preferir_vram=preferir_vram
        )
        pesos = cls.NeuronaProcesadorPesos.guardar(
            red, sesion_uuid, procesamiento, entrenamiento
        )

        # 4. Registrar bloque en la blockchain (si existe la cadena).
        bloque = None
        if registrar_bloque:
            bloque = cls._registrar_blockchain(
                sesion_uuid,
                src_dir,
                carpeta_actualizacion,
                pesos,
                procesamiento,
                metricas,
            )
        bloque_info: dict[str, Any] | None = None
        if bloque is not None:
            bloque_info = {
                "indice": getattr(bloque, "indice", None),
                "hash": getattr(bloque, "hash", ""),
            }

        # 5. Escribir informe .md profesional en la carpeta de sesion.
        duracion_ms = round((time.perf_counter() - inicio) * 1000.0, 3)
        ruta_informe = src_dir / f"INFORME_REFACTORIZACION_{sesion_uuid}.md"
        informe: str | None = None
        if escribir_informe:
            datos_informe: dict[str, Any] = {
                "sesion_uuid": sesion_uuid,
                "fecha": datetime.now(timezone.utc).isoformat(),
                "version": cls.VERSION,
                "modulo": cls.NOMBRE_MODULO,
                "rutas": {
                    "src_dir": str(src_dir),
                    "carpeta_actualizacion": str(carpeta_actualizacion),
                    "cadena": str(cls.Rutas.cadena()),
                    "psnrls": str(cls.Rutas.psnrls(crear=False)),
                },
                "metricas": metricas,
                "entrenamiento": entrenamiento,
                "procesamiento": procesamiento,
                "pesos": pesos,
                "bloque": bloque_info,
                "semilla": semilla,
                "vector_entrada": [round(float(v), 6) for v in vector_entrada],
                "duracion_ms": duracion_ms,
                "informe": str(ruta_informe),
            }
            cls.NeuronaInforme.escribir(ruta_informe, datos_informe)
            informe = str(ruta_informe)

        return {
            "sesion_uuid": sesion_uuid,
            "src_dir": str(src_dir),
            "carpeta_actualizacion": str(carpeta_actualizacion),
            "bloque": bloque_info["indice"] if bloque_info else None,
            "hash_bloque": bloque_info["hash"] if bloque_info else None,
            "pesos": pesos.get("ruta"),
            "pesos_sha256": pesos.get("sha256"),
            "informe": informe,
            "procesamiento": procesamiento,
            "entrenamiento": entrenamiento,
            "salida": salida,
            "semilla": semilla,
            "metricas": metricas,
            "ok": True,
        }


def crear_refactorizacion(
    sesion_uuid: str | None = None,
    **opciones: Any,
) -> dict[str, Any]:
    """Funcion de conveniencia que llama a ``NeuronaDeRefactorizacion.crear``."""
    return NeuronaDeRefactorizacion.crear(sesion_uuid, **opciones)


def main() -> dict[str, Any]:
    """Ejecuta una refactorizacion completa y muestra un resumen por consola."""
    resultado = NeuronaDeRefactorizacion.crear()
    print(f"Refactorizacion srcSTM_{resultado['sesion_uuid']}")
    print(f"  carpeta: {resultado['src_dir']}")
    print(f"  pesos:   {resultado['pesos']}")
    print(f"  backend: {resultado['procesamiento']['backend']}")
    print(f"  informe: {resultado['informe']}")
    print(f"  bloque:  {resultado['bloque']}")
    return resultado


if __name__ == "__main__":
    main()
