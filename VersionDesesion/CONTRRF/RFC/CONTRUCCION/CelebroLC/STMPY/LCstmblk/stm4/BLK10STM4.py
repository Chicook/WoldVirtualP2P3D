"""BLK10STM4 - Subsistema de pesos con subrutina VRAM/RAM -> Markdown.

Flujo de vida de los pesos:
  1. Crear los pesos iniciales reproducibles (``Pesos``).
  2. Guardarlos en disco en formato JSON.
  3. Antes de borrarlos, enviarlos a VRAM (si hay GPU con PyTorch) y RAM.
  4. Procesarlos y generar un archivo ``.md`` con las estadisticas y la
     descripcion del directorio de los pesos.
  5. Borrar el fichero de pesos al cerrar la sesion (``atexit``) y liberar
     los buffers de VRAM/RAM.

Modulo autonomo preparado para importar. No se importa en ningun otro archivo.
"""
from __future__ import annotations

import atexit
import gc
import json
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, ClassVar

__all__ = ["Pesos", "SubrutinaMemoriaMD"]


class SubrutinaMemoriaMD:
    """Subrutina eficiente: mueve pesos a VRAM/RAM, los procesa y genera un .md.

    La carga de PyTorch es perezosa: si no hay GPU disponible, el procesado
    se ejecuta directamente en RAM sin coste de arranque.
    """

    _pendientes_cierre: ClassVar[list[tuple[Path, Path | None, bool]]] = []
    _atexit_registrado: ClassVar[bool] = False

    def __init__(self) -> None:
        self._buffer_ram: dict[str, Any] | None = None
        self._buffer_vram: dict[str, Any] | None = None
        self.dispositivo: str = "cpu"

    def _cargar_torch_si_disponible(self) -> Any | None:
        try:
            import torch  # type: ignore[import-not-found]  # importacion perezosa
        except Exception:
            return None
        if torch.cuda.is_available():
            self.dispositivo = "cuda"
            return torch
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            self.dispositivo = "mps"
            return torch
        self.dispositivo = "cpu"
        return None

    def enviar_a_ram(self, datos: dict[str, Any]) -> dict[str, Any]:
        """Copia el diccionario de pesos a un buffer en RAM."""
        self._buffer_ram = {
            "semilla": datos.get("semilla", 0),
            "n_entradas": datos.get("n_entradas", 0),
            "n_ocultas": datos.get("n_ocultas", 0),
            "w_oculta": [list(fila) for fila in datos.get("w_oculta", [])],
            "b_oculta": list(datos.get("b_oculta", [])),
            "w_salida": list(datos.get("w_salida", [])),
            "b_salida": float(datos.get("b_salida", 0.0)),
        }
        return self._buffer_ram

    def enviar_a_vram(self, datos: dict[str, Any]) -> bool:
        """Envia los tensores de pesos a VRAM si hay GPU disponible."""
        torch = self._cargar_torch_si_disponible()
        if torch is None:
            self._buffer_vram = None
            return False
        self._buffer_vram = {
            "w_oculta": torch.tensor(datos.get("w_oculta", []), dtype=torch.float32, device=self.dispositivo),
            "b_oculta": torch.tensor(datos.get("b_oculta", []), dtype=torch.float32, device=self.dispositivo),
            "w_salida": torch.tensor(datos.get("w_salida", []), dtype=torch.float32, device=self.dispositivo),
            "b_salida": torch.tensor(float(datos.get("b_salida", 0.0)), dtype=torch.float32, device=self.dispositivo),
        }
        return True

    def procesar(self, datos: dict[str, Any]) -> dict[str, Any]:
        """Envia los pesos a RAM y VRAM y calcula estadisticas de cada capa."""
        en_ram = self.enviar_a_ram(datos)
        en_vram = self.enviar_a_vram(datos)

        valores_oculta = [v for fila in en_ram["w_oculta"] for v in fila]
        todos = valores_oculta + en_ram["b_oculta"] + en_ram["w_salida"] + [en_ram["b_salida"]]
        total = len(todos)
        media = (sum(todos) / total) if total else 0.0
        minimo = min(todos) if total else 0.0
        maximo = max(todos) if total else 0.0

        return {
            "dispositivo": self.dispositivo,
            "en_vram": en_vram,
            "en_ram": True,
            "semilla": en_ram["semilla"],
            "n_entradas": en_ram["n_entradas"],
            "n_ocultas": en_ram["n_ocultas"],
            "total_parametros": total,
            "min": minimo,
            "max": maximo,
            "media": media,
        }

    @staticmethod
    def describir_directorio(directorio: Path) -> list[str]:
        """Devuelve una descripcion breve de los archivos del directorio."""
        if not directorio.is_dir():
            return [f"- Directorio no disponible: `{directorio}`"]
        lineas: list[str] = []
        for entrada in sorted(directorio.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
            if entrada.is_dir():
                lineas.append(f"- `[DIR]` `{entrada.name}/`")
            else:
                try:
                    tam = entrada.stat().st_size
                except OSError:
                    tam = 0
                lineas.append(f"- `[FILE]` `{entrada.name}` ({tam} bytes)")
        return lineas or ["- *(directorio vacio)*"]

    def exportar_md(
        self,
        datos: dict[str, Any],
        ruta_pesos: Path,
        ruta_md: Path | None = None,
    ) -> Path:
        """Procesa los pesos en VRAM/RAM y escribe el informe .md."""
        resumen = self.procesar(datos)
        directorio = ruta_pesos.parent
        destino = ruta_md if ruta_md is not None else ruta_pesos.with_suffix(".md")
        destino.parent.mkdir(parents=True, exist_ok=True)

        marca = datetime.now(timezone.utc).isoformat()
        lineas = [
            f"# Informe de pesos: {ruta_pesos.stem}",
            "",
            f"- **Fecha (UTC):** `{marca}`",
            f"- **Archivo origen:** `{ruta_pesos.name}`",
            f"- **Directorio:** `{directorio}`",
            f"- **Dispositivo:** `{resumen['dispositivo']}` (VRAM: `{resumen['en_vram']}`, RAM: `{resumen['en_ram']}`)",
            "",
            "## Resumen de parametros",
            f"- **Semilla:** `{resumen['semilla']}`",
            f"- **Capas:** `{resumen['n_entradas']}` entradas -> `{resumen['n_ocultas']}` ocultas -> `1` salida",
            f"- **Total de parametros:** `{resumen['total_parametros']}`",
            f"- **Min / Media / Max:** `{resumen['min']:.6f}` / `{resumen['media']:.6f}` / `{resumen['max']:.6f}`",
            "",
            "## Descripcion del directorio",
            *self.describir_directorio(directorio),
            "",
        ]
        destino.write_text("\n".join(lineas), encoding="utf-8")
        return destino

    def liberar(self) -> None:
        """Libera los buffers de RAM y VRAM."""
        self._buffer_ram = None
        if self._buffer_vram is not None:
            self._buffer_vram.clear()
            self._buffer_vram = None
            if self.dispositivo == "cuda":
                try:
                    import torch  # type: ignore[import-not-found]

                    torch.cuda.empty_cache()
                except Exception:
                    pass
        gc.collect()

    @classmethod
    def programar_cierre(
        cls,
        ruta_pesos: Path,
        ruta_md: Path | None = None,
        borrar_despues: bool = True,
    ) -> None:
        """Programa: VRAM/RAM -> .md -> borrado de pesos al cerrar la sesion."""
        cls._pendientes_cierre.append((Path(ruta_pesos), Path(ruta_md) if ruta_md else None, borrar_despues))
        if not cls._atexit_registrado:
            atexit.register(cls.ejecutar_cierre)
            cls._atexit_registrado = True

    @classmethod
    def ejecutar_cierre(cls) -> None:
        """Ejecuta el procesado VRAM/RAM -> .md y borra los JSON pendientes."""
        sub = cls()
        while cls._pendientes_cierre:
            ruta_pesos, ruta_md, borrar = cls._pendientes_cierre.pop(0)
            if ruta_pesos.is_file():
                try:
                    datos = json.loads(ruta_pesos.read_text(encoding="utf-8"))
                    sub.exportar_md(datos, ruta_pesos, ruta_md=ruta_md)
                except Exception:
                    pass
                finally:
                    sub.liberar()
                if borrar:
                    Pesos.eliminar(ruta_pesos)


class Pesos:
    """Subsistema de pesos: genera, guarda, procesa en VRAM/RAM -> .md y borra.

    Red de 2 capas:
      w_oculta[i][j] : peso de la entrada i a la oculta j
      b_oculta[j]    : sesgo de la oculta j
      w_salida[j]    : peso de la oculta j a la salida
      b_salida       : sesgo de la salida
    """

    __slots__ = (
        "semilla",
        "n_entradas",
        "n_ocultas",
        "w_oculta",
        "b_oculta",
        "w_salida",
        "b_salida",
    )

    def __init__(self, n_entradas: int, n_ocultas: int, semilla: int = 20261223) -> None:
        azar = random.Random(semilla)
        self.semilla: int = semilla
        self.n_entradas: int = n_entradas
        self.n_ocultas: int = n_ocultas
        self.w_oculta: list[list[float]] = [
            [azar.uniform(-0.5, 0.5) for _ in range(n_ocultas)]
            for _ in range(n_entradas)
        ]
        self.b_oculta: list[float] = [azar.uniform(-0.5, 0.5) for _ in range(n_ocultas)]
        self.w_salida: list[float] = [azar.uniform(-0.5, 0.5) for _ in range(n_ocultas)]
        self.b_salida: float = azar.uniform(-0.5, 0.5)

    def a_diccionario(self) -> dict[str, Any]:
        """Devuelve los pesos como diccionario para guardarlos en JSON."""
        return {
            "semilla": self.semilla,
            "n_entradas": self.n_entradas,
            "n_ocultas": self.n_ocultas,
            "w_oculta": self.w_oculta,
            "b_oculta": self.b_oculta,
            "w_salida": self.w_salida,
            "b_salida": self.b_salida,
        }

    @classmethod
    def desde_diccionario(cls, datos: dict[str, Any]) -> "Pesos":
        """Reconstruye los pesos a partir de un diccionario del JSON."""
        pesos = cls(
            int(datos.get("n_entradas", 1)),
            int(datos.get("n_ocultas", 1)),
            int(datos.get("semilla", 0)),
        )
        pesos.w_oculta = datos.get("w_oculta", pesos.w_oculta)
        pesos.b_oculta = datos.get("b_oculta", pesos.b_oculta)
        pesos.w_salida = datos.get("w_salida", pesos.w_salida)
        pesos.b_salida = float(datos.get("b_salida", pesos.b_salida))
        return pesos

    def guardar(
        self,
        ruta: str | Path,
        registrar_cierre: bool = False,
        ruta_md: str | Path | None = None,
    ) -> Path:
        """Guarda los pesos en JSON y opcionalmente programa VRAM/RAM -> .md -> borrar."""
        destino = Path(ruta)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(
            json.dumps(self.a_diccionario(), separators=(",", ":"), ensure_ascii=False),
            encoding="utf-8",
        )
        if registrar_cierre:
            SubrutinaMemoriaMD.programar_cierre(
                destino,
                ruta_md=Path(ruta_md) if ruta_md is not None else None,
                borrar_despues=True,
            )
        return destino

    def procesar_y_borrar(
        self,
        ruta: str | Path,
        ruta_md: str | Path | None = None,
        al_cerrar_sesion: bool = False,
    ) -> Path:
        """Orden completo: guardar -> enviar a VRAM/RAM -> generar .md -> borrar."""
        ruta_pesos = self.guardar(ruta)
        if al_cerrar_sesion:
            SubrutinaMemoriaMD.programar_cierre(
                ruta_pesos,
                ruta_md=Path(ruta_md) if ruta_md is not None else None,
                borrar_despues=True,
            )
            return Path(ruta_md) if ruta_md is not None else ruta_pesos.with_suffix(".md")

        sub = SubrutinaMemoriaMD()
        try:
            md = sub.exportar_md(
                self.a_diccionario(),
                ruta_pesos,
                ruta_md=Path(ruta_md) if ruta_md is not None else None,
            )
        finally:
            sub.liberar()
        self.eliminar(ruta_pesos)
        return md

    @staticmethod
    def eliminar(ruta: str | Path) -> bool:
        """Borra el fichero de pesos si existe. Devuelve True si lo borro."""
        try:
            archivo = Path(ruta)
            if archivo.exists():
                archivo.unlink()
                return True
        except OSError:
            pass
        return False
