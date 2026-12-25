import os
import subprocess
import time
from pathlib import Path

r = Path(__file__).resolve().parent
temporal = r / 'webnodo_temp'
temporal.mkdir(exist_ok=True)
env = os.environ.copy()
env.update(TEMP=str(temporal), TMP=str(temporal), DOTNET_BUNDLE_EXTRACT_BASE_DIR=str(temporal), WOLD_DEV_DIR=str(r), WOLD_RUNTIME_DIR=str(r / 'runtime_conexion'))
marca = temporal / 'wvp_webnodo_helper.txt'
marca.unlink(missing_ok=True)
with (r / 'webnodo_helper.log').open('w') as log:
    proceso = subprocess.Popen([str(r / 'preview/DAOLCDMWoldVirtualP2P3Dv2.8.7.exe'), '--webnodo-helper'], env=env, stdout=log, stderr=subprocess.STDOUT)
    try:
        limite = time.monotonic() + 25
        while not marca.exists() and proceso.poll() is None and time.monotonic() < limite:
            time.sleep(0.1)
        estado = marca.read_text() if marca.exists() else 'Sin resultado del helper'
        print(estado, flush=True)
        if not estado.startswith('True|'):
            raise SystemExit(2)
        proceso.wait(timeout=600)
    finally:
        if proceso.poll() is None:
            proceso.terminate()
            proceso.wait(timeout=10)
