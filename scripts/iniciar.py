#!/usr/bin/env python3
"""Deja un clon recién hecho listo para trabajar: comprueba, genera lo que falta y dice qué sigue.

Uso:
  python scripts/iniciar.py --zip RUTA/transcripts.jsonl.zip      # la primera vez
  python scripts/iniciar.py                                       # después: recuerda las rutas
  python scripts/iniciar.py --comprobar                           # solo mira, no genera ni cambia nada

Opciones:
  --trabajo DIR      Carpeta de trabajo local para los intermedios (por defecto ~/stories-of-ai-trabajo).
                     Fuera del repositorio y de cualquier carpeta sincronizada (Drive, OneDrive, Dropbox).
  --rehacer          Vuelve a generar la muestra, los candidatos y los datos del front aunque ya existan.
  --sin-hook         No instala el control previo a cada commit.
  --probar-gateway   Pide la lista de modelos al gateway para ver que la dirección y la clave funcionan.

Qué hace, en orden, y lo que se salta si ya está hecho:
  1. Python 3.9 o más.
  2. Instala el control de commits (.githooks/pre-commit → scripts/revisar_commit.py), que frena
     texto de participantes, datos del dataset y claves antes de que entren en un commit.
  3. Comprueba el zip del dataset: que es el «Your thoughts on AI» v1 que usa este proyecto.
  4. Genera la muestra del piloto (piloto-profesiones/muestra_500.jsonl) y comprueba que son las
     mismas 500 entrevistas que las etiquetas del repositorio.
  5. Genera los candidatos (grafo/candidatos_fragmentos.jsonl.gz) con fragmentos.py y seleccion.py, y
     comprueba que salen idénticos a los del proyecto: si no, las claves de las voces no casan con
     grafo/descartes_prueba.json.
  6. Genera los datos de prueba del front (app/datos/prueba.*.json).
  7. Mira si están las variables del gateway. Nunca enseña sus valores.

Lo generado lleva texto de participantes: se queda en la carpeta del proyecto (el .gitignore lo deja fuera
del repositorio) o en la de trabajo. Las rutas se guardan en ajustes.local.json, que tampoco se sube.
Las claves no se guardan nunca: solo por entorno.
"""
import argparse
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile

sys.dont_write_bytecode = True
for flujo in (sys.stdout, sys.stderr):
    try:  # en una consola de verdad Python ya escribe bien; por tubería (Git Bash, registros) va mejor UTF-8
        flujo.reconfigure(errors="replace", **({} if flujo.isatty() else {"encoding": "utf-8"}))
    except (AttributeError, ValueError):
        pass

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(RAIZ, "scripts")
AJUSTES = os.path.join(RAIZ, "ajustes.local.json")
MUESTRA = os.path.join(RAIZ, "piloto-profesiones", "muestra_500.jsonl")
ETIQUETAS = os.path.join(RAIZ, "piloto-profesiones", "piloto_profesiones_500.csv")
CANDIDATOS = os.path.join(RAIZ, "grafo", "candidatos_fragmentos.jsonl.gz")
DESCARTES = os.path.join(RAIZ, "grafo", "descartes_prueba.json")
DATOS_FRONT = [os.path.join(RAIZ, "app", "datos", "prueba.%s.json" % l) for l in ("es", "en")]
TRABAJO_POR_DEFECTO = os.path.join(os.path.expanduser("~"), "stories-of-ai-trabajo")

# Lo que tiene que dar el dataset v1 (descargado el 10-dic-2026). Si cambia, avisa: con otra versión
# los candidatos salen distintos y la revisión a mano de las voces de prueba ya no vale.
ZIP_SHA256 = "2718ccd6c9d3cb48b15e22f9b19ca7c68aa46b05144bb30dce9be6a4590042e2"
CANDIDATOS_SHA256 = "7a1e554929b2973b9e0ed90dcf25e51f9f40b994f5407566f12485fec88e5316"  # sin comprimir
CANDIDATOS_N = 50957
PARTES = 4  # fragmentos.py quita duplicados dentro de cada parte: con otro número salen otros candidatos

PY = [sys.executable, "-B"]
ENTORNO_HIJOS = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")

problemas = []


def bien(texto):
    print("  ✓ " + texto)


def nota(texto):
    print("  · " + texto)


def mal(texto, arreglo=None):
    print("  ✗ " + texto)
    if arreglo:
        print("    → " + arreglo)
    problemas.append(texto)


def titulo(texto):
    print("\n" + texto)


def sha256_fichero(ruta, descomprimir=False):
    h = hashlib.sha256()
    abrir = gzip.open if descomprimir else open
    with abrir(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def rel(ruta):
    try:
        return os.path.relpath(ruta, RAIZ)
    except ValueError:
        return ruta


def dentro_de(ruta, carpeta):
    ruta, carpeta = os.path.normcase(os.path.abspath(ruta)), os.path.normcase(os.path.abspath(carpeta))
    return ruta == carpeta or ruta.startswith(carpeta.rstrip(os.sep) + os.sep)


def sincronizada(ruta):
    r = os.path.abspath(ruta).lower()
    return any(s in r for s in ("google drive", "googledrive", "gdrive", "onedrive", "dropbox", "icloud"))


def lanzar(args, registro):
    """Lanza un script del proyecto con el mismo Python; su salida va al registro, no a la pantalla."""
    with open(registro, "a", encoding="utf-8") as log:
        log.write("\n$ %s\n" % " ".join(os.path.basename(a) for a in args))
        log.flush()
        return subprocess.Popen(PY + args, cwd=RAIZ, env=ENTORNO_HIJOS, stdout=log, stderr=subprocess.STDOUT)


def esperar(procesos, que):
    fallos = [p.args for p in procesos if p.wait() != 0]
    if fallos:
        raise RuntimeError("%s ha fallado; mira el registro" % que)


# ---------- 1. Python ----------

def paso_python():
    titulo("1. Python")
    v = sys.version_info
    if v < (3, 9):
        mal("Python %d.%d: hace falta 3.9 o más" % v[:2], "instala uno más nuevo (https://www.python.org/downloads/)")
        sys.exit(1)
    bien("Python %d.%d.%d, solo librería estándar: no hay nada que instalar" % v[:3])


# ---------- 2. Git y control de commits ----------

def git(*args):
    return subprocess.run(["git", "-C", RAIZ] + list(args), capture_output=True, text=True)


def paso_git(comprobar, sin_hook):
    titulo("2. Repositorio y control de commits")
    if shutil.which("git") is None or git("rev-parse", "--is-inside-work-tree").stdout.strip() != "true":
        nota("no es un clon de git: me salto el control de commits")
        return
    fuera = [rel(r) for r in [MUESTRA, CANDIDATOS] + DATOS_FRONT + [AJUSTES]
             if git("check-ignore", "-q", rel(r)).returncode != 0]
    if fuera:
        mal("el .gitignore no deja fuera: " + ", ".join(fuera), "recupera el .gitignore del repositorio")
    else:
        bien(".gitignore deja fuera los datos con texto de participantes y los ajustes locales")
    actual = git("config", "--local", "core.hooksPath").stdout.strip()
    if actual == ".githooks":
        bien("control de commits instalado (.githooks/pre-commit)")
    elif sin_hook:
        nota("control de commits sin instalar (--sin-hook)")
    elif comprobar:
        mal("control de commits sin instalar", "python scripts/iniciar.py")
    else:
        if actual:
            nota("core.hooksPath apuntaba a %r: lo cambio a .githooks" % actual)
        git("config", "--local", "core.hooksPath", ".githooks")
        bien("control de commits instalado: git config core.hooksPath .githooks")


# ---------- 3. Dataset ----------

def paso_dataset(ajustes, zip_arg, comprobar):
    titulo("3. Dataset «Your thoughts on AI»")
    ruta = zip_arg or ajustes.get("zip") or os.environ.get("YTOA_ZIP")
    if not ruta:
        for c in (os.path.join(os.path.expanduser("~"), "Downloads", "transcripts.jsonl.zip"),
                  os.path.join(os.path.expanduser("~"), "Descargas", "transcripts.jsonl.zip")):
            if os.path.isfile(c):
                ruta = c
                nota("encontrado en " + c)
                break
    if not ruta:
        mal("no sé dónde está transcripts.jsonl.zip",
            "descárgalo de https://institute.anthropic.com/your-thoughts-on-ai/download/ y relanza con --zip RUTA")
        return None
    ruta = os.path.abspath(os.path.expanduser(ruta))
    if not os.path.isfile(ruta):
        mal("no existe " + ruta, "revisa la ruta de --zip")
        return None
    if dentro_de(ruta, RAIZ):
        mal("el zip está dentro del repositorio", "muévelo fuera: el dataset no va en esta carpeta")
    try:
        with zipfile.ZipFile(ruta) as z:
            if "transcripts.jsonl" not in z.namelist():
                mal("el zip no trae transcripts.jsonl", "¿es el fichero de descarga del dataset?")
                return None
    except zipfile.BadZipFile:
        mal("el zip está roto", "vuelve a descargarlo")
        return None
    clave = "%d:%d" % (os.path.getsize(ruta), int(os.path.getmtime(ruta)))
    huella = ajustes.get("zip_huella", {}).get(clave) if ajustes.get("zip") == ruta else None
    if not huella:
        print("  … calculando la huella del zip (unos segundos)", flush=True)
        huella = sha256_fichero(ruta)
    if huella == ZIP_SHA256:
        bien("transcripts.jsonl.zip v1, el mismo que usa el proyecto")
    else:
        mal("el zip no es la versión v1 que usa el proyecto",
            "con otra versión los candidatos salen distintos y la revisión de las voces de prueba no vale; "
            "sigue solo si es a propósito")
    if not comprobar:
        ajustes["zip"] = ruta
        ajustes["zip_huella"] = {clave: huella}
    return ruta


# ---------- 4. Muestra del piloto ----------

def ids_etiquetas():
    import csv
    with open(ETIQUETAS, encoding="utf-8") as f:
        return [fila["id"] for fila in sorted(csv.DictReader(f), key=lambda r: int(r["idx"]))]


def ids_muestra():
    with open(MUESTRA, encoding="utf-8") as f:
        return [json.loads(l)["id"] for l in f if l.strip()]


def paso_muestra(zip_ruta, trabajo, comprobar, rehacer):
    titulo("4. Muestra del piloto (500 entrevistas para el examen del modelo)")
    if os.path.isfile(MUESTRA) and not rehacer:
        pass
    elif comprobar or not zip_ruta:
        mal("falta " + rel(MUESTRA), "python scripts/iniciar.py --zip RUTA")
        return
    else:
        os.makedirs(trabajo, exist_ok=True)
        print("  … sacando la muestra con semilla (1-2 minutos)", flush=True)
        esperar([lanzar([os.path.join(SCRIPTS, "sample.py"), zip_ruta, MUESTRA, "500"], registro(trabajo))], "sample.py")
    if ids_muestra() == ids_etiquetas():
        bien(rel(MUESTRA) + ": las mismas 500 entrevistas que las etiquetas del piloto")
    else:
        mal(rel(MUESTRA) + " no coincide con piloto_profesiones_500.csv",
            "¿otra versión del dataset? Relanza con --rehacer; si sigue, el examen del paso 1 no es comparable")


# ---------- 5. Candidatos ----------

def paso_candidatos(zip_ruta, trabajo, comprobar, rehacer):
    titulo("5. Candidatos del grafo (filtro sin modelo)")
    if os.path.isfile(CANDIDATOS) and not rehacer:
        pass
    elif comprobar or not zip_ruta:
        mal("falta " + rel(CANDIDATOS), "python scripts/iniciar.py --zip RUTA")
        return
    else:
        os.makedirs(trabajo, exist_ok=True)
        log = registro(trabajo)
        print("  … filtro duro en %d partes a la vez (unos 2-3 minutos)" % PARTES, flush=True)
        t0 = time.time()
        partes = [os.path.join(trabajo, "frag_%d.jsonl" % p) for p in range(PARTES)]
        esperar([lanzar([os.path.join(SCRIPTS, "fragmentos.py"), zip_ruta, partes[p], str(p), str(PARTES)], log)
                 for p in range(PARTES)], "fragmentos.py")
        print("  … selección con cuotas por capítulo y país", flush=True)
        plano = os.path.join(trabajo, "candidatos_fragmentos.jsonl")
        esperar([lanzar([os.path.join(SCRIPTS, "seleccion.py"), trabajo, plano], log)], "seleccion.py")
        with open(plano, "rb") as f, open(CANDIDATOS, "wb") as bruto, \
                gzip.GzipFile(filename="", mode="wb", fileobj=bruto, mtime=0) as g:
            for linea in f:
                g.write(linea.rstrip(b"\r\n") + b"\n")
        nota("hecho en %d s; intermedios en %s" % (time.time() - t0, trabajo))
    h = hashlib.sha256()
    n = 0
    with gzip.open(CANDIDATOS, "rb") as f:
        for linea in f:  # la huella no depende del fin de línea (\n o \r\n)
            h.update(linea.rstrip(b"\r\n") + b"\n")
            n += 1
    if h.hexdigest() == CANDIDATOS_SHA256:
        bien("%s: %s candidatos, idénticos a los del proyecto" % (rel(CANDIDATOS), format(n, ",").replace(",", ".")))
    else:
        mal("%s: %d candidatos, pero no son los del proyecto" % (rel(CANDIDATOS), n),
            "las claves de las voces no casarán con grafo/descartes_prueba.json; ¿otra versión del dataset?")


# ---------- 6. Datos del front ----------

def paso_front(comprobar, rehacer):
    titulo("6. Datos de prueba del front")
    faltan = [r for r in DATOS_FRONT if not os.path.isfile(r)]
    if (faltan or rehacer) and not comprobar and os.path.isfile(CANDIDATOS):
        print("  … generando app/datos/prueba.es.json y prueba.en.json", flush=True)
        r = subprocess.run(PY + [os.path.join(SCRIPTS, "datos_prueba_front.py")], cwd=RAIZ, env=ENTORNO_HIJOS,
                           capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            ultima = ((r.stderr or r.stdout).strip().splitlines() or ["sin salida"])[-1]
            mal("datos_prueba_front.py ha fallado", ultima)
            return
    elif faltan:
        mal("faltan " + ", ".join(rel(r) for r in faltan), "python scripts/iniciar.py --zip RUTA")
        return
    with open(DESCARTES, encoding="utf-8") as f:
        descartes = json.load(f)
    for ruta, lengua in zip(DATOS_FRONT, ("es", "en")):
        with open(ruta, encoding="utf-8") as f:
            datos = json.load(f)
        claves = {n["k"] for n in datos["nodos"]}
        colados = claves & set(descartes.get(lengua, {}))
        if colados:
            mal("%s lleva %d voces descartadas en la revisión" % (rel(ruta), len(colados)), "relanza con --rehacer")
        else:
            bien("%s: %d voces y %d iniciadores, ninguna de las descartadas"
                 % (rel(ruta), len(datos["nodos"]), len(datos["iniciadores"])))


# ---------- 7. Gateway ----------

def paso_gateway(probar):
    titulo("7. Gateway para los pasos con modelo (solo hace falta a partir del paso 1 del plan)")
    base, clave = os.environ.get("LITELLM_BASE_URL"), os.environ.get("LITELLM_API_KEY")
    for nombre, valor in (("LITELLM_BASE_URL", base), ("LITELLM_API_KEY", clave)):
        (bien if valor else nota)("%s %s" % (nombre, "definida" if valor else "sin definir"))
    if not (base and clave):
        nota("cómo definirlas sin que la clave quede en el historial: README, «Pasos con modelo»")
        return
    if not probar:
        nota("para ver que responden: python scripts/iniciar.py --probar-gateway")
        return
    modelo = os.environ.get("MODEL", "gpt-6-sol")
    peticion = urllib.request.Request(base.rstrip("/") + "/models", headers={"Authorization": "Bearer " + clave})
    try:
        with urllib.request.urlopen(peticion, timeout=20) as r:
            ids = [m.get("id") for m in json.load(r).get("data", [])]
        bien("el gateway responde: %d modelos" % len(ids))
        (bien if modelo in ids else mal)("modelo %s %s" % (modelo, "disponible" if modelo in ids else "no está en la lista"))
    except urllib.error.HTTPError as e:
        mal("el gateway responde HTTP %d" % e.code, "revisa la clave" if e.code in (401, 403) else None)
    except (urllib.error.URLError, OSError, ValueError) as e:
        mal("no llego al gateway (%s)" % type(e).__name__, "revisa LITELLM_BASE_URL (termina en /v1)")


# ---------- Ajustes y resumen ----------

def registro(trabajo):
    return os.path.join(trabajo, "iniciar.log")


def leer_ajustes():
    try:
        with open(AJUSTES, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def main():
    ap = argparse.ArgumentParser(description="Deja un clon listo para trabajar (ver el docstring).")
    ap.add_argument("--zip", help="ruta de transcripts.jsonl.zip")
    ap.add_argument("--trabajo", help="carpeta de trabajo local (por defecto %s)" % TRABAJO_POR_DEFECTO)
    ap.add_argument("--comprobar", action="store_true", help="solo mirar: no genera ni cambia nada")
    ap.add_argument("--rehacer", action="store_true", help="volver a generar aunque exista")
    ap.add_argument("--sin-hook", action="store_true", help="no instalar el control de commits")
    ap.add_argument("--probar-gateway", action="store_true", help="pedir la lista de modelos al gateway")
    a = ap.parse_args()

    ajustes = leer_ajustes()
    trabajo = os.path.abspath(os.path.expanduser(a.trabajo or ajustes.get("trabajo") or TRABAJO_POR_DEFECTO))
    print("Proyecto: " + RAIZ)
    print("Trabajo:  " + trabajo)
    if dentro_de(trabajo, RAIZ):
        mal("la carpeta de trabajo está dentro del repositorio", "usa --trabajo con una carpeta de fuera")
        sys.exit(1)
    if sincronizada(trabajo):
        mal("la carpeta de trabajo parece sincronizada (Drive, OneDrive, Dropbox…)",
            "usa --trabajo con una carpeta local: los intermedios citan a los participantes")
        sys.exit(1)

    paso_python()
    paso_git(a.comprobar, a.sin_hook)
    zip_ruta = paso_dataset(ajustes, a.zip, a.comprobar)
    if not a.comprobar:
        ajustes["trabajo"] = trabajo
        with open(AJUSTES, "w", encoding="utf-8") as f:
            json.dump(ajustes, f, ensure_ascii=False, indent=2)
    try:
        paso_muestra(zip_ruta, trabajo, a.comprobar, a.rehacer)
        paso_candidatos(zip_ruta, trabajo, a.comprobar, a.rehacer)
        paso_front(a.comprobar, a.rehacer)
    except RuntimeError as e:
        mal(str(e), registro(trabajo))
    paso_gateway(a.probar_gateway)

    py = "python" if os.name == "nt" else "python3"
    titulo("Siguiente")
    if problemas:
        print("  Hay %d cosa(s) por arreglar (arriba, con ✗). Arréglalas y relanza este script." % len(problemas))
        sys.exit(1)
    print("  Todo en orden. Para ver la página en local:")
    print("    %s -B scripts/servir_app.py      → http://127.0.0.1:8765/" % py)
    print("  Antes de tocar datos o publicar, lee AGENTS.md (reglas de datos) y el README.")


if __name__ == "__main__":
    main()
