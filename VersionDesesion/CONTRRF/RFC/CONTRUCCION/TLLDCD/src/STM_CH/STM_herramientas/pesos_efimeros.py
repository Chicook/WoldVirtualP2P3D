"""Pesos neuronales efimeros: viven solo mientras la sesion esta activa.

Regla del dueno (2026-12-30): nada de lo que LucIA guarda en PSNRL debe
sobrevivir al cierre de la sesion.  Al cerrar se hace, en este orden:

  1. Se leen y resumen los archivos de PSNRL (pesos, refuerzo, memoria...).
  2. Se copia el volcado a RAM (registro en memoria del proceso) y se intenta
     copiar a VRAM con el primer backend GPU disponible (torch.cuda / cupy).
     Si no hay backend se informa ``disponible=False`` con el motivo: nunca se
     afirma un envio a VRAM que no ha ocurrido.
  3. Se redacta un informe ``.md`` en lenguaje natural con lo que procesaron
     esas neuronas durante la sesion.
  4. Solo si el informe se escribio con exito se vacia PSNRL.

El informe se guarda fuera de PSNRL (``psnrl_dir.parent / "informes_psnrl"``
o ``LUCIA_INFORMES_DIR``) porque PSNRL se borra justo despues.

El modulo es autocontenido (solo stdlib; numpy/torch/cupy opcionales) para
poder cargarse tambien por ruta de archivo desde celebro_3D, cuyo paquete
``STM_CH`` es otro distinto del principal.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import threading
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

MARCA_SESION = "_sesion_activa.json"
NOMBRE_INFORMES = "informes_psnrl"
MAX_ENVIOS_RAM = 8

CAPAS = ("ENRN", "RF_EN", "RF_SL", "RNP", "SLRN")
NEURONAS_POR_CAPA = 10

_ESTADO: Dict[str, Any] = {"activa": False, "sesion_id": "", "inicio": 0.0, "psnrl": ""}
_ENVIOS_RAM: List[Dict[str, Any]] = []
_LOCK = threading.Lock()


# ------------------------------------------------------------------ rutas

def psnrl_por_defecto() -> Path:
    """PSNRL canonico, leido en caliente para respetar parches de pruebas.

    ``STM_CH.STM_herramientas.rutas.PSNRL_DIR`` puede cambiar en tiempo de
    ejecucion (pruebas herméticas); se consulta el atributo del modulo vivo.
    """
    try:
        from STM_CH.STM_herramientas import rutas as _rutas  # type: ignore

        return Path(_rutas.PSNRL_DIR)
    except Exception:
        return Path(__file__).resolve().parents[1] / "PSNRL"


def informes_por_defecto(psnrl_dir: Path) -> Path:
    """Carpeta de informes: ``LUCIA_INFORMES_DIR`` o hermana de PSNRL."""
    forzada = os.getenv("LUCIA_INFORMES_DIR", "").strip()
    if forzada:
        return Path(forzada)
    return psnrl_dir.parent / NOMBRE_INFORMES


# ------------------------------------------------------------------ sesion

def activar_sesion(psnrl_dir: Any = None, sesion_id: str = "", modelo: str = "") -> Dict[str, Any]:
    """Marca PSNRL como activo en esta sesion (deja ``_sesion_activa.json``)."""
    d = Path(psnrl_dir) if psnrl_dir is not None else psnrl_por_defecto()
    d.mkdir(parents=True, exist_ok=True)
    ahora = time.time()
    sid = sesion_id or time.strftime("LUCIA_%Y%m%d_%H%M%S")
    marca = {
        "sesion_id": sid,
        "inicio": ahora,
        "inicio_iso": _iso(ahora),
        "pid": os.getpid(),
        "modelo": modelo,
    }
    ruta = d / MARCA_SESION
    ruta.write_text(json.dumps(marca, ensure_ascii=False), encoding="utf-8")
    with _LOCK:
        _ESTADO.update({"activa": True, "sesion_id": sid, "inicio": ahora, "psnrl": str(d)})
    return {"ok": True, "sesion_id": sid, "marca": str(ruta), "psnrl": str(d)}


def sesion_activa(psnrl_dir: Any = None) -> bool:
    """True mientras exista la marca de sesion viva en PSNRL."""
    d = Path(psnrl_dir) if psnrl_dir is not None else psnrl_por_defecto()
    return (d / MARCA_SESION).is_file()


def ultimo_envio_ram() -> Optional[Dict[str, Any]]:
    """Ultimo volcado retenido en RAM (metadatos; no expone los bytes en claro)."""
    with _LOCK:
        if not _ENVIOS_RAM:
            return None
        ultimo = _ENVIOS_RAM[-1]
        return {k: v for k, v in ultimo.items() if k not in ("archivos", "pesos")}


# ------------------------------------------------------------------ formato

def _iso(ts: float) -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))


def _sha256(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


def _miles(n: int) -> str:
    return f"{int(n):,}".replace(",", ".")


def _duracion(segundos: float) -> str:
    segundos = max(0, int(segundos))
    minutos, seg = divmod(segundos, 60)
    horas, minutos = divmod(minutos, 60)
    if horas:
        return f"{horas} h {minutos} min"
    if minutos:
        return f"{minutos} min {seg} s"
    return f"{seg} s"


def _nombre_seguro(texto: str) -> str:
    return "".join(c if (c.isalnum() or c in "-_.") else "_" for c in texto)[:80] or "sesion"


# ------------------------------------------------------------------ analisis

def _frase_npz(datos: bytes) -> Tuple[str, Optional[List[float]]]:
    """Describe una matriz de pesos NPZ; devuelve (frase, pesos_decodificados)."""
    try:
        import io

        import numpy as np  # type: ignore

        with np.load(io.BytesIO(datos)) as archivo:
            claves = list(archivo.files)
            if not claves:
                return "Archivo NPZ sin matrices dentro.", None
            clave = "pesos" if "pesos" in claves else claves[0]
            matriz = np.asarray(archivo[clave], dtype=np.float32).flatten()
        total = int(matriz.size)
        if total == 0:
            return "Archivo NPZ con una matriz de pesos vacia.", None
        media = float(matriz.mean())
        minimo = float(matriz.min())
        maximo = float(matriz.max())
        pesos = [round(float(x), 6) for x in matriz.tolist()]
        frase = (
            f"Pesos sinapticos ({total} valores, clave `{clave}`): media {media:+.4f}, "
            f"minimo {minimo:+.4f}, maximo {maximo:+.4f}."
        )
        if total == len(CAPAS) * NEURONAS_POR_CAPA:
            medias = []
            for i, capa in enumerate(CAPAS):
                trozo = matriz[i * NEURONAS_POR_CAPA:(i + 1) * NEURONAS_POR_CAPA]
                medias.append((capa, float(trozo.mean())))
            alta = max(medias, key=lambda par: par[1])
            baja = min(medias, key=lambda par: par[1])
            detalle = ", ".join(f"{capa} {media:+.4f}" for capa, media in medias)
            frase += (
                f" La red tiene {len(CAPAS)} capas de {NEURONAS_POR_CAPA} neuronas "
                f"({detalle}); la capa con mas peso medio fue {alta[0]} ({alta[1]:+.4f}) "
                f"y la de menos {baja[0]} ({baja[1]:+.4f})."
            )
        return frase, pesos
    except Exception as error:  # noqa: BLE001 - sin numpy o npz ilegible
        return (
            "Archivo NPZ de pesos binarios comprimidos; no se pudo leer la matriz "
            f"({error.__class__.__name__})."
        ), None


def _frase_json(nombre: str, datos: bytes) -> Tuple[str, Dict[str, Any]]:
    """Describe un JSON de PSNRL en lenguaje natural."""
    try:
        contenido = json.loads(datos.decode("utf-8", "replace"))
    except Exception:
        return f"Archivo JSON ilegible ({_miles(len(datos))} bytes).", {}
    if not isinstance(contenido, dict):
        return f"Archivo JSON con {len(contenido) if isinstance(contenido, list) else 1} entradas.", {}

    if nombre.startswith("memoria_"):
        turnos = contenido.get("turnos") if isinstance(contenido.get("turnos"), list) else []
        tonos = Counter(str(t.get("tono", "")) for t in turnos if isinstance(t, dict) and t.get("tono"))
        valencias = []
        for t in turnos:
            if isinstance(t, dict):
                try:
                    valencias.append(float(t.get("valencia", 0.0)))
                except (TypeError, ValueError):
                    pass
        frase = f"Memoria de la sesion: {len(turnos)} turnos registrados."
        if tonos:
            tono, veces = tonos.most_common(1)[0]
            frase += f" El tono dominante fue «{tono}» ({veces} de {len(turnos)})."
        if valencias:
            frase += f" La valencia media fue {sum(valencias) / len(valencias):+.3f}."
        prompts = [
            str(t.get("prompt", "")).strip()
            for t in turnos
            if isinstance(t, dict) and str(t.get("prompt", "")).strip()
        ]
        if prompts:
            frase += f" Lo ultimo que se le pregunto: «{prompts[-1][:120]}»."
        return frase, {"turnos": len(turnos)}

    if nombre == "perfil_usuario.json":
        return (
            "Perfil agregado del usuario: "
            f"{int(contenido.get('turnos_totales', 0) or 0)} turnos historicos."
        ), {"turnos_totales": int(contenido.get("turnos_totales", 0) or 0)}

    if nombre == MARCA_SESION:
        return (
            f"Sello de sesion activa: {contenido.get('sesion_id', '?')} "
            f"(inicio {contenido.get('inicio_iso', '?')}, pid {contenido.get('pid', '?')})."
        ), {}

    if "etiqueta" in contenido:
        frase = (
            f"Checkpoint «{contenido.get('etiqueta')}»: red de "
            f"{contenido.get('neuronas', '?')} neuronas con deriva acumulada "
            f"{float(contenido.get('deriva', 0.0) or 0.0):.6f}."
        )
        extra = {}
        for clave in ("pasos_entrenamiento", "deriva_acumulada", "total_neuronas"):
            if clave in contenido:
                extra[clave] = contenido[clave]
        return frase, extra

    return f"Archivo JSON con claves: {', '.join(sorted(contenido)[:8])}.", {}


def _examinar_archivo(ruta: Path, raiz: Path) -> Dict[str, Any]:
    datos = ruta.read_bytes()
    nombre = ruta.relative_to(raiz).as_posix()
    base = ruta.name.lower()
    info: Dict[str, Any] = {
        "nombre": nombre,
        "bytes": len(datos),
        "sha256": _sha256(datos),
        "tipo": "otro",
        "frase": "",
        "pesos": None,
    }
    if base.endswith(".json"):
        info["tipo"] = "json"
        info["frase"], _ = _frase_json(base, datos)
    elif base.endswith(".npz"):
        info["tipo"] = "npz"
        info["frase"], info["pesos"] = _frase_npz(datos)
    elif base.endswith(".pkl"):
        info["tipo"] = "pickle"
        info["frase"] = (
            "Modelo RF_SL (Gradient Boosting) serializado en pickle; se describe sin "
            "desempaquetarlo por seguridad al no confiar en binarios."
        )
    else:
        info["frase"] = f"Archivo de datos de {_miles(len(datos))} bytes."
    info["datos"] = datos
    return info


# ------------------------------------------------------------------ destinos

def _enviar_a_ram(clave: str, psnrl: Path, examinados: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Retiene una copia de los pesos en la memoria del proceso."""
    resumen = hashlib.sha256()
    bytes_totales = 0
    archivos: Dict[str, bytes] = {}
    pesos: Dict[str, List[float]] = {}
    for item in examinados:
        resumen.update(item["nombre"].encode("utf-8"))
        resumen.update(item["datos"])
        bytes_totales += len(item["datos"])
        archivos[item["nombre"]] = item["datos"]
        if item.get("pesos"):
            pesos[item["nombre"]] = item["pesos"]
    sello = resumen.hexdigest()
    registro = {
        "clave": clave,
        "creado": time.time(),
        "psnrl": str(psnrl),
        "bytes": bytes_totales,
        "sha256": sello,
        "archivos": archivos,
        "pesos": pesos,
    }
    with _LOCK:
        _ENVIOS_RAM.append(registro)
        del _ENVIOS_RAM[:-MAX_ENVIOS_RAM]
        registros = len(_ENVIOS_RAM)
    return {"ok": True, "bytes": bytes_totales, "sha256": sello, "clave": clave, "registros": registros}


def _enviar_a_vram(examinados: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Intenta copiar los pesos a VRAM con el primer backend GPU real.

    Honesto por construccion: sin backend devuelve ``disponible=False`` y el
    motivo; nunca simula un envio que no ha ocurrido.
    """
    motivos: List[str] = []
    try:
        import torch  # type: ignore

        if torch.cuda.is_available():
            dispositivo = str(torch.cuda.get_device_name(0))
            total = 0
            for item in examinados:
                tensor = torch.frombuffer(bytearray(item["datos"]), dtype=torch.uint8).to("cuda")
                total += int(tensor.numel())
            torch.cuda.synchronize()
            return {
                "ok": True,
                "disponible": True,
                "backend": "torch.cuda",
                "dispositivo": dispositivo,
                "bytes": total,
                "motivo": "",
            }
        motivos.append("torch.cuda.is_available()=False")
    except ImportError:
        motivos.append("torch no instalado")
    except Exception as error:  # noqa: BLE001
        motivos.append(f"torch.cuda fallo: {error}")

    try:
        import cupy  # type: ignore

        total = 0
        for item in examinados:
            arreglo = cupy.asarray(bytearray(item["datos"]), dtype=cupy.uint8)
            cupy.cuda.Stream.null.synchronize()
            total += int(arreglo.size)
        return {
            "ok": True,
            "disponible": True,
            "backend": "cupy",
            "dispositivo": str(cupy.cuda.runtime.getDeviceProperties(0).get("name", "GPU")),
            "bytes": total,
            "motivo": "",
        }
    except ImportError:
        motivos.append("cupy no instalado")
    except Exception as error:  # noqa: BLE001
        motivos.append(f"cupy fallo: {error}")

    return {
        "ok": False,
        "disponible": False,
        "backend": "",
        "dispositivo": "",
        "bytes": 0,
        "motivo": "; ".join(motivos) or "sin backend GPU",
    }


# ------------------------------------------------------------------ informe

def _redactar_informe(
    psnrl: Path,
    examinados: List[Dict[str, Any]],
    ram: Dict[str, Any],
    vram: Dict[str, Any],
    motivo: str,
    sesion_id: str,
    inicio_sesion: Optional[float],
    extra: Dict[str, Any],
) -> str:
    ahora = time.time()
    bytes_totales = sum(item["bytes"] for item in examinados)
    lineas: List[str] = [
        "# Informe de pesos neuronales efimeros · LucIA",
        "",
        f"- **Cerrado:** {_iso(ahora)} (`{motivo}`)",
        f"- **Sesion:** `{sesion_id}`",
    ]
    if inicio_sesion:
        lineas.append(f"- **Duracion:** {_duracion(ahora - inicio_sesion)}")
    lineas += [
        f"- **Directorio PSNRL:** `{psnrl}`",
        (
            f"- **Balance:** {len(examinados)} archivos ({_miles(bytes_totales)} bytes) examinados, "
            f"volcados a RAM y borrados del disco tras escribir este informe."
        ),
        "",
        "## Que procesaron mis neuronas durante esta sesion",
        "",
    ]
    for item in examinados:
        lineas.append(f"- **`{item['nombre']}`** — {item['frase']}")
    lineas += [
        "",
        "## Destino de mis pesos al cerrar la sesion",
        "",
        (
            f"- **RAM (memoria del proceso):** si — {_miles(ram.get('bytes', 0))} bytes retenidos "
            f"en el registro `{ram.get('clave', '?')}` (sha256 `{str(ram.get('sha256', ''))[:16]}…`). "
            "Incluye las matrices decodificadas para consultarlas mientras viva la sesion actual."
        ),
    ]
    if vram.get("disponible"):
        lineas.append(
            f"- **VRAM (memoria de GPU):** si — {_miles(vram.get('bytes', 0))} bytes copiados con "
            f"`{vram.get('backend')}` en `{vram.get('dispositivo')}`."
        )
    else:
        lineas.append(
            "- **VRAM (memoria de GPU):** NO disponible — "
            f"{vram.get('motivo', 'sin backend GPU')}. No afirmo un envio a VRAM que no ha ocurrido; "
            "los pesos solo llegaron a la RAM."
        )
    lineas += [
        "- **Disco (PSNRL):** eliminado — el directorio queda vacio; la proxima sesion parte de cero.",
        "",
        "## Archivos eliminados",
        "",
        "| Archivo | Bytes | SHA-256 | Tipo |",
        "|---|---:|---|---|",
    ]
    for item in examinados:
        lineas.append(
            f"| `{item['nombre']}` | {_miles(item['bytes'])} | `{item['sha256'][:16]}…` | {item['tipo']} |"
        )
    if extra:
        lineas += ["", "## Datos del cierre", ""]
        for clave, valor in extra.items():
            lineas.append(f"- **{clave}:** {valor}")
    lineas += [
        "",
        "## Como se genero este informe",
        "",
        (
            "Lo redacto `STM_CH/STM_herramientas/pesos_efimeros.py` dentro del propio proceso de "
            "cierre, leyendo las cifras de los archivos justo antes de borrarlos (sin LLM, porque "
            "los pesos ya no existen cuando se escribe la ultima linea). Cada frase resume un "
            "archivo real; el detalle exacto queda en la tabla de arriba con su SHA-256."
        ),
        "",
        "---",
        "",
        f"_Informe generado el {_iso(ahora)} en `{psnrl.parent / NOMBRE_INFORMES}`._",
        "",
    ]
    return "\n".join(lineas)


# ------------------------------------------------------------------ cierre

def _vaciar_directorio(d: Path) -> Tuple[List[str], List[str]]:
    borrados: List[str] = []
    errores: List[str] = []
    for hijo in sorted(d.iterdir()):
        try:
            if hijo.is_dir() and not hijo.is_symlink():
                shutil.rmtree(hijo)
            else:
                hijo.unlink()
            borrados.append(hijo.name)
        except Exception as error:  # noqa: BLE001
            errores.append(f"{hijo.name}: {error}")
    return borrados, errores


def cerrar_sesion_efimera(
    psnrl_dir: Any = None,
    informes_dir: Any = None,
    motivo: str = "cierre_sesion",
    sesion_id: str = "",
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Cierre efimero de PSNRL: volcar a RAM/VRAM, informar en .md y borrar.

    Si PSNRL no existe o esta vacio devuelve ``ok=True`` con ``archivos=0`` y
    no escribe informe.  Si el informe no se puede escribir NO se borra nada:
    sin informe no hay borrado.  Nunca lanza excepcion.
    """
    d = Path(psnrl_dir) if psnrl_dir is not None else psnrl_por_defecto()
    resultado: Dict[str, Any] = {
        "ok": True,
        "psnrl": str(d),
        "motivo": motivo,
        "sesion_id": sesion_id,
        "archivos": 0,
        "bytes": 0,
        "eliminados": [],
        "informe": "",
        "ram": {},
        "vram": {},
    }
    try:
        if not d.is_dir():
            resultado["vacio"] = True
            return resultado
        ficheros = sorted(p for p in d.rglob("*") if p.is_file() and not p.is_symlink())
        if not ficheros:
            resultado["vacio"] = True
            return resultado

        examinados = [_examinar_archivo(p, d) for p in ficheros]
        inicio_sesion: Optional[float] = None
        sid = sesion_id
        for item in examinados:
            if item["nombre"] == MARCA_SESION:
                try:
                    marca = json.loads(item["datos"].decode("utf-8", "replace"))
                    if not sid:
                        sid = str(marca.get("sesion_id", ""))
                    inicio_sesion = float(marca.get("inicio", 0.0)) or None
                except Exception:
                    pass
        if not sid:
            try:
                with _LOCK:
                    sid = str(_ESTADO.get("sesion_id", "")) or time.strftime("LUCIA_%Y%m%d_%H%M%S")
            except Exception:
                sid = time.strftime("LUCIA_%Y%m%d_%H%M%S")

        clave_ram = f"ram_{_nombre_seguro(sid)}_{int(time.time())}"
        ram = _enviar_a_ram(clave_ram, d, examinados)
        vram = _enviar_a_vram(examinados)

        dir_informes = Path(informes_dir) if informes_dir is not None else informes_por_defecto(d)
        texto = _redactar_informe(
            d, examinados, ram, vram, motivo, sid, inicio_sesion, dict(extra or {})
        )
        dir_informes.mkdir(parents=True, exist_ok=True)
        ruta_informe = dir_informes / (
            f"informe_psnrl_{_nombre_seguro(sid)}_{time.strftime('%Y%m%d_%H%M%S')}.md"
        )
        ruta_informe.write_text(texto, encoding="utf-8")

        borrados, errores = _vaciar_directorio(d)
        with _LOCK:
            _ESTADO.update({"activa": False})
        resultado.update({
            "ok": not errores,
            "sesion_id": sid,
            "archivos": len(examinados),
            "bytes": sum(item["bytes"] for item in examinados),
            "eliminados": borrados,
            "errores": errores,
            "informe": str(ruta_informe),
            "ram": {k: v for k, v in ram.items()},
            "vram": vram,
        })
        return resultado
    except Exception as error:  # noqa: BLE001 - el cierre nunca tumba al llamador
        resultado.update({
            "ok": False,
            "error": f"{error.__class__.__name__}: {error}",
            "informe": "",
        })
        return resultado
