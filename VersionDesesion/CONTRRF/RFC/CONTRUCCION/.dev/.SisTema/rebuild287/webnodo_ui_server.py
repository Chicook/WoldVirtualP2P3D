import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

r = Path(__file__).resolve().parent
publico = r.parents[1] / 'TLLDCD/src/VSC#/Visor3Ddesarrollo/webnodo/public'
estado = {'modo': 'online'}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == '/__estado':
            estado['modo'] = parse_qs(url.query).get('modo', ['online'])[0]
            self.responder(200, b'ok', 'text/plain')
        elif url.path == '/':
            html = (publico / 'index.html').read_text(encoding='utf-8').replace('{{API_TOKEN}}', 'prueba-local')
            self.responder(200, html.encode(), 'text/html; charset=utf-8')
        elif url.path == '/metaverso.jpg':
            self.responder(200, (publico / 'metaverso.jpg').read_bytes(), 'image/jpeg')
        elif url.path.startswith('/api/'):
            if parse_qs(url.query).get('token') != ['prueba-local']:
                self.responder(401, b'{}', 'application/json')
                return
            if estado['modo'] == 'error':
                self.responder(503, b'{}', 'application/json')
                return
            if url.path == '/api/info':
                datos = {'disponible': True, 'nombre': 'DAOLCDMWoldVirtualP2P3Dv2.8.7.exe', 'version': '2.8.7', 'tamano_mb': '726.1', 'url_descarga': '/descargar'}
            else:
                datos = {'online': estado['modo'] == 'online', 'tunnel_url': 'http://127.0.0.1:18930/?invitacion=credencial-interna'}
            self.responder(200, json.dumps(datos).encode(), 'application/json')
        else:
            self.responder(404, b'not found', 'text/plain')

    def responder(self, codigo, contenido, tipo):
        self.send_response(codigo)
        self.send_header('Content-Type', tipo)
        self.send_header('Content-Length', str(len(contenido)))
        self.end_headers()
        self.wfile.write(contenido)


print('WebNodo UI fixture http://127.0.0.1:18930/', flush=True)
ThreadingHTTPServer(('127.0.0.1', 18930), Handler).serve_forever()
