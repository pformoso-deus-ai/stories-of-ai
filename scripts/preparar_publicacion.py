#!/usr/bin/env python3
"""Prepara una copia de app/ lista para publicar.

Uso:
  python -B scripts/preparar_publicacion.py SALIDA      # SALIDA: carpeta nueva, fuera de Drive

Por qué hace falta: en producción todo lo que cuelga de /assets/ se sirve con caché de un año e
«immutable», y Cloudflare también lo guarda. Si una versión nueva cambia app.js sin cambiarle el
nombre, los lectores seguirían recibiendo el viejo. Así que app.js, app.css y fuentes.css salen con
una huella de su contenido en el nombre (app.3f9a1c2b7d.js) y los HTML se reescriben para pedirlos
así. Los HTML no se cachean, de modo que cada versión pide justo sus ficheros.

Además deja fuera lo que no se sirve (LEEME.md, ficheros ocultos, desktop.ini) y comprueba que todo
lo que piden los HTML existe en la copia. Las fuentes no llevan huella: su contenido no cambia.

Con datos que no son de prueba, antes de copiar nada exige que todas sus voces estén leídas y
aprobadas en grafo/revision.json, con el texto que llevan ahora (scripts/revision.py comprobar).

Después se sube al servidor como versión nueva (ver despliegue/LEEME.md, «Versiones nuevas»).
"""
import hashlib
import json
import os
import re
import shutil
import sys

sys.dont_write_bytecode = True
for flujo in (sys.stdout, sys.stderr):
    try:  # por tubería (Git Bash) Windows escribe en cp1252 y la flecha de los cambios no cabe
        flujo.reconfigure(errors="replace", **({} if flujo.isatty() else {"encoding": "utf-8"}))
    except (AttributeError, ValueError):
        pass

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(RAIZ, "app")
CON_HUELLA = ["assets/app.js", "assets/app.css", "assets/fuentes.css"]
FUERA = re.compile(r"(^|/)(\.[^/]*|desktop\.ini|[^/]*\.md)$", re.I)
PIDE = re.compile(r"""(?:href|src)="(/[^"#?]*)\"""")


def revision_completa():
    """Para si algún fichero de datos de verdad (no de prueba) lleva voces sin leer o sin aprobar."""
    carpeta = os.path.join(APP, "datos")
    reales = []
    for nombre in sorted(os.listdir(carpeta)) if os.path.isdir(carpeta) else []:
        if nombre.endswith(".json"):
            with open(os.path.join(carpeta, nombre), encoding="utf-8") as f:
                if not json.load(f).get("meta", {}).get("prueba"):
                    reales.append(os.path.join(carpeta, nombre))
    if not reales:
        return
    from revision import problemas_publicacion

    n, problemas = problemas_publicacion(reales)
    if problemas:
        sys.exit("La revisión de las voces no está completa (scripts/revision.py comprobar):\n  "
                 + "\n  ".join(f"{que}: {len(claves)}" for que, claves in problemas.items()))
    print(f"Revisión: las {n} voces de los datos están leídas y aprobadas")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    salida = os.path.abspath(sys.argv[1])
    if os.path.exists(salida):
        sys.exit(f"{salida} ya existe: usa una carpeta nueva")
    if salida.startswith(os.path.abspath(RAIZ)):
        sys.exit("la copia va fuera de la carpeta del proyecto (que se sincroniza con Drive)")
    revision_completa()

    copiados = []
    for base, _, ficheros in os.walk(APP):
        for nombre in ficheros:
            rel = os.path.relpath(os.path.join(base, nombre), APP).replace(os.sep, "/")
            if FUERA.search(rel):
                continue
            destino = os.path.join(salida, rel)
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            shutil.copy2(os.path.join(APP, rel), destino)
            copiados.append(rel)

    cambios = {}
    for rel in CON_HUELLA:
        ruta = os.path.join(salida, rel)
        with open(ruta, "rb") as f:
            huella = hashlib.sha256(f.read()).hexdigest()[:10]
        raiz_nombre, ext = os.path.splitext(rel)
        nuevo = f"{raiz_nombre}.{huella}{ext}"
        os.rename(ruta, os.path.join(salida, nuevo))
        cambios["/" + rel] = "/" + nuevo

    htmls = [r for r in copiados if r.endswith(".html")]
    faltan = []
    for rel in htmls:
        ruta = os.path.join(salida, rel)
        with open(ruta, encoding="utf-8") as f:
            texto = f.read()
        for viejo, nuevo in cambios.items():
            texto = texto.replace(f'"{viejo}"', f'"{nuevo}"')
        with open(ruta, "w", encoding="utf-8", newline="\n") as f:
            f.write(texto)
        for pedido in PIDE.findall(texto):
            destino = pedido.lstrip("/")
            if pedido.endswith("/"):
                destino += "index.html"
            if not os.path.isfile(os.path.join(salida, destino)):
                faltan.append(f"{rel} pide {pedido}")
        datos = re.search(r'data-datos="([^"]+)"', texto)
        if datos and not os.path.isfile(os.path.join(salida, datos.group(1).lstrip("/"))):
            faltan.append(f"{rel} carga {datos.group(1)}")

    if faltan:
        shutil.rmtree(salida)
        sys.exit("Falta en la copia (no se deja nada a medias):\n  " + "\n  ".join(faltan))

    for viejo, nuevo in cambios.items():
        print(f"{viejo} → {nuevo}")
    total = sum(os.path.getsize(os.path.join(b, n)) for b, _, fs in os.walk(salida) for n in fs)
    print(f"{len(copiados)} ficheros, {total // 1024} KB en {salida}")


if __name__ == "__main__":
    main()
