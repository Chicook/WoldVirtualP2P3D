#!/usr/bin/env python3
"""Verificacion end-to-end del servidor C# unificado (VSC#/servidor).

Levanta el dll compilado con directorios temporales y dobles de prueba
(stub TCP NDJSON de LucIA y stub HTTP de la blockchain oficial) para
comprobar que TODOS los modulos responden cableados de verdad:

  HTTP: health, raiz, red, cadena local, sesiones P2P, DAO, tunel,
        LucIA Python (ping/consultar/SSE), blockchain oficial Python
        (estado/proxy con lista blanca), PSNRL efimero (estado/activar/cerrar
        con informe .md + bloque respaldo_local), orquestador mainLCSTM
        (estado/capacidades/detectar/comando 403) y relay de chat C#.
  IPC:  peticiones por archivo (requests/*.req -> responses/*.res).

Uso:
  dotnet build -nologo -v q           # en VSC#/servidor
  python -B pruebas/verificar_servidor.py [--dll RUTA] [--conservar]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SERVIDOR_DIR = AQUI.parent
SRC = SERVIDOR_DIR.parents[1]
DLL_REL = "bin/Debug/net8.0/WoldVirtualP2P3D.ServidorUnificado.dll"

RESULTADOS = []


def check(nombre: str, condicion: bool, detalle: object = "") -> bool:
    RESULTADOS.append((nombre, bool(condicion), str(detalle)))
    marca = "OK   " if condicion else "FALLO"
    extra = f" :: {detalle}" if (detalle and not condicion) else ""
    print(f"[{marca}] {nombre}{extra}")
    return bool(condicion)


def puerto_libre() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def http(base: str, metodo: str, ruta: str, cuerpo: object | None = None,
         headers: dict[str, str] | None = None, timeout: float = 40.0):
    datos = None
    cabeceras = dict(headers or {})
    if cuerpo is not None:
        datos = json.dumps(cuerpo).encode("utf-8")
        cabeceras.setdefault("Content-Type", "application/json")
    peticion = urllib.request.Request(base + ruta, data=datos, headers=cabeceras, method=metodo)
    try:
        with urllib.request.urlopen(peticion, timeout=timeout) as respuesta:
            return respuesta.status, respuesta.read(), dict(respuesta.headers)
    except urllib.error.HTTPError as error:
        return error.code, error.read(), dict(error.headers or {})


def como_json(datos: bytes):
    try:
        return json.loads(datos.decode("utf-8"))
    except Exception:
        return {}


# --------------------------------------------------------------- stub LucIA

class StubLucia(threading.Thread):
    """Doble del puente TCP NDJSON de servidor_lucia.py."""

    def __init__(self, puerto: int):
        super().__init__(daemon=True)
        self.puerto = puerto
        self.parar = threading.Event()
        self.consultas: list[str] = []
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", puerto))
        self.sock.listen(16)
        self.sock.settimeout(0.3)

    def run(self) -> None:
        while not self.parar.is_set():
            try:
                conexion, _ = self.sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._atender, args=(conexion,), daemon=True).start()

    def _enviar(self, conexion: socket.socket, mensaje: dict) -> None:
        conexion.sendall((json.dumps(mensaje, ensure_ascii=False) + "\n").encode("utf-8"))

    def _atender(self, conexion: socket.socket) -> None:
        try:
            conexion.settimeout(10)
            self._enviar(conexion, {"tipo": "hola", "protocolo": 1, "modelo": "stub-verificacion"})
            lector = conexion.makefile("rb")
            while not self.parar.is_set():
                linea = lector.readline()
                if not linea:
                    break
                try:
                    mensaje = json.loads(linea.decode("utf-8"))
                except Exception:
                    continue
                tipo = mensaje.get("tipo")
                if tipo == "ping":
                    self._enviar(conexion, {"tipo": "pong", "modelo": "stub-verificacion"})
                elif tipo == "consulta":
                    texto = str(mensaje.get("texto", ""))
                    self.consultas.append(texto)
                    self._enviar(conexion, {"tipo": "pensando", "texto": "procesando"})
                    self._enviar(conexion, {"tipo": "progreso", "paso": 1})
                    self._enviar(conexion, {"tipo": "fin", "texto": f"stub: {texto}",
                                            "modelo": "stub-verificacion"})
                    break
        except OSError:
            pass
        finally:
            try:
                conexion.close()
            except OSError:
                pass

    def cerrar(self) -> None:
        self.parar.set()
        try:
            self.sock.close()
        except OSError:
            pass


# ------------------------------------------------------- stub blockchain oficial

class StubOficial(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, puerto: int):
        super().__init__(("127.0.0.1", puerto), ManejadorOficial)
        self.recibidas: list[tuple[str, str, str]] = []


class ManejadorOficial(BaseHTTPRequestHandler):
    server: StubOficial

    def log_message(self, formato, *args):  # silencio
        return

    def _responder(self, estado: int, objeto: object) -> None:
        datos = json.dumps(objeto, ensure_ascii=False).encode("utf-8")
        self.send_response(estado)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    def do_GET(self):
        self.server.recibidas.append(("GET", self.path, ""))
        if self.path == "/status":
            self._responder(200, {"servidor": "stub-oficial", "total_bloques": 3,
                                  "cadena_valida": True, "ultimo_bloque": "abc123"})
        elif self.path == "/blocks":
            self._responder(200, {"bloques": [{"index": 0, "hash": "genesis"}]})
        elif self.path == "/transform":
            self._responder(200, {"ok": True, "transformado": True})
        else:
            self._responder(404, {"error": "ruta stub desconocida"})

    def do_POST(self):
        largo = int(self.headers.get("Content-Length") or 0)
        crudo = self.rfile.read(largo).decode("utf-8", "replace") if largo else ""
        self.server.recibidas.append(("POST", self.path, crudo))
        try:
            cuerpo = json.loads(crudo) if crudo else {}
        except Exception:
            cuerpo = {"crudo": crudo}
        if self.path == "/transaction":
            self._responder(200, {"ok": True, "recibido": cuerpo})
        elif self.path == "/learn":
            self._responder(200, {"ok": True, "aprendido": True, "bytes": len(crudo)})
        else:
            self._responder(200, {"ok": True, "stub": True})


# --------------------------------------------------------------------- IPC

def llamar_ipc(ipc_dir: Path, req_id: str, metodo: str, ruta: str, cuerpo: dict | None = None,
               timeout: float = 15.0):
    peticiones = ipc_dir / "requests"
    respuestas = ipc_dir / "responses"
    archivo = peticiones / f"{req_id}.req"
    temporal = peticiones / f"{req_id}.req.tmp"
    temporal.write_text(json.dumps({"id": req_id, "method": metodo, "path": ruta, "body": cuerpo or {}}),
                        encoding="utf-8")
    os.replace(temporal, archivo)
    respuesta = respuestas / f"{req_id}.res"
    limite = time.time() + timeout
    while time.time() < limite:
        if respuesta.is_file():
            try:
                datos = json.loads(respuesta.read_text(encoding="utf-8"))
                return datos, archivo.exists()
            except Exception:
                pass
        time.sleep(0.05)
    raise TimeoutError(f"IPC {req_id} sin respuesta ({ruta})")


# ----------------------------------------------------------------- principal

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Verificacion end-to-end del servidor unificado.")
    parser.add_argument("--dll", default="")
    parser.add_argument("--conservar", action="store_true", help="No borrar el directorio temporal.")
    args = parser.parse_args(argv)

    dll = Path(args.dll).resolve() if args.dll else (SERVIDOR_DIR / DLL_REL)
    if not dll.is_file():
        print(f"No existe el dll {dll}. Ejecuta antes: dotnet build -nologo -v q")
        return 2
    version_esperada = json.loads((SRC / "VERSION.json").read_text(encoding="utf-8"))["version"]

    temporal = Path(tempfile.mkdtemp(prefix="wvp_servidor_verif_")).resolve()
    datos_dir = temporal / "data"
    ipc_dir = temporal / "ipc"
    psnrl_dir = temporal / "psnrl"
    informes_dir = temporal / "informes_psnrl"
    sesiones_file = temporal / "sesiones.json"
    for carpeta in (datos_dir, psnrl_dir, informes_dir):
        carpeta.mkdir(parents=True, exist_ok=True)
    (psnrl_dir / "memoria_sesion.json").write_text(json.dumps({
        "turnos": [
            {"tono": "curioso", "valencia": 0.65, "prompt": "que es WoldVirtual3DP2P3D"},
            {"tono": "curioso", "valencia": 0.4, "prompt": "cablea el servidor"},
        ]
    }, ensure_ascii=False), encoding="utf-8")
    (psnrl_dir / "refuerzo.json").write_text(
        json.dumps({"etiqueta": "verif", "neuronas": 50, "deriva": 0.0125}), encoding="utf-8")
    (psnrl_dir / "pesos.bin").write_bytes(bytes(range(32)))

    puerto = puerto_libre()
    puerto_lucia = puerto_libre()
    puerto_oficial = puerto_libre()
    puerto_chat = puerto_libre()
    base = f"http://127.0.0.1:{puerto}"

    stub_lucia = StubLucia(puerto_lucia)
    stub_lucia.start()
    stub_oficial = StubOficial(puerto_oficial)
    threading.Thread(target=stub_oficial.serve_forever, daemon=True).start()

    entorno = {k: v for k, v in os.environ.items() if not k.upper().startswith("WVP_")}
    entorno.update({
        "WVP_PORT": str(puerto),
        "WVP_DATA_DIR": str(datos_dir),
        "WVP_IPC_DIR": str(ipc_dir),
        "WVP_PSNRL_DIR": str(psnrl_dir),
        "WVP_PSNRL_INFORMES_DIR": str(informes_dir),
        "WVP_SESIONES_FILE": str(sesiones_file),
        "WVP_LUCIA_PUERTO": str(puerto_lucia),
        "WVP_OFICIAL_PUERTO": str(puerto_oficial),
        "WVP_LUCIA_AUTOSTART": "0",
        "WVP_OFICIAL_AUTOSTART": "0",
        "WVP_DISABLE_TUNNEL": "1",
        "WVP_PYTHON": sys.executable,
        "WVP_SRC_DIR": str(SRC),
        "WVP_ORQUESTADOR_SONDEO_SEG": "25",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONIOENCODING": "utf-8",
    })

    log_ruta = temporal / "servidor.log"
    log_archivo = log_ruta.open("w", encoding="utf-8", errors="replace")
    proceso = subprocess.Popen(["dotnet", str(dll)], cwd=str(SERVIDOR_DIR), env=entorno,
                               stdout=log_archivo, stderr=subprocess.STDOUT)
    fallos_previos = 0

    try:
        listo = False
        limite = time.time() + 40
        while time.time() < limite:
            if proceso.poll() is not None:
                break
            try:
                with urllib.request.urlopen(base + "/", timeout=2) as r:
                    if r.status == 200:
                        listo = True
                        break
            except Exception:
                time.sleep(0.25)
        check("servidor HTTP arriba", listo, f"rc={proceso.poll()}")

        if listo:
            # ---------------------------------------------------------- raiz
            st, cuerpo, _ = http(base, "GET", "/")
            j = como_json(cuerpo)
            check("GET / 200", st == 200, st)
            check("GET / producto", j.get("producto") == "WoldVirtualP2P3D", j.get("producto"))
            check("GET / version de VERSION.json", str(j.get("version", "")).startswith(version_esperada), j.get("version"))
            modulos = j.get("modulos") or []
            for esperado in ("lucia-python", "blockchain-oficial-python", "psnrl-efimero",
                             "orquestador-lucia", "puente-archivos-ipc", "red-config", "chat-relay"):
                check(f"GET / modulos contiene {esperado}", esperado in modulos, modulos)
            puertos = j.get("puertos") or {}
            check("GET / puertos.servidor", puertos.get("servidor") == puerto, puertos.get("servidor"))
            check("GET / puertos.lucia", puertos.get("lucia") == puerto_lucia, puertos.get("lucia"))
            check("GET / puertos.blockchain_oficial", puertos.get("blockchain_oficial") == puerto_oficial, puertos.get("blockchain_oficial"))

            # --------------------------------------------------------- health
            st, cuerpo, _ = http(base, "GET", "/api/health")
            j = como_json(cuerpo)
            check("GET /api/health 200", st == 200, st)
            check("health ok", j.get("ok") is True, j)
            check("health version", str(j.get("version", "")).startswith(version_esperada), j.get("version"))
            check("health blockchain", isinstance(j.get("blockchain"), dict), j.get("blockchain"))
            check("health dao.miembros", (j.get("dao") or {}).get("miembros", 0) >= 1, j.get("dao"))
            check("health tunel desactivado", (j.get("tunel") or {}).get("activo") is False, j.get("tunel"))
            check("health sesiones.vivas", (j.get("sesiones") or {}).get("vivas") == 0, j.get("sesiones"))
            check("health lucia.puerto", (j.get("lucia") or {}).get("puerto") == puerto_lucia, j.get("lucia"))
            check("health blockchain_oficial.puerto",
                  (j.get("blockchain_oficial") or {}).get("puerto") == puerto_oficial, j.get("blockchain_oficial"))
            check("health psnrl", isinstance(j.get("psnrl"), dict), j.get("psnrl"))
            check("health orquestador", isinstance(j.get("orquestador"), dict), j.get("orquestador"))
            check("health red", isinstance(j.get("red"), dict), j.get("red"))
            check("health chat", (j.get("chat") or {}).get("activo") is False, j.get("chat"))
            ipc_h = j.get("ipc") or {}
            check("health ipc.activo", ipc_h.get("activo") is True, ipc_h)
            check("health ipc.raiz", os.path.normcase(os.path.abspath(ipc_h.get("raiz", ""))) ==
                  os.path.normcase(str(ipc_dir)), ipc_h.get("raiz"))

            # ------------------------------------------------------------ red
            st, cuerpo, _ = http(base, "GET", "/api/red/puertos")
            j = como_json(cuerpo)
            check("GET /api/red/puertos 200", st == 200, st)
            check("red servidor_unificado", j.get("servidor_unificado") == puerto, j.get("servidor_unificado"))
            check("red lucia_puente", j.get("lucia_puente") == puerto_lucia, j.get("lucia_puente"))
            check("red blockchain_oficial", j.get("blockchain_oficial") == puerto_oficial, j.get("blockchain_oficial"))
            check("red motor_ws", j.get("motor_ws") == 8911, j.get("motor_ws"))
            check("red comunidad_lucia", j.get("comunidad_lucia") == 9876, j.get("comunidad_lucia"))

            # ------------------------------------------------- cadena local C#
            st, cuerpo, _ = http(base, "GET", "/api/blockchain/blocks")
            bloques_iniciales = como_json(cuerpo)
            check("GET /api/blockchain/blocks 200", st == 200 and isinstance(bloques_iniciales, list), st)
            st, cuerpo, _ = http(base, "POST", "/api/blockchain/mine", {"data": "verif-local-1"})
            j = como_json(cuerpo)
            check("POST /api/blockchain/mine 200", st == 200, st)
            check("mine data", j.get("data") == "verif-local-1", j.get("data"))
            check("mine hash", bool(j.get("hash")), j.get("hash"))
            st, _, _ = http(base, "POST", "/api/blockchain/mine", {"data": ""})
            check("POST mine data vacia 400", st == 400, st)

            # ----------------------------------------------------- LucIA TCP
            st, cuerpo, _ = http(base, "POST", "/api/lucia/ping", {})
            j = como_json(cuerpo)
            check("POST /api/lucia/ping 200", st == 200, st)
            check("ping ok", j.get("ok") is True, j)
            check("ping modelo stub", j.get("modelo") == "stub-verificacion", j.get("modelo"))
            check("ping protocolo", j.get("protocolo") == 1, j.get("protocolo"))
            st, cuerpo, _ = http(base, "GET", "/api/lucia/estado")
            j = como_json(cuerpo)
            check("GET /api/lucia/estado escuchando", st == 200 and j.get("escuchando") is True, j)
            st, cuerpo, _ = http(base, "POST", "/api/lucia/consultar", {"texto": "hola lucia", "timeoutSeg": 5})
            j = como_json(cuerpo)
            check("POST /api/lucia/consultar 200", st == 200, st)
            check("consultar ok", j.get("ok") is True, j)
            check("consultar texto", j.get("texto") == "stub: hola lucia", j.get("texto"))
            check("consultar eventos", (j.get("eventos") or 0) >= 3, j.get("eventos"))
            check("consultar tipos", "pensando" in (j.get("tipos") or []) and "fin" in (j.get("tipos") or []), j.get("tipos"))
            st, _, _ = http(base, "POST", "/api/lucia/consultar", {"texto": "   "})
            check("POST consultar texto vacio 400", st == 400, st)
            try:
                with urllib.request.urlopen(base + "/api/lucia/stream?texto=" +
                                            urllib.parse.quote("flujo sse") + "&timeoutSeg=5", timeout=10) as r:
                    sse = r.read().decode("utf-8")
                    sse_tipo = r.headers.get("Content-Type", "")
                check("GET /api/lucia/stream content-type", "text/event-stream" in sse_tipo, sse_tipo)
                check("stream event pensando", "event: pensando" in sse, sse[:200])
                check("stream event fin", "event: fin" in sse, sse[:300])
                check("stream event cierre", "event: cierre" in sse and '"ok":true' in sse, sse[-200:])
            except Exception as error:
                check("GET /api/lucia/stream", False, error)
            check("stub lucia recibio consultas", len(stub_lucia.consultas) >= 2, stub_lucia.consultas)

            # --------------------------------------- blockchain oficial Python
            st, cuerpo, _ = http(base, "POST", "/api/oficial/iniciar", {})
            j = como_json(cuerpo)
            check("POST /api/oficial/iniciar adopta stub", st == 200 and j.get("ok") is True and j.get("adoptado") is True, j)
            st, cuerpo, _ = http(base, "GET", "/api/oficial/estado")
            j = como_json(cuerpo)
            check("GET /api/oficial/estado en_linea", st == 200 and j.get("en_linea") is True, j)
            check("oficial total_bloques", j.get("total_bloques") == 3, j.get("total_bloques"))
            check("oficial cadena_valida", j.get("cadena_valida") is True, j.get("cadena_valida"))
            check("oficial ultimo_bloque", j.get("ultimo_bloque") == "abc123", j.get("ultimo_bloque"))
            check("oficial gestionado false (adoptado)", j.get("gestionado") is False, j.get("gestionado"))
            st, cuerpo, _ = http(base, "GET", "/api/oficial/blocks")
            j = como_json(cuerpo)
            check("proxy GET /api/oficial/blocks 200", st == 200 and isinstance(j.get("bloques"), list), (st, j))
            st, cuerpo, _ = http(base, "GET", "/api/oficial/status")
            j = como_json(cuerpo)
            check("proxy GET /api/oficial/status", st == 200 and j.get("total_bloques") == 3, (st, j))
            st, cuerpo, _ = http(base, "POST", "/api/oficial/transaction", {"monto": 7, "nota": "verif"})
            j = como_json(cuerpo)
            check("proxy POST /api/oficial/transaction", st == 200 and (j.get("recibido") or {}).get("monto") == 7, (st, j))
            st, cuerpo, _ = http(base, "GET", "/api/oficial/learn")
            check("proxy rechaza GET no permitido 404", st == 404, (st, como_json(cuerpo)))
            st, cuerpo, _ = http(base, "POST", "/api/oficial/transaction", {"relleno": "x" * 70000})
            check("proxy cuerpo > 64 KiB 413", st == 413, st)
            check("stub oficial recibio transaction", any(m == "POST" and r == "/transaction" and "monto" in c
                                                         for m, r, c in stub_oficial.recibidas), stub_oficial.recibidas)

            # ------------------------------------------------- sesiones P2P C#
            st, cuerpo, _ = http(base, "POST", "/api/sesiones/desafio", {"peer_id": "peer_verif01"})
            j = como_json(cuerpo)
            nonce = j.get("nonce", "")
            check("POST /api/sesiones/desafio 200", st == 200 and bool(re.fullmatch(r"[0-9a-f]{32}", nonce)), (st, j))
            st, cuerpo, _ = http(base, "POST", "/api/sesiones", {
                "peer_id": "peer_verif01", "alias": "Verif", "isla": 1, "region": "es",
                "url": "https://verif.trycloudflare.com", "invitacion": "inv-verif-123",
                "max_peers": 8, "conexiones": 1, "epoch": 1, "nonce": nonce,
            })
            j = como_json(cuerpo)
            sesion_id = j.get("id", "")
            sesion_secreto = j.get("secreto", "")
            check("POST /api/sesiones 201", st == 201 and bool(sesion_id) and bool(sesion_secreto), (st, j))
            st, cuerpo, _ = http(base, "GET", "/api/sesiones")
            j = como_json(cuerpo)
            check("GET /api/sesiones total 1", st == 200 and j.get("total") == 1 and
                  any(i.get("id") == sesion_id for i in (j.get("items") or [])), (st, j))
            st, _, _ = http(base, "POST", f"/api/sesiones/{sesion_id}/latido")
            check("latido sin secreto 403", st == 403, st)
            st, _, _ = http(base, "POST", f"/api/sesiones/{sesion_id}/latido", headers={"X-Sesion-Secreto": sesion_secreto})
            check("latido con secreto 204", st == 204, st)
            st, cuerpo, _ = http(base, "GET", f"/api/sesiones/{sesion_id}/union")
            j = como_json(cuerpo)
            check("GET union 200", st == 200 and j.get("url") == "https://verif.trycloudflare.com", (st, j))
            st, _, _ = http(base, "DELETE", f"/api/sesiones/{sesion_id}")
            check("DELETE sin secreto 403", st == 403, st)
            st, _, _ = http(base, "DELETE", f"/api/sesiones/{sesion_id}", headers={"X-Sesion-Secreto": sesion_secreto})
            check("DELETE con secreto 204", st == 204, st)
            st, _, _ = http(base, "GET", f"/api/sesiones/{sesion_id}/union")
            check("union tras baja 404", st == 404, st)

            # ---------------------------------------------------- presencia DAO
            st, cuerpo, _ = http(base, "POST", "/api/session/connect", {"nick": "Tester"})
            j = como_json(cuerpo)
            token = j.get("token", "")
            check("POST /api/session/connect 200", st == 200 and j.get("conectado") is True and bool(token) and
                  j.get("anfitrion") == "LucIA", (st, j))
            st, _, _ = http(base, "POST", "/api/session/connect", {"nick": "A"})
            check("connect nick corto 400", st == 400, st)
            st, cuerpo, _ = http(base, "POST", "/api/dao/register", {"token": token, "nick": "Tester", "avatar": "avatar_verif"})
            j = como_json(cuerpo)
            miembro_id = (j.get("miembro") or {}).get("id", "")
            check("POST /api/dao/register 200", st == 200 and j.get("registrado") is True and bool(miembro_id), (st, j))
            st, cuerpo, _ = http(base, "POST", "/api/dao/register", {"token": token, "nick": "Tester", "avatar": "avatar_verif"})
            check("register token reutilizado 409", st == 409, st)
            st, cuerpo, _ = http(base, "GET", "/api/dao/members")
            j = como_json(cuerpo)
            ids = {m.get("id") for m in j} if isinstance(j, list) else set()
            check("GET /api/dao/members incluye lucia y miembro", st == 200 and "lucia" in ids and miembro_id in ids, (st, j))
            st, cuerpo, _ = http(base, "POST", "/api/dao/heartbeat", {"id": miembro_id})
            check("POST /api/dao/heartbeat 200", st == 200 and como_json(cuerpo).get("activo") is True, st)
            st, _, _ = http(base, "POST", "/api/dao/heartbeat", {"id": "no-existe"})
            check("heartbeat desconocido 404", st == 404, st)
            st, _, _ = http(base, "DELETE", f"/api/dao/members/{miembro_id}")
            check("DELETE /api/dao/members/{id} 204", st == 204, st)
            st, cuerpo, _ = http(base, "GET", "/api/dao/members")
            j = como_json(cuerpo)
            ids = {m.get("id") for m in j} if isinstance(j, list) else set()
            check("miembro desconectado", miembro_id not in ids and "lucia" in ids, ids)

            # ------------------------------------------------ PSNRL efimero Python
            st, cuerpo, _ = http(base, "GET", "/api/psnrl/estado")
            j = como_json(cuerpo)
            check("GET /api/psnrl/estado 200", st == 200 and j.get("ok") is True, (st, j))
            check("psnrl sesion inactiva al inicio", j.get("sesion_activa") is False, j.get("sesion_activa"))
            check("psnrl 3 archivos sembrados", len(j.get("archivos") or []) == 3, j.get("archivos"))
            check("psnrl dir respetado", os.path.normcase(os.path.abspath(j.get("psnrl", ""))) ==
                  os.path.normcase(str(psnrl_dir)), j.get("psnrl"))
            check("psnrl informes dir respetado", os.path.normcase(os.path.abspath(j.get("informes", ""))) ==
                  os.path.normcase(str(informes_dir)), j.get("informes"))
            st, cuerpo, _ = http(base, "POST", "/api/psnrl/activar", {"sesionId": "verif_01", "modelo": "stub-verificacion"})
            j = como_json(cuerpo)
            check("POST /api/psnrl/activar 200", st == 200 and j.get("ok") is True and j.get("sesion_id") == "verif_01", (st, j))
            st, cuerpo, _ = http(base, "GET", "/api/psnrl/estado")
            j = como_json(cuerpo)
            check("psnrl estado activa", j.get("sesion_activa") is True and j.get("sesion_id") == "verif_01" and
                  len(j.get("archivos") or []) == 4, j)
            st, cuerpo, _ = http(base, "POST", "/api/psnrl/activar", {"sesionId": "mal id!"})
            check("activar sesion_id invalido rechazado", st == 200 and como_json(cuerpo).get("ok") is False, como_json(cuerpo))
            st, cuerpo, _ = http(base, "GET", "/api/blockchain/blocks")
            bloques_antes_cierre = como_json(cuerpo)
            n_antes = len(bloques_antes_cierre) if isinstance(bloques_antes_cierre, list) else -1
            st, cuerpo, _ = http(base, "POST", "/api/psnrl/cerrar", {
                "motivo": "fin_verif", "sesionId": "verif_01", "extra": {"nota": "prueba"}})
            j = como_json(cuerpo)
            check("POST /api/psnrl/cerrar 200", st == 200 and j.get("ok") is True, (st, j))
            check("cierre archivos 4", j.get("archivos") == 4, j.get("archivos"))
            check("cierre eliminados 4", len(j.get("eliminados") or []) == 4, j.get("eliminados"))
            informe = Path(j.get("informe", ""))
            check("cierre informe .md existe", informe.is_file() and informe.suffix == ".md", informe)
            texto_informe = informe.read_text(encoding="utf-8") if informe.is_file() else ""
            check("informe en lenguaje natural", "Informe de pesos neuronales efimeros" in texto_informe and
                  "memoria_sesion.json" in texto_informe and "fin_verif" in texto_informe and
                  "Datos del cierre" in texto_informe, texto_informe[:120])
            check("informe fuera de PSNRL", informe.parent.resolve() == informes_dir.resolve(), informe.parent)
            check("psnrl quedo vacio", not any(p.is_file() for p in psnrl_dir.rglob("*")), list(psnrl_dir.rglob("*")))
            ram = j.get("ram") or {}
            vram = j.get("vram") or {}
            check("volcado RAM registrado", ram.get("ok") is True and ram.get("bytes", 0) > 0, ram)
            check("VRAM honesta", "disponible" in vram, vram)
            respaldo = j.get("respaldo_local") or {}
            st, cuerpo, _ = http(base, "GET", "/api/blockchain/blocks")
            bloques_despues = como_json(cuerpo)
            check("respaldo_local minado en cadena local",
                  st == 200 and isinstance(bloques_despues, list) and len(bloques_despues) == n_antes + 1 and
                  bloque_ultimo(bloques_despues).get("hash") == respaldo.get("hash") and
                  "psnrl_cierre" in str(bloque_ultimo(bloques_despues).get("data", "")), (bloques_despues[-1:] if isinstance(bloques_despues, list) else bloques_despues, respaldo))
            st, cuerpo, _ = http(base, "GET", "/api/psnrl/estado")
            j = como_json(cuerpo)
            check("psnrl estado tras cierre", j.get("sesion_activa") is False and len(j.get("archivos") or []) == 0, j)
            st, cuerpo, _ = http(base, "POST", "/api/psnrl/cerrar", {"motivo": "otra_vez"})
            j = como_json(cuerpo)
            check("cerrar PSNRL vacio ok y vacio", st == 200 and j.get("ok") is True and j.get("vacio") is True, (st, j))

            # ------------------------------------------- orquestador mainLCSTM
            st, cuerpo, _ = http(base, "GET", "/api/orquestador/estado")
            j = como_json(cuerpo)
            diagnostico = j.get("diagnostico") or {}
            check("GET /api/orquestador/estado 200", st == 200 and j.get("ok") is True, (st, j))
            for clave in ("orquestador_version", "iafree_activo", "modelos_gratuitos_total",
                          "modelo_predeterminado", "costo_acumulado"):
                check(f"diagnostico.{clave}", clave in diagnostico, list(diagnostico))
            st, cuerpo, _ = http(base, "GET", "/api/orquestador/capacidades")
            j = como_json(cuerpo)
            check("GET /api/orquestador/capacidades 200", st == 200 and j.get("ok") is True and
                  isinstance(j.get("capacidades"), str) and len(j.get("capacidades", "")) > 10, (st, str(j)[:160]))
            st, cuerpo, _ = http(base, "POST", "/api/orquestador/detectar", {"texto": "refactoriza el archivo ENRN"})
            j = como_json(cuerpo)
            check("POST /api/orquestador/detectar 200", st == 200 and j.get("ok") is True, (st, j))
            check("detectar accion refactorizar", (j.get("deteccion") or {}).get("accion") == "refactorizar", j.get("deteccion"))
            st, _, _ = http(base, "POST", "/api/orquestador/detectar", {"texto": "  "})
            check("detectar texto vacio 400", st == 400, st)
            st, cuerpo, _ = http(base, "POST", "/api/orquestador/comando", {"texto": "estado"})
            j = como_json(cuerpo)
            check("POST /api/orquestador/comando 403 sin permiso", st == 403 and j.get("ok") is False and
                  "RFPRMN" in str(j.get("error", "")), (st, j))
            st, cuerpo, _ = http(base, "GET", "/api/orquestador/estado")
            j = como_json(cuerpo)
            check("orquestador cache tras telemetria", st == 200 and bool(j.get("diagnostico")), j)

            # --------------------------------------------------- relay de chat C#
            st, cuerpo, _ = http(base, "GET", "/api/chat/estado")
            j = como_json(cuerpo)
            check("GET /api/chat/estado detenido", st == 200 and j.get("activo") is False and j.get("modo") == "detenido", j)
            st, cuerpo, _ = http(base, "POST", "/api/chat/iniciar", {"puerto": puerto_chat, "token": "ZZZ"})
            j = como_json(cuerpo)
            check("chat iniciar token invalido rechazado", st == 200 and j.get("ok") is False and
                  "token" in str(j.get("error", "")), j)
            st, cuerpo, _ = http(base, "POST", "/api/chat/iniciar", {"puerto": puerto_chat})
            j = como_json(cuerpo)
            estado_chat = j.get("estado") or {}
            check("chat iniciar loopback", st == 200 and j.get("ok") is True and estado_chat.get("activo") is True and
                  estado_chat.get("puerto") == puerto_chat and estado_chat.get("modo") == "loopback" and
                  estado_chat.get("autorizado") is False, j)
            st, cuerpo, _ = http(base, "POST", "/api/chat/iniciar", {"puerto": puerto_chat})
            check("chat iniciar dos veces ya_activo", como_json(cuerpo).get("ya_activo") is True, como_json(cuerpo))
            st, cuerpo, _ = http(base, "POST", "/api/chat/detener", {})
            j = como_json(cuerpo)
            check("chat detener", st == 200 and j.get("ok") is True and (j.get("estado") or {}).get("activo") is False, j)
            st, cuerpo, _ = http(base, "GET", "/api/chat/estado")
            check("chat estado final detenido", como_json(cuerpo).get("modo") == "detenido", como_json(cuerpo))

            # ------------------------------------------- cadena efimera de tuneles
            import firma_p256 as fp256
            st, cuerpo, _ = http(base, "GET", "/api/cadena/estado")
            j = como_json(cuerpo)
            check("GET /api/cadena/estado vacia", st == 200 and j.get("total") == 0 and j.get("valida") is True and
                  j.get("genesis") == "0" * 64, j)

            id1 = fp256.IdentidadTunel()
            url1 = "https://u1-verif.trycloudflare.com"
            s1 = fp256.senal_firmada(id1, url1, fp256.token_hex())
            st, cuerpo, _ = http(base, "POST", "/api/cadena/eslabon", {"senal": s1, "conectado_a": url1, "alias": "usuario1"})
            j = como_json(cuerpo)
            check("eslabon genesis con padre rechazado 409", st == 409 and j.get("codigo") == "padre_desconocido", (st, j))

            st, cuerpo, _ = http(base, "POST", "/api/cadena/eslabon", {"senal": s1, "conectado_a": "", "alias": "usuario1"})
            j = como_json(cuerpo)
            e0 = j.get("eslabon") or {}
            check("usuario1 genesis 201", st == 201 and j.get("ok") is True and e0.get("indice") == 0 and
                  e0.get("anterior") == "0" * 64 and e0.get("conectado_a") == "" and e0.get("url") == url1 and
                  e0.get("alias") == "usuario1" and len(e0.get("hash") or "") == 64 and j.get("total") == 1, (st, j))

            st, cuerpo, _ = http(base, "POST", "/api/cadena/eslabon", {"senal": s1, "conectado_a": "", "alias": "usuario1"})
            j = como_json(cuerpo)
            check("senal genesis repetida rechazada 409", st == 409 and j.get("codigo") == "tunel_repetido", (st, j))

            id2 = fp256.IdentidadTunel()
            url2 = "https://u2-verif.trycloudflare.com"
            s2 = fp256.senal_firmada(id2, url2, fp256.token_hex())
            st, cuerpo, _ = http(base, "POST", "/api/cadena/eslabon", {"senal": s2, "conectado_a": "", "alias": "usuario2"})
            j = como_json(cuerpo)
            check("usuario2 sin padre rechazado 409", st == 409 and j.get("codigo") == "padre_requerido", (st, j))

            st, cuerpo, _ = http(base, "POST", "/api/cadena/eslabon",
                                 {"senal": s2, "conectado_a": url1 + "/?invitacion=abc", "alias": "usuario2"})
            j = como_json(cuerpo)
            e1 = j.get("eslabon") or {}
            check("usuario2 conectado al tunel de usuario1 201", st == 201 and e1.get("indice") == 1 and
                  e1.get("anterior") == e0.get("hash") and e1.get("conectado_a") == url1 and e1.get("url") == url2, (st, j))

            id3 = fp256.IdentidadTunel()
            url3 = "https://u3-verif.trycloudflare.com/"
            s3 = fp256.senal_firmada(id3, url3, fp256.token_hex())
            st, cuerpo, _ = http(base, "POST", "/api/cadena/eslabon", {"senal": s3, "conectado_a": url2, "alias": "usuario3"})
            j = como_json(cuerpo)
            e2 = j.get("eslabon") or {}
            check("usuario3 conectado al tunel de usuario2 201", st == 201 and e2.get("indice") == 2 and
                  e2.get("anterior") == e1.get("hash") and e2.get("conectado_a") == url2 and e2.get("url") == url3, (st, j))

            id4 = fp256.IdentidadTunel()
            url4 = "https://u4-verif.trycloudflare.com"
            s4 = fp256.senal_firmada(id4, url4, fp256.token_hex())
            st, cuerpo, _ = http(base, "POST", "/api/cadena/eslabon", {"senal": s4, "conectado_a": url1, "alias": "usuario4"})
            j = como_json(cuerpo)
            check("eslabon sobre padre que no es cabeza rechazado 409", st == 409 and
                  j.get("codigo") == "padre_no_es_cabeza" and j.get("cabeza_url") == url3, (st, j))

            st, cuerpo, _ = http(base, "POST", "/api/cadena/eslabon",
                                 {"senal": s4, "conectado_a": "https://fantasma.trycloudflare.com", "alias": "usuario4"})
            j = como_json(cuerpo)
            check("eslabon con padre desconocido rechazado 409", st == 409 and j.get("codigo") == "padre_desconocido", (st, j))

            s4_falsa = dict(s4)
            s4_falsa["url"] = "https://otro.trycloudflare.com"
            s4_falsa["ws"] = "wss://otro.trycloudflare.com"
            st, cuerpo, _ = http(base, "POST", "/api/cadena/eslabon",
                                 {"senal": s4_falsa, "conectado_a": url3, "alias": "usuario4"})
            j = como_json(cuerpo)
            check("senal con firma manipulada rechazada 400", st == 400 and j.get("codigo") == "senal_invalida", (st, j))

            st, cuerpo, _ = http(base, "POST", "/api/cadena/eslabon", {"senal": {"servicio": "x"}, "conectado_a": url3})
            j = como_json(cuerpo)
            check("senal incompleta rechazada 400", st == 400 and j.get("codigo") == "senal_invalida", (st, j))

            st, cuerpo, _ = http(base, "GET", "/api/cadena/estado")
            j = como_json(cuerpo)
            eslabones = j.get("eslabones") or []
            check("GET /api/cadena/estado 3 eslabones validos", st == 200 and j.get("total") == 3 and
                  j.get("valida") is True and j.get("cabeza") == e2.get("hash") and j.get("cabeza_url") == url3 and
                  j.get("cabeza_indice") == 2 and [e.get("indice") for e in eslabones] == [0, 1, 2] and
                  [e.get("nodo_id") for e in eslabones] == [id1.nodo_id, id2.nodo_id, id3.nodo_id] and
                  [e.get("conectado_a") for e in eslabones] == ["", url1, url2], j)
            st, cuerpo, _ = http(base, "GET", "/api/cadena/eslabones")
            j = como_json(cuerpo)
            check("GET /api/cadena/eslabones", st == 200 and j.get("total") == 3 and len(j.get("eslabones") or []) == 3, j)
            st, cuerpo, _ = http(base, "GET", "/api/cadena/cabeza")
            check("GET /api/cadena/cabeza", st == 200 and como_json(cuerpo).get("hash") == e2.get("hash"), (st, como_json(cuerpo)))
            st, cuerpo, _ = http(base, "GET", "/api/cadena/eslabon/1")
            check("GET /api/cadena/eslabon/1", st == 200 and como_json(cuerpo).get("hash") == e1.get("hash"), (st, como_json(cuerpo)))
            st, _, _ = http(base, "GET", "/api/cadena/eslabon/99")
            check("GET /api/cadena/eslabon/99 404", st == 404, st)
            st, cuerpo, _ = http(base, "GET", "/api/cadena/verificar")
            j = como_json(cuerpo)
            check("GET /api/cadena/verificar", st == 200 and j.get("valida") is True and j.get("total") == 3 and
                  j.get("cabeza") == e2.get("hash"), j)
            st, cuerpo, _ = http(base, "GET", "/api/health")
            health = como_json(cuerpo)
            cadena_health = health.get("cadena") or {}
            check("health incluye cadena", st == 200 and cadena_health.get("total") == 3 and
                  cadena_health.get("valida") is True and cadena_health.get("cabeza") == e2.get("hash"), cadena_health)

            # ------------------------------------------------ puente IPC archivos
            try:
                r, limpia = llamar_ipc(ipc_dir, "r_salud", "GET", "/api/health")
                check("IPC r_salud status 200", r.get("status") == 200, r)
                b = r.get("body") or {}
                check("IPC r_salud body unificado", b.get("ok") is True and (b.get("ipc") or {}).get("activo") is True and
                      os.path.normcase(os.path.abspath((b.get("ipc") or {}).get("raiz", ""))) == os.path.normcase(str(ipc_dir)), b.get("ipc"))
                check("IPC peticion .req eliminada", limpia is False, limpia)
                r, _ = llamar_ipc(ipc_dir, "r_red", "GET", "/api/red/puertos")
                check("IPC r_red servidor_unificado", r.get("status") == 200 and (r.get("body") or {}).get("servidor_unificado") == puerto, r)
                r, _ = llamar_ipc(ipc_dir, "r_lucia", "POST", "/api/lucia/ping")
                check("IPC r_lucia ping", r.get("status") == 200 and (r.get("body") or {}).get("ok") is True, r)
                r, _ = llamar_ipc(ipc_dir, "r_psnrl", "GET", "/api/psnrl/estado")
                check("IPC r_psnrl estado", r.get("status") == 200 and (r.get("body") or {}).get("ok") is True, r)
                r, _ = llamar_ipc(ipc_dir, "r_mina", "POST", "/api/blockchain/mine", {"data": "ipc-mine-verif"})
                check("IPC r_mina block", r.get("status") == 200 and (r.get("body") or {}).get("data") == "ipc-mine-verif", r)
                r, _ = llamar_ipc(ipc_dir, "r_oficial", "GET", "/api/oficial/status")
                check("IPC r_oficial proxy status", r.get("status") == 200 and (r.get("body") or {}).get("total_bloques") == 3, r)
                r, _ = llamar_ipc(ipc_dir, "r_cmd", "POST", "/api/orquestador/comando", {"texto": "estado"})
                check("IPC r_cmd 403", r.get("status") == 403 and (r.get("body") or {}).get("ok") is False, r)
                r, _ = llamar_ipc(ipc_dir, "r_404", "GET", "/api/no-existe")
                check("IPC r_404", r.get("status") == 404 and "error" in (r.get("body") or {}), r)
                r, _ = llamar_ipc(ipc_dir, "r_cadena", "GET", "/api/cadena/estado")
                check("IPC r_cadena estado", r.get("status") == 200 and (r.get("body") or {}).get("total") == 3, r)
                r, _ = llamar_ipc(ipc_dir, "r_cadena_re", "POST", "/api/cadena/reiniciar", {})
                check("IPC r_cadena_reiniciar", r.get("status") == 200 and (r.get("body") or {}).get("total") == 0, r)
                id5 = fp256.IdentidadTunel()
                url5 = "https://u5-ipc.trycloudflare.com"
                s5 = fp256.senal_firmada(id5, url5, fp256.token_hex())
                r, _ = llamar_ipc(ipc_dir, "r_cadena_post", "POST", "/api/cadena/eslabon",
                                  {"senal": s5, "conectado_a": "", "alias": "usuario5-ipc"})
                b5 = r.get("body") or {}
                check("IPC r_cadena_post genesis 201", r.get("status") == 201 and b5.get("ok") is True and
                      (b5.get("eslabon") or {}).get("indice") == 0, r)
                r, _ = llamar_ipc(ipc_dir, "r_cadena_ver", "GET", "/api/cadena/verificar")
                check("IPC r_cadena_verificar", r.get("status") == 200 and (r.get("body") or {}).get("valida") is True, r)
                r, _ = llamar_ipc(ipc_dir, "r_cadena_re2", "POST", "/api/cadena/reiniciar", {})
                st_fin, cuerpo_fin, _ = http(base, "GET", "/api/cadena/estado")
                check("cadena reiniciada por IPC", st_fin == 200 and como_json(cuerpo_fin).get("total") == 0, como_json(cuerpo_fin))
            except Exception as error:
                check("IPC archivos", False, error)

        fallos = [r for r in RESULTADOS if not r[1]]
        print()
        print(f"RESUMEN: {len(RESULTADOS) - len(fallos)} OK, {len(fallos)} FALLO de {len(RESULTADOS)} comprobaciones.")
        if fallos:
            print("servidor.log (ultimas 30 lineas):")
            try:
                lineas = log_ruta.read_text(encoding="utf-8", errors="replace").splitlines()
                print("\n".join(lineas[-30:]))
            except Exception:
                pass
        fallos_previos = len(fallos)
    finally:
        stub_lucia.cerrar()
        try:
            stub_oficial.shutdown()
            stub_oficial.server_close()
        except Exception:
            pass
        if proceso.poll() is None:
            proceso.terminate()
            try:
                proceso.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proceso.kill()
                try:
                    proceso.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass
        log_archivo.close()
        if args.conservar:
            print(f"Temporal conservado en: {temporal}")
        else:
            shutil.rmtree(temporal, ignore_errors=True)

    return 1 if fallos_previos else 0


def bloque_ultimo(bloques):
    return bloques[-1] if isinstance(bloques, list) and bloques else {}


if __name__ == "__main__":
    raise SystemExit(main())
