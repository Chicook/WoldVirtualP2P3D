import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.error
import urllib.request

r = Path(__file__).resolve().parent
exe = r / 'preview/DAOLCDMWoldVirtualP2P3Dv2.8.7.exe'
meta = r / 'fallback_release_prueba.json'
sesion = r / 'fallback_sesion_prueba.json'
token = 'f' * 32
local = {'nombre': exe.name, 'url': '', 'version': '2.8.7', 'version_instalada': '2.8.7', 'tamano_mb': '—', 'api_token': token}
meta.write_text(json.dumps(local), encoding='utf-8')
sesion.write_text(json.dumps({'myTunnelUrl': 'http://127.0.0.1:18931/', 'invitacion': 'no-publicar'}), encoding='utf-8')


def pedir(ruta):
    return urllib.request.urlopen('http://127.0.0.1:18931' + ruta, timeout=20)


def estado(ruta, esperado):
    try:
        respuesta = pedir(ruta)
        codigo = respuesta.status
        respuesta.close()
    except urllib.error.HTTPError as error:
        codigo = error.code
    assert codigo == esperado, (ruta, codigo, esperado)


class SinRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


with (r / 'webnodo_respaldo.log').open('w') as log:
    proceso = subprocess.Popen([str(r.parent / 'venv/Scripts/python.exe'), str(r / 'Visor/webnodo/fallback.py'), '--puerto', '18931', '--exe', str(exe), '--release', str(meta), '--sesion', str(sesion)], stdout=log, stderr=subprocess.STDOUT)
    try:
        limite = time.monotonic() + 10
        while True:
            try:
                with pedir('/') as respuesta:
                    html = respuesta.read().decode()
                    assert 'Validar nick y conexión' in html and '{{API_TOKEN}}' not in html
                break
            except (OSError, urllib.error.URLError):
                if time.monotonic() > limite:
                    raise
                time.sleep(0.1)
        estado('/api/info', 403)
        estado('/api/info?token=incorrecto', 403)
        estado('/fallback.py', 404)
        estado('/../fallback_release_prueba.json', 404)
        with pedir('/api/info?token=' + token) as respuesta:
            datos = json.load(respuesta)
            assert datos['disponible'] and datos['version'] == '2.8.7'
        with pedir('/api/p2p-status?token=' + token) as respuesta:
            datos = json.load(respuesta)
            assert datos['online'] and 'invitacion' not in datos and 'no-publicar' not in json.dumps(datos)
        with pedir('/descargar') as respuesta:
            assert respuesta.headers['Content-Disposition'].startswith('attachment;')
            assert int(respuesta.headers['Content-Length']) == exe.stat().st_size
            digest = hashlib.sha256()
            while bloque := respuesta.read(1024 * 1024):
                digest.update(bloque)
        with exe.open('rb') as archivo:
            assert digest.hexdigest() == hashlib.file_digest(archivo, 'sha256').hexdigest()
        print('Descarga real: tamaño, cabecera y SHA256 correctos', flush=True)
        remota = dict(local, version='2.9.0', url='https://example.invalid/visor.exe')
        meta.write_text(json.dumps(remota), encoding='utf-8')
        try:
            urllib.request.build_opener(SinRedirect).open('http://127.0.0.1:18931/descargar')
            raise AssertionError('Falta redirect')
        except urllib.error.HTTPError as error:
            assert error.code == 302 and error.headers['Location'] == remota['url']
        meta.write_text('{malformado', encoding='utf-8')
        estado('/descargar', 503)
        estado('/api/info?token=' + token, 403)
        meta.write_text(json.dumps(local), encoding='utf-8')
        print('Respaldo real OK: API protegida, estado, versión, redirect y datos malformados. Servidor http://127.0.0.1:18931/', flush=True)
    finally:
        if proceso.poll() is None:
            proceso.terminate()
            proceso.wait(timeout=10)
