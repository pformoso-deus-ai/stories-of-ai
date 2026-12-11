#!/usr/bin/env python3
"""Comprueba que historias.pabloformoso.com se publica como debe.

Uso:
  python scripts/comprobar_publicacion.py
      Desde fuera, por https, como lo vería un lector.
  python3 comprobar_publicacion.py --origen http://127.0.0.1:8080
      En el servidor, directamente contra nginx, antes de abrir el túnel.

Opciones:
  --rutas /datos/a.json /h/x/   Rutas extra que leer y revisar (por ejemplo, los datos
                                que carga el JavaScript y que no salen en el HTML).
  --rafaga 150                  Lanza esa cantidad de peticiones a la vez para ver si salta
                                el límite (429). Por defecto no se hace.

Términos extra que no deben aparecer (clientes, proyectos): en la variable de entorno
HISTORIAS_PROHIBIDAS, separados por comas. No se escriben en este fichero.

Solo hace GET y HEAD, más un POST y un PUT vacíos para ver que se rechazan.
Sale con código 1 si hay algún FALLO.
"""

import argparse
import http.client
import ipaddress
import os
import re
import secrets
import socket
import ssl
import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

HOST = "historias.pabloformoso.com"
UA = "Mozilla/5.0 (compatible; comprobar-publicacion/1.0)"
MAX_BYTES = 3_000_000
MAX_RECURSOS = 40

# Infraestructura que no debe verse nunca. En cabeceras, cualquier coincidencia es FALLO.
# Los nombres propios de la infraestructura (servidores, redes) no se escriben aquí: van en
# HISTORIAS_PROHIBIDAS, y cualquier coincidencia es FALLO.
INFRA = [
    (re.compile(r"\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b"), "IP de red privada (100.64.0.0/10)", "fallo"),
    (re.compile(r"\b(?:192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b"), "IP privada", "aviso"),
    (re.compile(r"127\.0\.0\.1:8080|:8080/"), "puerto interno", "fallo"),
    (re.compile(r"(?i)\bdeus\b"), "posible mención de la empresa", "aviso"),
]

# Lo que mete Cloudflare si no se apaga (paso 8 del LEEME).
INYECCIONES = re.compile(r"(?i)/cdn-cgi/|cloudflareinsights|rocket-loader|email-decode")

TAG_RECURSO = re.compile(
    r"<(script|link|img|iframe|source|audio|video|embed|object)\b([^>]*)>", re.I)
ATRIBUTO = re.compile(r"""\b(src|href|data|srcset|rel|type)\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
CSS_URL = re.compile(r"""url\(\s*["']?([^"')]+)["']?\s*\)|@import\s+["']([^"']+)["']""", re.I)
REL_QUE_CARGAN = {"stylesheet", "preload", "modulepreload", "icon", "manifest", "prefetch"}


class Informe:
    def __init__(self):
        self.filas = []

    def _add(self, nivel, que, detalle):
        self.filas.append((nivel, que, detalle))
        print(f"{nivel:<6} {que}" + (f": {detalle}" if detalle else ""), flush=True)

    def ok(self, que, detalle=""):
        self._add("OK", que, detalle)

    def aviso(self, que, detalle=""):
        self._add("AVISO", que, detalle)

    def fallo(self, que, detalle=""):
        self._add("FALLO", que, detalle)

    def cuenta(self, nivel):
        return sum(1 for f in self.filas if f[0] == nivel)


class Cliente:
    def __init__(self, base, host):
        self.base = urllib.parse.urlsplit(base)
        self.host = host

    def pedir(self, metodo, ruta, cuerpo=None, host=None, base=None):
        """Devuelve (estado, cabeceras, cuerpo) o lanza la excepción de red."""
        u = urllib.parse.urlsplit(base) if base else self.base
        if u.scheme == "https":
            conn = http.client.HTTPSConnection(
                u.hostname, u.port or 443, timeout=20, context=ssl.create_default_context())
        else:
            conn = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=20)
        try:
            cab = {"Host": host or self.host, "User-Agent": UA, "Accept": "*/*"}
            if cuerpo is not None:
                cab["Content-Type"] = "text/plain"
            conn.request(metodo, ruta, body=cuerpo, headers=cab)
            r = conn.getresponse()
            datos = r.read(MAX_BYTES)
            cabeceras = {}
            for k, v in r.getheaders():
                k = k.lower()
                cabeceras[k] = f"{cabeceras[k]}, {v}" if k in cabeceras else v
            return r.status, cabeceras, datos
        finally:
            conn.close()


def corto(texto, m, ancho=40):
    a, b = max(0, m.start() - ancho), min(len(texto), m.end() + ancho)
    return " ".join(texto[a:b].split())


def revisar_texto(inf, donde, texto, en_cabeceras=False, extra=()):
    limpio = True
    for patron, que, nivel in INFRA:
        m = patron.search(texto)
        if m:
            limpio = False
            if en_cabeceras or nivel == "fallo":
                inf.fallo(f"{que} en {donde}", f"«{corto(texto, m)}»")
            else:
                inf.aviso(f"{que} en {donde}", f"revisar a mano: «{corto(texto, m)}»")
    for termino in extra:
        m = re.search(r"(?i)\b" + re.escape(termino) + r"\b", texto)
        if m:
            limpio = False
            inf.fallo(f"término prohibido en {donde}", f"«{corto(texto, m)}»")
    return limpio


def comprobar_dns(inf, host):
    try:
        ips = sorted({ai[4][0] for ai in socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)})
    except socket.gaierror as e:
        inf.fallo("DNS", f"no resuelve ({e})")
        return False
    malas = [ip for ip in ips if not ipaddress.ip_address(ip).is_global]
    if malas:
        inf.fallo("DNS", f"resuelve a direcciones que no son públicas ({', '.join(malas)}). "
                         "Falta el registro del túnel (paso 6)")
        return False
    inf.ok("DNS", ", ".join(ips))
    return True


def comprobar_cabeceras(inf, cab, publico):
    csp = cab.get("content-security-policy", "")
    if not csp:
        inf.fallo("CSP", "no hay cabecera Content-Security-Policy")
    else:
        problemas = []
        if "'unsafe-inline'" in csp or "'unsafe-eval'" in csp:
            problemas.append("permite código en línea")
        fuera = [t for t in csp.replace(";", " ").split() if t.startswith(("http:", "https:", "*")) or t == "*"]
        if fuera:
            problemas.append("admite orígenes de fuera: " + " ".join(sorted(set(fuera))))
        if problemas:
            inf.fallo("CSP", "; ".join(problemas))
        else:
            inf.ok("CSP", "sin terceros ni código en línea")

    if cab.get("x-content-type-options", "").lower() == "nosniff":
        inf.ok("X-Content-Type-Options")
    else:
        inf.fallo("X-Content-Type-Options", "falta nosniff")

    if cab.get("x-frame-options") or "frame-ancestors" in csp:
        inf.ok("Protección contra marcos")
    else:
        inf.fallo("Protección contra marcos", "ni X-Frame-Options ni frame-ancestors")

    for nombre in ("referrer-policy", "permissions-policy", "strict-transport-security", "cache-control"):
        if cab.get(nombre):
            inf.ok(nombre.title(), cab[nombre][:70])
        else:
            inf.aviso(nombre.title(), "no viene")

    servidor = cab.get("server", "")
    if re.search(r"\d", servidor):
        inf.fallo("Cabecera Server", f"enseña la versión: {servidor}")
    else:
        inf.ok("Cabecera Server", servidor or "no viene")
    if publico and servidor and servidor.lower() != "cloudflare":
        inf.aviso("Cabecera Server", "no parece pasar por Cloudflare")
    if cab.get("x-powered-by"):
        inf.fallo("X-Powered-By", cab["x-powered-by"])


def recursos_del_html(html):
    """Recursos que el navegador carga solo (no los enlaces <a>)."""
    salida = []
    for tag, attrs in TAG_RECURSO.findall(html):
        valores = {}
        for nombre, v1, v2 in ATRIBUTO.findall(attrs):
            valores[nombre.lower()] = v1 or v2
        tag = tag.lower()
        if tag == "link":
            rels = set(valores.get("rel", "").lower().split())
            if not rels & REL_QUE_CARGAN:
                continue
            url = valores.get("href")
        else:
            url = valores.get("src") or valores.get("data")
            if not url and valores.get("srcset"):
                url = valores["srcset"].split(",")[0].split()[0]
        if url:
            salida.append((tag, url))
    return salida


def codigo_en_linea(html):
    avisos = []
    for m in re.finditer(r"<script\b([^>]*)>(.*?)</script>", html, re.I | re.S):
        attrs, cuerpo = m.group(1), m.group(2)
        if "src=" in attrs.lower() or not cuerpo.strip():
            continue
        if re.search(r"""type\s*=\s*["']?application/(?:ld\+)?json""", attrs, re.I):
            continue
        avisos.append("<script> en línea")
    if re.search(r"<style\b", html, re.I):
        avisos.append("<style> en línea")
    if re.search(r"""\sstyle\s*=\s*["']""", html, re.I):
        avisos.append("atributos style=")
    return sorted(set(avisos))


def es_de_fuera(url, host):
    p = urllib.parse.urlsplit(url)
    if p.scheme in ("data", "blob"):
        return False
    if url.startswith("//"):
        return p.hostname != host
    return bool(p.scheme) and p.hostname != host


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--origen", help="URL de nginx en el propio servidor, p. ej. http://127.0.0.1:8080")
    ap.add_argument("--host", default=HOST)
    ap.add_argument("--rutas", nargs="*", default=[])
    ap.add_argument("--rafaga", type=int, default=0)
    args = ap.parse_args()

    publico = not args.origen
    base = args.origen or f"https://{args.host}"
    extra = [t.strip() for t in os.environ.get("HISTORIAS_PROHIBIDAS", "").split(",") if t.strip()]
    cli = Cliente(base, args.host)
    inf = Informe()

    print(f"== {args.host} — {'desde fuera' if publico else 'contra el origen ' + base}\n")

    if publico and not comprobar_dns(inf, args.host):
        return terminar(inf)

    # 1. Páginas principales.
    paginas = {}
    for ruta in ("/", "/en/"):
        try:
            st, cab, cuerpo = cli.pedir("GET", ruta)
        except (OSError, http.client.HTTPException) as e:
            inf.fallo(f"GET {ruta}", f"sin respuesta ({type(e).__name__}: {e})")
            return terminar(inf)
        tipo = cab.get("content-type", "")
        if st == 200 and "text/html" in tipo:
            inf.ok(f"GET {ruta}", f"200 {tipo}")
            paginas[ruta] = (cab, cuerpo.decode("utf-8", "replace"))
        else:
            inf.fallo(f"GET {ruta}", f"{st} {tipo}")
    if "/" not in paginas:
        return terminar(inf)

    # 2. Cabeceras de seguridad.
    comprobar_cabeceras(inf, paginas["/"][0], publico)
    for ruta, (cab, _) in paginas.items():
        revisar_texto(inf, f"cabeceras de {ruta}", "\n".join(f"{k}: {v}" for k, v in cab.items()),
                      en_cabeceras=True, extra=extra)

    # 3. Redirección de /en sin barra: relativa o https, nunca http://…:8080.
    try:
        st, cab, _ = cli.pedir("GET", "/en")
        loc = cab.get("location", "")
        if st in (301, 302, 307, 308) and loc and ":8080" not in loc and not loc.startswith("http://"):
            inf.ok("Redirección /en → /en/", f"{st} {loc}")
        else:
            inf.fallo("Redirección /en → /en/", f"{st} Location={loc or '(ninguna)'}")
    except (OSError, http.client.HTTPException) as e:
        inf.fallo("Redirección /en → /en/", str(e))

    # 4. Métodos que no sean GET/HEAD.
    for metodo in ("POST", "PUT"):
        try:
            st, _, _ = cli.pedir(metodo, "/", cuerpo=b"x")
            if 200 <= st < 300:
                inf.fallo(f"{metodo} /", f"acepta el método ({st})")
            elif st in (403, 405):
                inf.ok(f"{metodo} /", f"rechazado ({st})")
            else:
                inf.aviso(f"{metodo} /", f"responde {st}")
        except (OSError, http.client.HTTPException) as e:
            inf.ok(f"{metodo} /", f"conexión cortada ({type(e).__name__})")

    # 5. Ficheros que no deben servirse y carpetas sin listado.
    for ruta in ("/.git/config", "/.env", "/README.md", "/scripts/", "/assets/", "/datos/"):
        try:
            st, _, cuerpo = cli.pedir("GET", ruta)
        except (OSError, http.client.HTTPException) as e:
            inf.fallo(f"GET {ruta}", str(e))
            continue
        if b"Index of" in cuerpo[:2000]:
            inf.fallo(f"GET {ruta}", "lista el contenido de la carpeta")
        elif st == 200:
            inf.fallo(f"GET {ruta}", "se sirve (200)")
        else:
            inf.ok(f"GET {ruta}", str(st))

    ruta = f"/no-existe-{secrets.token_hex(4)}"
    try:
        st, cab, cuerpo = cli.pedir("GET", ruta)
        if st == 404:
            inf.ok("Página que no existe", "404")
            revisar_texto(inf, "la página 404", cuerpo.decode("utf-8", "replace"), extra=extra)
        else:
            inf.aviso("Página que no existe", f"responde {st}: los errores no se ven")
    except (OSError, http.client.HTTPException) as e:
        inf.fallo("Página que no existe", str(e))

    # 6. Contenido: terceros, inyecciones, código en línea, menciones.
    pendientes = []
    for ruta, (_, html) in paginas.items():
        if INYECCIONES.search(html):
            inf.fallo(f"Cloudflare inyecta código en {ruta}", "apaga Rocket Loader, Email Obfuscation y "
                      "Web Analytics automático para este nombre (paso 8)")
        for problema in codigo_en_linea(html):
            inf.aviso(f"{problema} en {ruta}", "la CSP lo bloquea")
        revisar_texto(inf, ruta, html, extra=extra)
        for tag, url in recursos_del_html(html):
            if es_de_fuera(url, args.host):
                inf.fallo(f"Carga de fuera en {ruta}", f"<{tag}> {url}")
            elif not url.startswith(("data:", "blob:")):
                pendientes.append(urllib.parse.urljoin(ruta, urllib.parse.urlsplit(url).path or "/"))
    pendientes += args.rutas

    vistos = set()
    for ruta in pendientes:
        if ruta in vistos or len(vistos) >= MAX_RECURSOS:
            continue
        vistos.add(ruta)
        try:
            st, cab, cuerpo = cli.pedir("GET", ruta)
        except (OSError, http.client.HTTPException) as e:
            inf.fallo(f"GET {ruta}", str(e))
            continue
        if st != 200:
            inf.aviso(f"GET {ruta}", f"responde {st}")
            continue
        tipo = cab.get("content-type", "")
        if any(t in tipo for t in ("text/", "javascript", "json", "svg", "xml")):
            texto = cuerpo.decode("utf-8", "replace")
            limpio = revisar_texto(inf, ruta, texto, extra=extra)
            if "css" in tipo:
                for m in CSS_URL.finditer(texto):
                    url = m.group(1) or m.group(2)
                    if es_de_fuera(url, args.host):
                        limpio = False
                        inf.fallo(f"Carga de fuera en {ruta}", url)
            if limpio:
                inf.ok(f"GET {ruta}", f"200 {tipo.split(';')[0]}, sin menciones")
        else:
            inf.ok(f"GET {ruta}", f"200 {tipo.split(';')[0]}")

    # 7. Solo desde fuera: que http lleve a https.
    if publico:
        try:
            st, cab, _ = cli.pedir("GET", "/", base=f"http://{args.host}")
            loc = cab.get("location", "")
            if st in (301, 308) and loc.startswith("https://"):
                inf.ok("http → https", f"{st}")
            else:
                inf.aviso("http → https", f"responde {st} sin redirigir. Activa Always Use HTTPS (paso 8)")
        except (OSError, http.client.HTTPException) as e:
            inf.aviso("http → https", f"sin respuesta por http ({type(e).__name__})")

    # 8. Solo en el origen: otro nombre no recibe nada.
    if not publico:
        try:
            st, _, _ = cli.pedir("GET", "/", host="otro-nombre.invalid")
            inf.fallo("Otro nombre en el puerto", f"responde {st}: falta el servidor por defecto que corta")
        except (OSError, http.client.HTTPException):
            inf.ok("Otro nombre en el puerto", "conexión cortada sin respuesta")

    # 9. Límite de peticiones, si se pide.
    if args.rafaga:
        def una(_):
            try:
                return cli.pedir("HEAD", "/")[0]
            except (OSError, http.client.HTTPException):
                return 0
        with ThreadPoolExecutor(max_workers=30) as ex:
            estados = list(ex.map(una, range(args.rafaga)))
        n429 = estados.count(429)
        resumen = ", ".join(f"{e}×{estados.count(e)}" for e in sorted(set(estados)))
        if n429:
            inf.ok("Límite de peticiones", f"saltó: {resumen}")
        else:
            inf.aviso("Límite de peticiones", f"no saltó con {args.rafaga} peticiones: {resumen}")

    return terminar(inf)


def terminar(inf):
    print(f"\nResumen: {inf.cuenta('OK')} OK, {inf.cuenta('AVISO')} avisos, {inf.cuenta('FALLO')} fallos")
    return 1 if inf.cuenta("FALLO") else 0


if __name__ == "__main__":
    sys.exit(main())
