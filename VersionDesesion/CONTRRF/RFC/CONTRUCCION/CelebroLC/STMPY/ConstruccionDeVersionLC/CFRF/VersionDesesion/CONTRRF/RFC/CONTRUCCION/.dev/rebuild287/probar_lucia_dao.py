import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

r = Path(__file__).resolve().parent
src = r.parent.parent / 'TLLDCD/src'
python = r.parent / '.python/python.exe'
motor = r / 'runtime/Servidor3D/Godot_v4.7.2-stable_win64.exe'
perfil = r / 'perfil_lucia_chat'
if not perfil.exists():
    shutil.copytree(r / 'perfil_regreso', perfil)
env = os.environ.copy()
env.update(APPDATA=str(perfil), LOCALAPPDATA=str(perfil), TEMP=str(r / 'temp'), TMP=str(r / 'temp'), WOLD_DEV_DIR=str(r), WOLD_RUNTIME_DIR=str(r / 'runtime_conexion'))
shutil.copy2(src / 'MTBGT/WoldVirtualP2P3D/lucia3D/IslaUnicaLucIA/ONBOARDING/OnboardingDAO.gd', r / 'Godot/lucia3D/IslaUnicaLucIA/ONBOARDING/OnboardingDAO.gd')
with (r / 'lucia_import.log').open('w') as log:
    resultado = subprocess.run([str(motor), '--headless', '--path', str(r / 'Godot'), '--editor', '--import', '--quit'], env=env, stdout=log, stderr=subprocess.STDOUT, timeout=120)
    assert resultado.returncode == 0
assert 'Parse Error' not in (r / 'lucia_import.log').read_text(errors='replace'), 'Error de parseo Godot'
with socket.socket() as reserva:
    reserva.bind(('127.0.0.1', 8765))
with (r / 'lucia_lanzador_prueba.log').open('w') as log:
    servidor = subprocess.Popen(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(src / 'VSC#/Visor3Ddesarrollo/HerraMientas/Iniciar_Lucia_Visor.ps1'), '-Python', str(python), '-Servidor', str(src / 'MTBGT/WoldVirtualP2P3D/lucia3D/GLTF_lucIA/celebro_3D/puente_3D/servidor_lucia.py'), '-Puerto', '8765'], env=env, stdout=log, stderr=subprocess.STDOUT)
    try:
        limite = time.monotonic() + 40
        while True:
            try:
                with socket.create_connection(('127.0.0.1', 8765), timeout=2) as conexion:
                    conexion.settimeout(3)
                    saludo = conexion.recv(4096).decode()
                    assert json.loads(saludo.strip())['tipo'] == 'hola'
                print('Lanzador real: saludo de LucIA correcto', flush=True)
                break
            except OSError:
                if servidor.poll() is not None or time.monotonic() > limite:
                    raise RuntimeError('No inicia servidor LucIA; consultar logs aislados')
                time.sleep(0.1)
        with (r / 'lucia_dao_chat.log').open('w') as salida:
            proyecto = ['--main-pack', str(r / 'wvp3d.pck')] if '--paquete' in sys.argv else ['--path', str(r / 'Godot')]
            prueba = subprocess.run([str(motor)] + proyecto + ['--rendering-method', 'gl_compatibility', '--resolution', '1152x648', '--script', str(r / 'lucia_dao_chat_probe.gd')], env=env, stdout=salida, stderr=subprocess.STDOUT, timeout=480)
        print((r / 'lucia_dao_chat.log').read_text(errors='replace'), flush=True)
        raise SystemExit(prueba.returncode)
    finally:
        if servidor.poll() is None:
            subprocess.run(['taskkill.exe', '/PID', str(servidor.pid), '/T', '/F'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            servidor.wait(timeout=10)
