import json
import os
from pathlib import Path
import socket
import subprocess
import time
import urllib.request

r = Path(__file__).resolve().parent
python = r.parent / 'venv/Scripts/python.exe'
motor = r / 'runtime/Servidor3D/Godot_v4.7.2-stable_win64.exe'
relay = r / 'fallback_relay_prueba.json'
token = 'a' * 32
relay.write_text(json.dumps({'invitacion': token, 'chat_enabled': False, 'chat_port': 0}), encoding='utf-8')
marca = r / 'webnodo_ssh_host.ready'
marca.unlink(missing_ok=True)
procesos = []
logs = []


def iniciar(nombre, comando):
    perfil = r / ('perfil_' + nombre)
    perfil.mkdir(exist_ok=True)
    env = os.environ.copy()
    env.update(APPDATA=str(perfil), TEMP=str(r / 'temp'), TMP=str(r / 'temp'))
    log = (r / (nombre + '.log')).open('w')
    logs.append(log)
    proceso = subprocess.Popen(comando, env=env, stdout=log, stderr=subprocess.STDOUT)
    procesos.append(proceso)
    return proceso


base = [str(motor), '--headless', '--path', str(r / 'Godot'), '--script', str(r / 'webnodo_ssh_probe.gd'), '--']
try:
    host = iniciar('webnodo_ssh_host', base + ['--force-host', '--port=8911'])
    limite = time.monotonic() + 20
    while not marca.exists():
        if host.poll() is not None or time.monotonic() > limite:
            raise RuntimeError('No inicia el host Godot local; consultar log')
        time.sleep(0.1)
    portal = iniciar('webnodo_ssh_portal', [str(python), str(r.parent.parent / 'TLLDCD/src/VSC#/Visor3Ddesarrollo/webnodo/fallback.py'), '--puerto', '18931', '--exe', str(r / 'preview/DAOLCDMWoldVirtualP2P3Dv2.8.7.exe'), '--release', str(r / 'fallback_release_prueba.json'), '--sesion', str(r / 'fallback_sesion_prueba.json'), '--relay', str(relay)])
    limite = time.monotonic() + 10
    while True:
        try:
            with urllib.request.urlopen('http://127.0.0.1:18931/api/p2p-status', timeout=2) as respuesta:
                assert json.load(respuesta)['online']
            break
        except OSError:
            if portal.poll() is not None or time.monotonic() > limite:
                raise
            time.sleep(0.1)
    for ruta, codigo in [('/', b'403'), ('/?invitacion=incorrecta', b'403'), ('/chat?invitacion=' + token, b'503')]:
        with socket.create_connection(('127.0.0.1', 18931), timeout=5) as conexion:
            conexion.sendall(('GET ' + ruta + ' HTTP/1.1\r\nHost: localhost\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
            assert codigo in conexion.recv(4096).split(b'\r\n', 1)[0]
    cliente = iniciar('webnodo_ssh_cliente', base + ['--client', '--peer-url=http://127.0.0.1:18931/?invitacion=' + token])
    assert cliente.wait(timeout=20) == 0, 'Falla validación real a través de WebNodo'
    print('OK: presencia pública, rechazo sin credencial, chat inactivo y validación RPC Godot real atravesando WebNodo. Sin abrir túnel externo.', flush=True)
finally:
    for proceso in reversed(procesos):
        if proceso.poll() is None:
            proceso.terminate()
            proceso.wait(timeout=10)
    for log in logs:
        log.close()
