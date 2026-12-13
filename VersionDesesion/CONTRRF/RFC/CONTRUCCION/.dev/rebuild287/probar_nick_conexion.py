import os
import socket
import subprocess
import time
from pathlib import Path

r = Path(__file__).resolve().parent
motor = r / 'runtime/Servidor3D/Godot_v4.7.2-stable_win64.exe'
python = next((p for p in [r.parent / '.python/python.exe', r.parent / 'venv/Scripts/python.exe'] if p.is_file()), None)
if python is None:
    raise SystemExit('No valid private Python')
children = []
logs = []
start = time.monotonic()
run = r / '.dev' / ('nick_conexion_' + str(time.time_ns()))
run.mkdir(parents=True)
for name in ['nick_conexion_error.ready', 'nick_conexion_host.ready', 'nick_conexion_client.done']:
    (r / name).unlink(missing_ok=True)

def launch(role, headless=False):
    profile = run / role
    temp = profile / 'temp'
    temp.mkdir(parents=True)
    env = os.environ.copy()
    env.update(APPDATA=str(profile), TEMP=str(temp), TMP=str(temp), WVP_PYTHON=str(python))
    log = (r / ('nick_conexion_' + role + '.log')).open('w', encoding='utf-8')
    logs.append(log)
    args = [str(motor), '--path', str(r / 'Godot'), '--script', str(r / 'nick_conexion_probe.gd')]
    args += ['--headless'] if headless else ['--rendering-method', 'gl_compatibility']
    args += ['--', '--force-host' if headless else '--client', '--ip=127.0.0.1', '--port=18919']
    child = subprocess.Popen(args, cwd=str(r), env=env, stdout=log, stderr=subprocess.STDOUT)
    children.append(child)
    return child

def remaining():
    left = 140 - (time.monotonic() - start)
    if left <= 0:
        raise TimeoutError('140s total exceeded')
    return left

try:
    with socket.socket() as s:
        s.bind(('127.0.0.1', 18919))
    client = launch('client')
    while not (r / 'nick_conexion_error.ready').exists():
        remaining()
        if client.poll() is not None:
            raise RuntimeError(f'Client exited before error marker: {client.returncode}')
        time.sleep(0.05)
    host = launch('host', True)
    rc = client.wait(timeout=remaining())
    rh = host.wait(timeout=remaining())
    print(f'Client exit={rc}; host exit={rh}; elapsed={time.monotonic()-start:.2f}s', flush=True)
    raise SystemExit(max(rc, rh))
finally:
    for child in children:
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=3)
    for log in logs:
        log.close()
