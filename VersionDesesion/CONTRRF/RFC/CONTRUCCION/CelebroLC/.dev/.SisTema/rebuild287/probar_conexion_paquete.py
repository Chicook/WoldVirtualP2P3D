import os
import subprocess
from pathlib import Path

r = Path(__file__).resolve().parent
motor = r / 'runtime/Servidor3D/Godot_v4.7.2-stable_win64.exe'


def iniciar(nombre, argumentos):
    perfil = r / ('perfil_' + nombre)
    perfil.mkdir(exist_ok=True)
    env = os.environ.copy()
    env.update(APPDATA=str(perfil), TEMP=str(r / 'temp'), TMP=str(r / 'temp'))
    log = (r / (nombre + '_paquete.log')).open('w')
    cmd = [str(motor), '--headless', '--main-pack', str(r / 'wvp3d.pck'), '--script', str(r / 'conexion_probe.gd'), '--'] + argumentos
    return subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)


fallo = iniciar('conexion_fallo', ['--client', '--ip=127.0.0.1', '--port=18919', '--fallo-prueba'])
resultado = fallo.wait(timeout=35)
print('Servidor ausente:', resultado, flush=True)
if resultado:
    raise SystemExit(resultado)
for nombre in ['conexion_host.ready', 'conexion_cliente.validado', 'conexion_cliente.fin']:
    (r / nombre).unlink(missing_ok=True)
host = iniciar('conexion_host', ['--force-host', '--port=18911'])
try:
    import time
    limite = time.monotonic() + 25
    while not (r / 'conexion_host.ready').exists():
        if host.poll() is not None or time.monotonic() > limite:
            raise RuntimeError('Servidor no inició')
        time.sleep(0.1)
    cliente = iniciar('conexion_cliente', ['--client', '--ip=127.0.0.1', '--port=18911'])
    try:
        rc = cliente.wait(timeout=70)
        rh = host.wait(timeout=20)
        print('Cliente:', rc, 'Servidor:', rh, flush=True)
        raise SystemExit(max(rc, rh))
    finally:
        if cliente.poll() is None:
            cliente.terminate()
            cliente.wait(timeout=10)
finally:
    if host.poll() is None:
        host.terminate()
        host.wait(timeout=10)
