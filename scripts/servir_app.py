#!/usr/bin/env python3
"""Sirve app/ en local con las mismas reglas que el nginx de producción.

Uso:
  python -B scripts/servir_app.py [PUERTO]      # por defecto 8765, solo en 127.0.0.1

Imita lo que importa para probar el front: las cabeceras de seguridad (sobre todo la CSP,
para que el navegador avise si algo se carga de fuera o va en línea), solo GET y HEAD,
404 para ficheros ocultos y restos de trabajo, la redirección relativa de /en a /en/ y la
página 404.html. No es un servidor para publicar.
"""

import http.server
import mimetypes
import os
import re
import sys
import urllib.parse

RAIZ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app")
PUERTO = int(sys.argv[1]) if len(sys.argv) > 1 else 8765

CABECERAS = {
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
                               "font-src 'self'; connect-src 'self'; manifest-src 'self'; base-uri 'none'; "
                               "form-action 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-site",
}
BLOQUEADOS = re.compile(r"/\.|\.(?:bak|orig|swp|log|md|py|sh|jsonl|zip|gz|tar)$", re.I)
TIPOS = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".html": "text/html; charset=utf-8", ".json": "application/json; charset=utf-8",
         ".woff2": "font/woff2", ".svg": "image/svg+xml", ".txt": "text/plain; charset=utf-8"}


class Manejador(http.server.BaseHTTPRequestHandler):
    server_version = "local"
    sys_version = ""

    def log_message(self, formato, *args):
        sys.stderr.write("%s %s\n" % (self.command, formato % args))

    def responder(self, estado, cuerpo=b"", tipo="text/html; charset=utf-8", extra=None):
        self.send_response(estado)
        for k, v in CABECERAS.items():
            self.send_header(k, v)
        cache = "public, max-age=31536000, immutable" if self.path.startswith("/assets/fuentes/") else "no-cache"
        self.send_header("Cache-Control", cache)
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(cuerpo)

    def no_encontrado(self):
        with open(os.path.join(RAIZ, "404.html"), "rb") as f:
            self.responder(404, f.read())

    def servir(self):
        ruta = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        if BLOQUEADOS.search(ruta) or ".." in ruta:
            return self.no_encontrado()
        disco = os.path.normpath(os.path.join(RAIZ, ruta.lstrip("/")))
        if not disco.startswith(RAIZ):
            return self.no_encontrado()
        if os.path.isdir(disco):
            if not ruta.endswith("/"):
                return self.responder(301, extra={"Location": ruta + "/"})
            disco = os.path.join(disco, "index.html")
        if not os.path.isfile(disco):
            return self.no_encontrado()
        with open(disco, "rb") as f:
            cuerpo = f.read()
        ext = os.path.splitext(disco)[1].lower()
        self.responder(200, cuerpo, TIPOS.get(ext) or mimetypes.guess_type(disco)[0] or "application/octet-stream")

    def do_GET(self):
        self.servir()

    def do_HEAD(self):
        self.servir()

    def no_permitido(self):
        self.responder(405, b"", extra={"Allow": "GET, HEAD"})

    do_POST = do_PUT = do_DELETE = do_PATCH = do_OPTIONS = no_permitido


if __name__ == "__main__":
    print(f"Sirviendo {RAIZ} en http://127.0.0.1:{PUERTO}/", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", PUERTO), Manejador).serve_forever()
