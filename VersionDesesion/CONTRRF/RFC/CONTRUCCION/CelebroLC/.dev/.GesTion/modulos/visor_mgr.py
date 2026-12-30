"""Módulo de Reconstrucción y Gestión del Visor 3D (.dev)
Gestiona la compilación con .NET 8 (dotnet build / run) de Visor3D.csproj,
verificación de artefactos de salida y comprobación de proyecto Godot.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .entorno import configurar_variables_entorno
from .rutas import (
    ESCENA_CANONICA_RES,
    ESCENA_CANONICA_UID,
    ESCENA_CANONICA_VISOR,
    GODOT_PROJECT_FILE,
    GODOT_PROY_DIR,
    LANZAR_BAT,
    REPO_ROOT,
    VISOR_BASE_DIR,
    VISOR_CSPROJ,
    VISOR_HERRAMIENTAS_DIR,
    VISOR_OUTPUT_DIR,
    VISOR_OUTPUT_DLL,
    VISOR_OUTPUT_EXE,
    localizar_dotnet,
)

#: Variables de entorno para Authenticode (la clave NUNCA vive en el repo):
#:   WOLD_SIGN_PFX      ruta del .pfx (fuera del arbol o secreto de CI)
#:   WOLD_SIGN_PASS     contrasena del .pfx
#:   WOLD_SIGN_URL      URL del editor (opcional)
ENV_SIGN_PFX = "WOLD_SIGN_PFX"
ENV_SIGN_PASS = "WOLD_SIGN_PASS"
ENV_SIGN_URL = "WOLD_SIGN_URL"


def localizar_signtool() -> Optional[Path]:
    """Devuelve signtool.exe del Windows SDK si existe; ``None`` si no.

    Herramienta de Microsoft incluida con el SDK (gratuita); no se descarga
    nada. No forma parte de .dev: solo se localiza.
    """
    candidatos: List[Path] = []
    kits = Path(r"C:\Program Files (x86)\Windows Kits\10\bin")
    if kits.is_dir():
        for carpeta in kits.iterdir():
            if carpeta.is_dir():
                candidatos.append(carpeta / "x64" / "signtool.exe")
                candidatos.append(carpeta / "x86" / "signtool.exe")
    en_path = shutil.which("signtool")
    if en_path:
        return Path(en_path)
    for candidato in candidatos:
        if candidato.is_file():
            return candidato
    return None


def firmar_authenticode(ruta: Path) -> Tuple[bool, str]:
    """Firma Authenticode un binario con el .pfx de las variables de entorno.

    Gratuita via Windows SDK (signtool). NO eleva la reputacion de
    SmartScreen por si sola: para eso hace falta una CA publica
    (SignPath OSS) o el envio a Microsoft. Devuelve (ok, mensaje).
    """
    ruta = Path(ruta)
    if not ruta.is_file():
        return False, f"No existe el binario a firmar: {ruta}"
    pfx = os.environ.get(ENV_SIGN_PFX, "")
    if not pfx:
        return False, (
            f"{ENV_SIGN_PFX} no definido: no se firma. "
            "Exporta la ruta del .pfx (fuera del repositorio) o configuralo como secreto de CI."
        )
    if not Path(pfx).is_file():
        return False, f"Certificado no encontrado: {pfx}"
    signtool = localizar_signtool()
    if signtool is None:
        return False, "signtool.exe no encontrado (instala Windows SDK o anadelo al PATH)"
    password = os.environ.get(ENV_SIGN_PASS, "")
    url = os.environ.get(ENV_SIGN_URL, "")
    cmd = [str(signtool), "sign", "/fd", "SHA256", "/f", str(pfx)]
    if password:
        cmd.extend(["/p", password])
    if url:
        cmd.extend(["/du", url])
    cmd.append(str(ruta))
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=120)
    except Exception as e:
        return False, f"Excepcion al ejecutar signtool: {e}"
    if res.returncode == 0:
        return True, f"Binario firmado (Authenticode SHA-256): {ruta}"
    detalle = (res.stdout or res.stderr or "").strip()
    return False, f"signtool devolvio {res.returncode}: {detalle[:400]}"


def comprobar_dotnet() -> Tuple[bool, str]:
    """Comprueba si dotnet está disponible (PATH o instalación habitual)."""
    exe = localizar_dotnet()
    if exe is None:
        return False, "dotnet no encontrado en PATH ni en ubicaciones habituales"
    try:
        # El pin de SDK vive en src/global.json (minimo 8.0, latestMajor).
        # Se consulta desde la raiz para no heredar pins de subdirectorios.
        res = subprocess.run(
            [str(exe), "--version"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0:
            return True, res.stdout.strip()
        return False, (res.stdout or res.stderr).strip() or f"dotnet devolvió código {res.returncode}"
    except Exception as e:
        return False, str(e)


def verificar_fijacion_escena() -> Dict[str, Any]:
    """Verifica que la escena principal res://WoldVirtual3DP2P.tscn permanezca fijada
    y sin acoplamiento a versiones o árboles anteriores.
    """
    existe = ESCENA_CANONICA_VISOR.is_file()
    uid_ok = False
    sin_acoplamiento_legado = True
    main_scene_ok = False
    detalles = []

    if existe:
        try:
            contenido = ESCENA_CANONICA_VISOR.read_text(encoding="utf-8")
            if ESCENA_CANONICA_UID in contenido:
                uid_ok = True
            else:
                detalles.append(f"UID canónico {ESCENA_CANONICA_UID} no encontrado en la escena")

            # Verificar que no contenga referencias a carpetas de versiones de sesión archivadas
            marcadores_legados = [
                "actualizacion_",
                "VersionDesesion/SistemaPrincipal/PRY/Archivo",
                "LCDMWoldVirtualP2P3Dv2.8",
            ]
            for m in marcadores_legados:
                if m in contenido:
                    sin_acoplamiento_legado = False
                    detalles.append(f"Detectado marcador de versión anterior: '{m}'")
        except Exception as ex:
            detalles.append(f"Error al leer la escena: {ex}")
    else:
        detalles.append(f"No existe el archivo de escena: {ESCENA_CANONICA_VISOR}")

    if GODOT_PROJECT_FILE.is_file():
        try:
            proj_text = GODOT_PROJECT_FILE.read_text(encoding="utf-8")
            if (f'run/main_scene="{ESCENA_CANONICA_UID}"' in proj_text or
                f'run/main_scene="{ESCENA_CANONICA_RES}"' in proj_text):
                main_scene_ok = True
            else:
                detalles.append("project.godot no apunta a res://WoldVirtual3DP2P.tscn ni a su UID")
        except Exception as ex:
            detalles.append(f"Error al leer project.godot: {ex}")
    else:
        detalles.append("project.godot no existe")

    fijada = existe and uid_ok and sin_acoplamiento_legado and main_scene_ok
    return {
        "fijada": fijada,
        "ruta_escena": str(ESCENA_CANONICA_VISOR),
        "res_path": ESCENA_CANONICA_RES,
        "uid": ESCENA_CANONICA_UID,
        "existe": existe,
        "uid_ok": uid_ok,
        "sin_acoplamiento_legado": sin_acoplamiento_legado,
        "main_scene_ok": main_scene_ok,
        "detalles": detalles,
    }


def estado_visor() -> Dict[str, Any]:
    """Devuelve un informe del estado del proyecto Visor3D."""
    dotnet_ok, version_dotnet = comprobar_dotnet()

    dlls = tuple(path for path in VISOR_OUTPUT_DIR.glob("DAOLCDMWoldVirtualP2P3Dv*.dll") if path.is_file())
    dll = max(dlls, key=lambda path: path.stat().st_mtime) if dlls else None
    dll_existe = dll is not None
    dll_mod_time = None
    if dll_existe:
        try:
            dll_mod_time = time.ctime(dll.stat().st_mtime)
        except Exception:
            pass

    return {
        "dotnet_disponible": dotnet_ok,
        "dotnet_version": version_dotnet,
        "csproj_existe": VISOR_CSPROJ.is_file(),
        "ruta_csproj": str(VISOR_CSPROJ),
        "dll_compilada": dll_existe,
        "ruta_dll": str(dll or VISOR_OUTPUT_DLL),
        "dll_fecha_mod": dll_mod_time,
        "godot_proy_existe": GODOT_PROJECT_FILE.is_file(),
        "ruta_godot_proy": str(GODOT_PROY_DIR),
        "escena_fijada": verificar_fijacion_escena(),
        "lanzar_bat_existe": LANZAR_BAT.is_file(),
    }


def reconstruir_visor(
    configuracion: str = "Debug",
    limpiar: bool = False,
    publicar_single_file: bool = False,
    firmar: bool = False,
) -> Tuple[bool, str]:
    """Reconstruye el Visor3D ejecutando dotnet build con configuración canónica.

    Garantiza que DOTNET_CLI_TELEMETRY_OPTOUT=1 esté activo para evitar fallos de
    acceso al registro en Windows, y compila Visor3D.csproj sin abandonar el workspace.
    Con ``firmar=True`` aplica Authenticode sobre el binario de salida
    (requiere WOLD_SIGN_PFX; ver firmar_authenticode).
    """
    configurar_variables_entorno()

    if not VISOR_CSPROJ.is_file():
        return False, f"No se encontró el archivo de proyecto: {VISOR_CSPROJ}"

    dotnet_ok, version = comprobar_dotnet()
    if not dotnet_ok:
        return False, f"El compilador dotnet no está disponible: {version}"

    dotnet_exe = str(localizar_dotnet())

    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env["DOTNET_SKIP_FIRST_TIME_EXPERIENCE"] = "1"

    t0 = time.time()

    if limpiar:
        print("[Visor3D] Limpiando compilación previa...")
        cmd_clean = [dotnet_exe, "clean", str(VISOR_CSPROJ), "-c", configuracion]
        subprocess.run(cmd_clean, cwd=str(VISOR_HERRAMIENTAS_DIR), env=env, capture_output=True)

    if publicar_single_file:
        print(f"[Visor3D] Publicando ejecutable único standalone (-c {configuracion})...")
        cmd = [
            dotnet_exe,
            "publish",
            str(VISOR_CSPROJ),
            "-c", configuracion,
            "-r", "win-x64",
            "--self-contained", "true",
            "/p:PublishSingleFile=true",
            "/p:SkipGodotAssets=true",
        ]
    else:
        print(f"[Visor3D] Compilando ensamblado del visor (-c {configuracion})...")
        cmd = [
            dotnet_exe,
            "build",
            str(VISOR_CSPROJ),
            "-c", configuracion,
            "/p:SkipGodotAssets=true",
        ]

    try:
        res = subprocess.run(
            cmd,
            cwd=str(VISOR_HERRAMIENTAS_DIR),
            env=env,
            capture_output=True,
            text=True,
        )
        elapsed = time.time() - t0

        if res.returncode == 0:
            msg = (
                f"Compilación exitosa en {elapsed:.2f}s.\n"
                f"Ensamblado generado: {VISOR_OUTPUT_DLL}\n"
            )
            if firmar:
                objetivo = VISOR_OUTPUT_EXE if VISOR_OUTPUT_EXE.is_file() else VISOR_OUTPUT_DLL
                ok_f, msg_f = firmar_authenticode(objetivo)
                msg += f"[firma] {msg_f}\n"
                if not ok_f:
                    return False, msg
            return True, msg
        else:
            errores = [line for line in res.stdout.splitlines() if "error" in line.lower() or "fail" in line.lower()]
            err_msg = "\n".join(errores[:10]) if errores else res.stderr
            return False, f"Fallo en la compilación (código {res.returncode}):\n{err_msg}"
    except Exception as e:
        return False, f"Excepción al ejecutar dotnet build: {e}"


def lanzar_visor(args: Optional[List[str]] = None) -> int:
    """Lanza el Visor3D con dotnet run pasando los argumentos recibidos."""
    configurar_variables_entorno()

    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"

    dotnet_exe = localizar_dotnet()
    if dotnet_exe is None:
        print("[Visor3D] dotnet no encontrado en PATH ni en ubicaciones habituales.")
        return 1

    cmd = [str(dotnet_exe), "run", "--project", str(VISOR_CSPROJ), "-c", "Debug", "--"]
    if args:
        cmd.extend(args)

    print(f"[Visor3D] Ejecutando: {' '.join(cmd)}")
    res = subprocess.run(cmd, cwd=str(VISOR_HERRAMIENTAS_DIR), env=env)
    return res.returncode
