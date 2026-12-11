#!/usr/bin/env python3
"""Integración HTTP del registro de sesiones P2P.

Arranca el servidor compilado, registra dos visores con URLs distintas,
comprueba que la lista los ve a ambos y que retirar uno no afecta al otro.
No usa pytest: es una prueba manual reproducible para el cierre del día.

Uso (desde la raíz del repo):
    python Servidor.Tests/integracion_sesiones.py
    python Servidor.Tests/integracion_sesiones.py --dll <ruta.dll> --puerto 8796
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

CONTRUCCION = next(
    padre
    for padre in Path(__file__).resolve().parents
    if (padre / ".dev" / "gestor_entorno.py").is_file()
)
DLL_POR_DEFECTO = (
    CONTRUCCION
    / ".dev"
    / "build"
    / "artifacts"
    / "bin"
    / "WoldVirtual.Servidor"
    / "debug"
    / "WoldVirtualP2P3D.Servidor.dll"
)


def _pedir(url: str, metodo: str = "GET", cuerpo: dict | None = None):
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    peticion = urllib.request.Request(url, data=datos, method=metodo)
    if datos is not None:
        peticion.add_header("content-type", "application/json")
    try:
        with urllib.request.urlopen(peticion, timeout=5) as respuesta:
            crudo = respuesta.read()
            return respuesta.status, (json.loads(crudo) if crudo else None)
    except urllib.error.HTTPError as error:
        crudo = error.read()
        return error.code, (json.loads(crudo) if crudo else None)


from contextlib import contextmanager


@contextmanager
def _temporal():
    """Directorio de trabajo dentro de .dev/build (sin tempfile: chmod falla)."""
    ruta = CONTRUCCION / ".dev" / "build" / "runtime" / "it-sesiones"
    shutil.rmtree(ruta, ignore_errors=True)
    ruta.mkdir(parents=True, exist_ok=True)
    try:
        yield ruta
    finally:
        shutil.rmtree(ruta, ignore_errors=True)


def _esperar_salud(base: str, intentos: int = 40) -> bool:
    for _ in range(intentos):
        try:
            estado, cuerpo = _pedir(base + "/api/health")
            if estado == 200 and cuerpo and cuerpo.get("ok"):
                return True
        except Exception:
            pass
        time.sleep(0.25)
    return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dll", default=str(DLL_POR_DEFECTO))
    parser.add_argument("--puerto", type=int, default=8796)
    args = parser.parse_args()

    dll = Path(args.dll)
    if not dll.is_file():
        print(f"[ERROR] No existe el servidor compilado: {dll}", file=sys.stderr)
        print("        Compílalo con: python .dev/gestor_entorno.py compilar servidor")
        return 2

    with _temporal() as temporal:
        entorno = dict(os.environ)
        entorno.update(
            {
                "WVP_PORT": str(args.puerto),
                "WVP_DISABLE_TUNNEL": "1",
                "WVP_DATA_DIR": str(Path(temporal) / "data"),
                "WVP_IPC_DIR": str(Path(temporal) / "ipc"),
            }
        )
        servidor = subprocess.Popen(
            ["dotnet", str(dll)],
            env=entorno,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        base = f"http://127.0.0.1:{args.puerto}"
        try:
            if not _esperar_salud(base):
                print("[ERROR] El servidor no respondió /api/health", file=sys.stderr)
                return 1

            def alta(peer: str, isla: int, url: str) -> None:
                estado, cuerpo = _pedir(
                    base + "/api/sesiones",
                    "POST",
                    {
                        "peer_id": peer,
                        "alias": peer,
                        "isla": isla,
                        "region": "LAN",
                        "url": url,
                        "invitacion": f"tok-{peer}",
                        "max_peers": 0,
                        "conexiones": 0,
                        "epoch": 1,
                    },
                )
                if estado != 201:
                    raise AssertionError(f"alta {peer}: {estado} {cuerpo}")

            alta("wvp-aaa", 1, "https://aaa.trycloudflare.com")
            alta("wvp-bbb", 2, "https://bbb.serveo.net")

            estado, lista = _pedir(base + "/api/sesiones")
            assert estado == 200 and lista["total"] == 2, lista

            ids = {item["peerId"]: item["id"] for item in lista["items"]}
            estado, union_a = _pedir(base + f"/api/sesiones/{ids['wvp-aaa']}/union")
            estado_b, union_b = _pedir(base + f"/api/sesiones/{ids['wvp-bbb']}/union")
            assert estado == 200 and union_a["url"] == "https://aaa.trycloudflare.com", (
                estado, union_a
            )
            assert estado_b == 200 and union_b["url"] == "https://bbb.serveo.net", (
                estado_b, union_b
            )

            estado, _ = _pedir(base + f"/api/sesiones/{ids['wvp-aaa']}", "DELETE")
            assert estado == 204, estado

            estado, lista = _pedir(base + "/api/sesiones")
            assert estado == 200 and lista["total"] == 1, lista
            assert lista["items"][0]["peerId"] == "wvp-bbb", lista

            estado, _ = _pedir(base + f"/api/sesiones/{ids['wvp-aaa']}/union")
            assert estado == 404, estado

            print(
                "[OK] Dos sesiones registradas, lista con ambas, unión por sesión, "
                "baja independiente y la restante sigue viva."
            )
            return 0
        except AssertionError as error:
            print(f"[FALLO] {error}", file=sys.stderr)
            return 1
        finally:
            servidor.terminate()
            try:
                servidor.wait(timeout=5)
            except subprocess.TimeoutExpired:
                servidor.kill()


if __name__ == "__main__":
    raise SystemExit(main())
