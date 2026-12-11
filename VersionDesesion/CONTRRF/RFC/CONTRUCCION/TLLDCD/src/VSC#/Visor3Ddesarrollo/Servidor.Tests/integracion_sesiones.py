#!/usr/bin/env python3
"""Integración HTTP del registro de sesiones P2P (endurecido).

Arranca el servidor compilado y comprueba:
  - alta sin nonce → 400
  - alta con desafío de un solo uso → 201 + secreto de sesión
  - latido/baja sin secreto → 403; con secreto → 204
  - IDs opacos; la unión por ID funciona y la baja no afecta a la otra sesión

Uso (desde la raíz del repo):
    python Servidor.Tests/integracion_sesiones.py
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
from contextlib import contextmanager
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


def _pedir(url: str, metodo: str = "GET", cuerpo: dict | None = None,
           cabeceras: dict[str, str] | None = None):
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    peticion = urllib.request.Request(url, data=datos, method=metodo)
    if datos is not None:
        peticion.add_header("content-type", "application/json")
    for clave, valor in (cabeceras or {}).items():
        peticion.add_header(clave, valor)
    try:
        with urllib.request.urlopen(peticion, timeout=5) as respuesta:
            crudo = respuesta.read()
            return respuesta.status, (json.loads(crudo) if crudo else None)
    except urllib.error.HTTPError as error:
        crudo = error.read()
        return error.code, (json.loads(crudo) if crudo else None)


@contextmanager
def _temporal():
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

            def alta(peer: str, isla: int, url: str) -> str:
                estado, desafio = _pedir(
                    base + "/api/sesiones/desafio", "POST", {"peer_id": peer})
                assert estado == 200 and desafio.get("nonce"), desafio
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
                        "nonce": desafio["nonce"],
                    },
                )
                assert estado == 201, f"alta {peer}: {estado} {cuerpo}"
                assert cuerpo.get("secreto"), f"alta {peer} sin secreto: {cuerpo}"
                return cuerpo["secreto"]

            # Sin nonce no se registra nada.
            estado, _ = _pedir(
                base + "/api/sesiones",
                "POST",
                {
                    "peer_id": "wvp-sin-nonce", "alias": "x", "isla": 0,
                    "region": "LAN", "url": "https://x.trycloudflare.com",
                    "invitacion": "t", "max_peers": 0, "conexiones": 0, "epoch": 1,
                },
            )
            assert estado == 400, f"alta sin nonce debía ser 400, fue {estado}"

            secreto_a = alta("wvp-aaa", 1, "https://aaa.trycloudflare.com")
            secreto_b = alta("wvp-bbb", 2, "https://bbb.serveo.net")

            estado, lista = _pedir(base + "/api/sesiones")
            assert estado == 200 and lista["total"] == 2, lista

            ids = {item["peerId"]: item["id"] for item in lista["items"]}
            for identificador in ids.values():
                assert len(identificador) == 14 and identificador.startswith("s-"), identificador

            estado, union_a = _pedir(base + f"/api/sesiones/{ids['wvp-aaa']}/union")
            estado_b, union_b = _pedir(base + f"/api/sesiones/{ids['wvp-bbb']}/union")
            assert estado == 200 and union_a["url"] == "https://aaa.trycloudflare.com", (
                estado, union_a)
            assert estado_b == 200 and union_b["url"] == "https://bbb.serveo.net", (
                estado_b, union_b)

            # Latido sin secreto / con secreto.
            estado, _ = _pedir(base + f"/api/sesiones/{ids['wvp-aaa']}/latido", "POST")
            assert estado == 403, f"latido sin secreto debía ser 403, fue {estado}"
            estado, _ = _pedir(
                base + f"/api/sesiones/{ids['wvp-aaa']}/latido",
                "POST",
                None,
                {"X-Sesion-Secreto": secreto_a},
            )
            assert estado == 204, f"latido con secreto debía ser 204, fue {estado}"

            # Baja con secreto de la sesión correcta.
            estado, _ = _pedir(
                base + f"/api/sesiones/{ids['wvp-aaa']}",
                "DELETE",
                None,
                {"X-Sesion-Secreto": secreto_b},
            )
            assert estado == 404, f"baja con secreto ajeno debía ser 404, fue {estado}"
            estado, _ = _pedir(
                base + f"/api/sesiones/{ids['wvp-aaa']}",
                "DELETE",
                None,
                {"X-Sesion-Secreto": secreto_a},
            )
            assert estado == 204, f"baja con secreto propio debía ser 204, fue {estado}"

            estado, lista = _pedir(base + "/api/sesiones")
            assert estado == 200 and lista["total"] == 1, lista
            assert lista["items"][0]["peerId"] == "wvp-bbb", lista

            estado, _ = _pedir(base + f"/api/sesiones/{ids['wvp-aaa']}/union")
            assert estado == 404, estado

            print(
                "[OK] Nonce obligatorio, IDs opacos, secreto de sesión para latido/baja, "
                "unión por ID y baja independiente verificados."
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
