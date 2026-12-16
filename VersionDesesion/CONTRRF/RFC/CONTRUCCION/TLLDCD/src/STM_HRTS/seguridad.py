"""Subrutinas Python de refuerzo de seguridad.

Equivalentes en Python de las protecciones desarrolladas en el visor C# y en
STM_DEF (junio-diciembre 2026): formato canónico de credenciales, comparación
en tiempo constante, confinamiento de rutas, validación de URLs, límites de
entrada, extracción segura de ZIP y lanzamiento de procesos sin shell.

Solo usa la biblioteca estándar y no abre conexiones de red ni ejecuta acciones
por sí mismo: son utilidades para que los puntos de entrada Python puedan
validar datos externos de forma fail-closed.
"""
from __future__ import annotations

import io
import ipaddress
import json
import os
import re
import secrets
import stat
import subprocess
import zipfile
from pathlib import Path
from typing import Any, BinaryIO, Iterable, List, Optional, Sequence, Tuple, Union
from urllib.parse import parse_qs, unquote, urlparse

# Límites alineados con la política de entrada del visor.
LONGITUD_TOKEN_SESION = 32
MAX_CUERPO_API = 64 * 1024
MAX_TEXTO = 4096
MAX_URL = 2048
MAX_RUTA_WEB = 1024
MAX_PROFUNDIDAD_JSON = 16
MAX_ENTRADAS_ZIP = 20_000
MAX_BYTES_ZIP = 2 * 1024 * 1024 * 1024
MAX_BYTES_ENTRADA_ZIP = 512 * 1024 * 1024
MAX_ENTRADAS_LEIDAS = 64 * 1024

_RE_TOKEN_HEX = re.compile(r"^[0-9a-f]{32}$")
_RESERVADOS_WINDOWS = frozenset(
    {"con", "prn", "aux", "nul"}
    | {f"com{i}" for i in range(1, 10)}
    | {f"lpt{i}" for i in range(1, 10)}
)


# ──────────────────────────────────────────────────────────────────────────
# 1. Credenciales y criptografía básica
# ──────────────────────────────────────────────────────────────────────────


def es_token_hex(token: Any, bytes_: int = 16) -> bool:
    """True si ``token`` es hex en minúsculas con la longitud exacta pedida."""
    if not isinstance(token, str) or bytes_ <= 0:
        return False
    if len(token) != bytes_ * 2:
        return False
    return all(c in "0123456789abcdef" for c in token)


def normalizar_token_sesion(token: Any) -> Optional[str]:
    """Normaliza una credencial de sesión; devuelve None si no es canónica.

    El formato canónico es exactamente 32 caracteres hexadecimales en
    minúsculas. Un espacio alrededor se tolera; cualquier otro contenido se
    rechaza (fail-closed).
    """
    if not isinstance(token, str):
        return None
    limpio = token.strip()
    return limpio if es_token_hex(limpio, LONGITUD_TOKEN_SESION // 2) else None


def nuevo_token_sesion() -> str:
    """Genera una credencial de sesión criptográficamente aleatoria."""
    return secrets.token_hex(LONGITUD_TOKEN_SESION // 2)


def comparar_tiempo_constante(a: Union[str, bytes, None], b: Union[str, bytes, None]) -> bool:
    """Compara dos secretos en tiempo constante sin lanzar por tipos raros."""
    if a is None or b is None:
        return False
    if isinstance(a, str) != isinstance(b, str):
        return False
    if isinstance(a, str):
        a = a.encode("utf-8", errors="strict")
        b = b.encode("utf-8", errors="strict")
    try:
        return secrets.compare_digest(a, b)
    except (TypeError, ValueError):
        return False


def credencial_coincide(esperada: Any, recibida: Any) -> bool:
    """Comprueba una credencial presentada contra la esperada, fail-closed.

    Si la credencial esperada no tiene formato canónico no se autoriza nunca,
    aunque la recibida esté vacía.
    """
    limpia_esperada = normalizar_token_sesion(esperada)
    if limpia_esperada is None:
        return False
    limpia_recibida = normalizar_token_sesion(recibida)
    if limpia_recibida is None:
        return False
    return comparar_tiempo_constante(limpia_esperada, limpia_recibida)


def token_de_url(url: Any) -> Optional[str]:
    """Extrae y normaliza ``?invitacion=`` de una URL."""
    if not isinstance(url, str):
        return None
    try:
        valores = parse_qs(urlparse(url).query).get("invitacion", [])
    except ValueError:
        return None
    return normalizar_token_sesion(valores[0]) if valores else None


# ──────────────────────────────────────────────────────────────────────────
# 2. Rutas y nombres de archivo
# ──────────────────────────────────────────────────────────────────────────


def _contiene_control(texto: str) -> bool:
    return any(ord(c) < 32 or ord(c) == 127 for c in texto)


def _parte_ruta_segura(parte: str) -> bool:
    if not parte or parte in (".", ".."):
        return False
    if any(c in parte for c in '<>:"|?*'):
        return False
    if _contiene_control(parte):
        return False
    if parte.rstrip(" .") != parte:
        return False
    nombre_base = parte.split(".", 1)[0].upper()
    return nombre_base not in _RESERVADOS_WINDOWS


def resolver_ruta_entrada(raiz: Union[str, os.PathLike[str]], entrada: Union[str, os.PathLike[str]]) -> Path:
    """Devuelve la ruta bajo ``raiz`` o lanza ``ValueError`` si escapa de ella.

    Rechaza rutas absolutas, unidades de Windows, ``..``, separadores
    inesperados y nombres reservados. La comprobación se hace sobre la ruta
    resuelta para detectar también escapes mediante enlaces simbólicos.
    """
    base = Path(raiz).resolve()
    crudo = os.fspath(entrada)
    if not isinstance(crudo, str) or not crudo:
        raise ValueError("ruta de entrada vacía o no textual")
    if _contiene_control(crudo) or crudo.startswith(("/", "\\")):
        raise ValueError("ruta absoluta o con caracteres de control")
    if len(crudo) > 1 and crudo[1] == ":":
        raise ValueError("ruta con unidad de Windows")

    relativa = Path(crudo.replace("\\", "/"))
    if relativa.is_absolute():
        raise ValueError("ruta absoluta")
    for parte in relativa.parts:
        if not _parte_ruta_segura(parte):
            raise ValueError(f"componente de ruta no permitido: {parte!r}")

    destino = (base / relativa).resolve()
    if destino != base and base not in destino.parents:
        raise ValueError("ruta fuera de la raíz permitida")
    return destino


def ruta_contenida(raiz: Union[str, os.PathLike[str]], ruta: Union[str, os.PathLike[str]]) -> bool:
    """True si ``ruta`` queda dentro de ``raiz``."""
    try:
        destino = Path(ruta).resolve()
        base = Path(raiz).resolve()
        return destino == base or base in destino.parents
    except (OSError, ValueError):
        return False


# ──────────────────────────────────────────────────────────────────────────
# 3. URLs, SSRF y rutas web
# ──────────────────────────────────────────────────────────────────────────


def es_ip_local_o_peligrosa(host: Any) -> bool:
    """True si ``host`` es una IP que no debe alcanzarse desde un par P2P.

    Se permiten rangos privados de LAN (la malla local es un caso de uso
    legítimo); se rechazan loopback, link-local, multicast, reservadas y la IP
    de metadatos de nube.
    """
    if not isinstance(host, str):
        return True
    limpio = host.strip().strip("[]").lower().rstrip(".")
    if not limpio:
        return True
    if limpio in {
        "localhost",
        "localhost.localdomain",
        "ip6-localhost",
        "metadata.google.internal",
        "metadata",
    } or limpio.endswith(".localhost"):
        return True
    try:
        ip = ipaddress.ip_address(limpio)
    except ValueError:
        return False
    if ip.version == 6 and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return bool(
        ip.is_loopback
        or ip.is_unspecified
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or (ip.version == 6 and ip.is_site_local)
    )


def url_http_valida(valor: Any, permitir_credenciales: bool = False) -> Tuple[bool, Any]:
    """Valida una URL http/https y devuelve ``(ok, ParseResult | None)``."""
    if not isinstance(valor, str):
        return False, None
    texto = valor.strip()
    if not texto or len(texto) > MAX_URL or _contiene_control(texto):
        return False, None
    try:
        parsed = urlparse(texto)
        if parsed.scheme.lower() not in ("http", "https") or not parsed.hostname:
            return False, None
        if (parsed.username or parsed.password) and not permitir_credenciales:
            return False, None
        # Acceder a .port valida puertos mal formados.
        _ = parsed.port
    except ValueError:
        return False, None
    if not parsed.hostname or _contiene_control(parsed.hostname):
        return False, None
    return True, parsed


def url_par_permitida(valor: Any) -> bool:
    """True si una URL de par es http/https y no apunta a loopback/link-local."""
    ok, parsed = url_http_valida(valor)
    if not ok or parsed is None:
        return False
    host = parsed.hostname or ""
    if host.lower().rstrip(".").endswith(".internal"):
        return False
    return not es_ip_local_o_peligrosa(host)


def es_ruta_web_permitida(ruta: Any) -> bool:
    """Valida una ruta de API local: absoluta, sin ``..`` ni separadores raros."""
    if not isinstance(ruta, str) or not ruta.startswith("/"):
        return False
    if len(ruta) > MAX_RUTA_WEB or _contiene_control(ruta) or "\\" in ruta:
        return False
    decodificada = unquote(ruta)
    if _contiene_control(decodificada) or "\\" in decodificada:
        return False
    for segmento in decodificada.split("/"):
        if segmento == "..":
            return False
        if "%2e" in segmento.lower() or "%2f" in segmento.lower():
            return False
    return True


# ──────────────────────────────────────────────────────────────────────────
# 4. Límites de entrada y JSON
# ──────────────────────────────────────────────────────────────────────────


def recortar(valor: Any, maximo: int = MAX_TEXTO) -> str:
    """Texto seguro para logs: convierte a str y limita su longitud."""
    return ("" if valor is None else str(valor))[: max(0, maximo)]


def leer_bytes_acotados(origen: Union[bytes, bytearray, BinaryIO], max_bytes: int) -> bytes:
    """Lee como máximo ``max_bytes``; si hay más, lanza ``ValueError``."""
    if max_bytes < 0:
        raise ValueError("límite negativo")
    if isinstance(origen, (bytes, bytearray)):
        datos = bytes(origen)
        if len(datos) > max_bytes:
            raise ValueError("entrada supera el máximo permitido")
        return datos
    if not hasattr(origen, "read"):
        raise TypeError("origen no readable")
    partes: List[bytes] = []
    total = 0
    while True:
        trozo = origen.read(min(MAX_ENTRADAS_LEIDAS, max_bytes + 1 - total))
        if not trozo:
            break
        if isinstance(trozo, str):
            trozo = trozo.encode("utf-8")
        total += len(trozo)
        if total > max_bytes:
            raise ValueError("entrada supera el máximo permitido")
        partes.append(trozo)
    return b"".join(partes)


def leer_texto_acotado(origen: Union[bytes, str, BinaryIO], max_bytes: int = MAX_TEXTO) -> str:
    """Lee texto UTF-8 con cota de bytes; rechaza UTF-8 inválido."""
    if isinstance(origen, str):
        if len(origen.encode("utf-8")) > max_bytes:
            raise ValueError("texto supera el máximo permitido")
        return origen
    datos = leer_bytes_acotados(origen, max_bytes)
    return datos.decode("utf-8")


def _profundidad_json(texto: str, max_profundidad: int) -> None:
    profundidad = 0
    en_cadena = False
    escape = False
    for caracter in texto:
        if en_cadena:
            if escape:
                escape = False
            elif caracter == "\\":
                escape = True
            elif caracter == '"':
                en_cadena = False
            continue
        if caracter == '"':
            en_cadena = True
        elif caracter in "[{":
            profundidad += 1
            if profundidad > max_profundidad:
                raise ValueError("JSON demasiado profundo")
        elif caracter in "]}":
            profundidad -= 1
            if profundidad < 0:
                raise ValueError("JSON mal formado")


def parsear_json_acotado(
    texto: Union[str, bytes],
    max_bytes: int = MAX_CUERPO_API,
    max_profundidad: int = MAX_PROFUNDIDAD_JSON,
) -> Any:
    """Parsea JSON con límite de bytes y profundidad; lanza ValueError si falla."""
    if isinstance(texto, bytes):
        if len(texto) > max_bytes:
            raise ValueError("JSON supera el máximo permitido")
        cadena = texto.decode("utf-8")
    elif isinstance(texto, str):
        if len(texto.encode("utf-8")) > max_bytes:
            raise ValueError("JSON supera el máximo permitido")
        cadena = texto
    else:
        raise TypeError("JSON esperado como str o bytes")
    _profundidad_json(cadena, max_profundidad)
    return json.loads(cadena)


def es_objeto_json(valor: Any) -> bool:
    return isinstance(valor, dict)


# ──────────────────────────────────────────────────────────────────────────
# 5. Extracción ZIP segura
# ──────────────────────────────────────────────────────────────────────────


def _entrada_zip_segura(info: zipfile.ZipInfo) -> bool:
    modo = info.external_attr >> 16
    return not (stat.S_IFMT(modo) == stat.S_IFLNK)


def extraer_zip_seguro(
    origen: Union[str, os.PathLike[str], bytes, bytearray],
    destino: Union[str, os.PathLike[str]],
    max_entradas: int = MAX_ENTRADAS_ZIP,
    max_bytes_total: int = MAX_BYTES_ZIP,
    max_bytes_entrada: int = MAX_BYTES_ENTRADA_ZIP,
) -> List[Path]:
    """Extrae un ZIP rechazando zip-slip, enlaces simbólicos y excesos de tamaño."""
    base = Path(destino).resolve()
    base.mkdir(parents=True, exist_ok=True)
    fuente: Any = io.BytesIO(bytes(origen)) if isinstance(origen, (bytes, bytearray)) else Path(origen)
    extraidos: List[Path] = []
    total_escrito = 0
    with zipfile.ZipFile(fuente) as zf:
        infos = zf.infolist()
        if len(infos) > max_entradas:
            raise ValueError("ZIP con demasiadas entradas")
        for info in infos:
            if info.is_dir():
                continue
            if not _entrada_zip_segura(info):
                raise ValueError("ZIP con enlace simbólico")
            if info.file_size > max_bytes_entrada:
                raise ValueError("entrada ZIP demasiado grande")
            ruta = resolver_ruta_entrada(base, info.filename)
            ruta.parent.mkdir(parents=True, exist_ok=True)
            escrito = 0
            try:
                with zf.open(info) as src, open(ruta, "wb") as dst:
                    while True:
                        trozo = src.read(MAX_ENTRADAS_LEIDAS)
                        if not trozo:
                            break
                        escrito += len(trozo)
                        total_escrito += len(trozo)
                        if escrito > max_bytes_entrada or total_escrito > max_bytes_total:
                            raise ValueError("ZIP supera los límites de descompresión")
                        dst.write(trozo)
            except Exception:
                try:
                    ruta.unlink(missing_ok=True)
                except OSError:
                    pass
                raise
            extraidos.append(ruta)
    return extraidos


# ──────────────────────────────────────────────────────────────────────────
# 6. Procesos sin shell
# ──────────────────────────────────────────────────────────────────────────


def lanzar_proceso_sin_shell(
    ejecutable: Union[str, os.PathLike[str]],
    argumentos: Sequence[Union[str, os.PathLike[str]]] = (),
    cwd: Optional[Union[str, os.PathLike[str]]] = None,
    timeout: Optional[float] = None,
    entorno: Optional[dict] = None,
    capturar: bool = True,
) -> subprocess.CompletedProcess:
    """Lanza un proceso con ``shell=False`` y argumentos separados."""
    argv = [os.fspath(ejecutable), *(os.fspath(a) for a in argumentos)]
    if not argv[0]:
        raise ValueError("ejecutable vacío")
    return subprocess.run(
        argv,
        cwd=os.fspath(cwd) if cwd is not None else None,
        env=entorno,
        timeout=timeout,
        shell=False,
        check=False,
        stdout=subprocess.PIPE if capturar else subprocess.DEVNULL,
        stderr=subprocess.PIPE if capturar else subprocess.DEVNULL,
    )


__all__ = [
    "LONGITUD_TOKEN_SESION",
    "MAX_CUERPO_API",
    "MAX_TEXTO",
    "MAX_URL",
    "MAX_RUTA_WEB",
    "MAX_PROFUNDIDAD_JSON",
    "MAX_ENTRADAS_ZIP",
    "MAX_BYTES_ZIP",
    "MAX_BYTES_ENTRADA_ZIP",
    "es_token_hex",
    "normalizar_token_sesion",
    "nuevo_token_sesion",
    "comparar_tiempo_constante",
    "credencial_coincide",
    "token_de_url",
    "resolver_ruta_entrada",
    "ruta_contenida",
    "es_ip_local_o_peligrosa",
    "url_http_valida",
    "url_par_permitida",
    "es_ruta_web_permitida",
    "recortar",
    "leer_bytes_acotados",
    "leer_texto_acotado",
    "parsear_json_acotado",
    "es_objeto_json",
    "extraer_zip_seguro",
    "lanzar_proceso_sin_shell",
]
