import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

root = Path(__file__).resolve().parent
stage = root / 'portable292'
stage.mkdir(exist_ok=True)
exe = stage / 'DAOLCDMWoldVirtualP2P3Dv2.9.2.exe'
source = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else root / 'publish292' / exe.name
if not exe.exists() or exe.stat().st_mtime_ns != source.stat().st_mtime_ns:
    shutil.copy2(source, exe)
mode = sys.argv[1] if len(sys.argv) > 1 else 'selftest'
profile = stage / ('profile_offline' if mode == 'offline' else 'profile')
profile.mkdir(exist_ok=True)
temp = stage / 'temp'
temp.mkdir(exist_ok=True)
env = os.environ.copy()
for key in ['PYTHONPATH', 'PYTHONHOME', 'VIRTUAL_ENV', 'WVP_LEGACY_SRC', 'LUCIA_MODELO', 'LUCIA_OLLAMA_URL', 'LUCIA_PSNRL_DIR']:
    env.pop(key, None)
env.update(
    APPDATA=str(profile), LOCALAPPDATA=str(profile), TEMP=str(temp), TMP=str(temp),
    WOLD_RUNTIME_DIR=str(stage / 'runtime'), WOLD_DEV_DIR=str(stage),
    DOTNET_BUNDLE_EXTRACT_BASE_DIR=str(stage / 'bundle'),
    WVP_PYTHON=str(stage / 'python_no_instalado.exe'),
    PATH=str(Path(os.environ['SystemRoot']) / 'System32'),
)
if mode in ('selftest', 'offline', 'missingmodel'):
    if mode == 'offline':
        env['LUCIA_OLLAMA_URL'] = 'http://127.0.0.1:1'
    if mode == 'missingmodel':
        env['LUCIA_MODELO'] = 'modelo-ausente-prueba:0'
    result = subprocess.run([str(exe), '--lucia-selftest'], cwd=stage, env=env, timeout=480, capture_output=True, encoding='utf-8', errors='replace')
    print(f'EXE exit={result.returncode}\n{result.stdout}\n{result.stderr}', flush=True)
    logfile = stage / 'logs/lucia-selftest.log'
    content = logfile.read_text(encoding='utf-8-sig') if logfile.exists() else result.stdout + result.stderr
    print(content, flush=True)
    if mode == 'offline':
        assert result.returncode != 0, 'Debe informar fallo sin Ollama'
        assert 'Ollama no responde' in content, content
        print('Diagnóstico sin Ollama verificado; no se descargó ningún modelo.')
    elif mode == 'missingmodel':
        assert result.returncode != 0, 'Debe informar modelo configurado ausente'
        assert 'modelo-ausente-prueba:0' in content, content
        print('Diagnóstico de modelo ausente verificado sin descargar modelos.')
    else:
        assert result.returncode == 0, result.returncode
elif mode == 'dao':
    dao_profile = stage / 'profile_dao'
    if not dao_profile.exists():
        shutil.copytree(root / 'perfil_regreso', dao_profile)
    env.update(APPDATA=str(dao_profile), LOCALAPPDATA=str(dao_profile))
    runtime = stage / 'runtime'
    with socket.socket() as reserved:
        reserved.bind(('127.0.0.1', 8765))
    with (stage / 'dao_server.log').open('w', encoding='utf-8') as log:
        server = subprocess.Popen([
            str(runtime / 'LucIA/python/python.exe'), '-I', '-B', '-u', '-X', 'utf8',
            str(runtime / 'LucIA/celebro_3D/puente_3D/servidor_lucia.py'),
            '--sin-precalentar', '--sin-precarga-voz',
        ], cwd=stage, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 30
            while True:
                try:
                    with socket.create_connection(('127.0.0.1', 8765), timeout=1) as connection:
                        connection.settimeout(2)
                        assert json.loads(connection.recv(4096))['tipo'] == 'hola'
                    break
                except OSError:
                    if server.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError('No arrancó el servidor empaquetado para DAO')
                    time.sleep(0.1)
            result = subprocess.run([
                str(runtime / 'Servidor3D/Godot_v4.7.2-stable_win64.exe'),
                '--main-pack', str(runtime / 'wvp3d.pck'), '--rendering-method', 'gl_compatibility',
                '--resolution', '1152x648', '--script', str(root / 'lucia_dao_chat_probe.gd'),
            ], cwd=stage, env=env, capture_output=True, encoding='utf-8', errors='replace', timeout=450)
            print(result.stdout + result.stderr, flush=True)
            assert result.returncode == 0, result.returncode
        finally:
            server.terminate()
            server.wait(timeout=10)
else:
    raise SystemExit(f'Modo desconocido: {mode}')
