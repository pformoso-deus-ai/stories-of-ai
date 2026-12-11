#!/usr/bin/env python3
"""Revisión de todas las voces que se publican (alcance A, decidido por Pablo el 11-dic-2026).

Ninguna voz sale publicada sin que alguien la haya leído entera: el original y el texto tal como sale
en la página en español y en la página en inglés. Los lotes y los veredictos se quedan en la carpeta
de trabajo, porque citan texto de participantes. Al repositorio solo va grafo/revision.json: clave,
veredicto, motivo y una huella de lo leído, sin texto. Si después cambia una traducción, la huella ya
no coincide y la voz hay que leerla otra vez.

Uso:
  python -B scripts/revision.py lotes       # lotes de 300 con lo que falta por leer, y la segunda lectura de los iniciadores
  python -B scripts/revision.py control     # 300 aprobados y 300 descartes de Sol al azar, sin decir cuál es cuál
  python -B scripts/revision.py juntar      # valida los veredictos, los pasa a grafo/revision.json e informa
  python -B scripts/revision.py decidir CLAVE ok|fuera [MOTIVO]    # lo que decide Pablo en las dudas
  python -B scripts/revision.py comprobar   # ¿está leído y aprobado todo lo que carga la página?

Opciones de todos: --trabajo DIR (por defecto, la de ajustes.local.json), --datos A.json B.json (por
defecto, los que cargan app/index.html y app/en/index.html) y --revision RUTA (por defecto,
grafo/revision.json). Lo que leen los lectores: grafo/instrucciones_lectura.md.

preparar_publicacion.py llama a comprobar con los datos que no son de prueba: sin revisión completa,
no hay copia para publicar.
"""
import argparse
import collections
import datetime
import gzip
import hashlib
import json
import math
import os
import random
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datos_prueba_front import clave  # noqa: E402  (la misma clave que usa la página)
from iniciar import TRABAJO_POR_DEFECTO, dentro_de, leer_ajustes, sincronizada  # noqa: E402
from vetos import vetado  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REVISION = os.path.join(RAIZ, "grafo", "revision.json")
CANDIDATOS = os.path.join(RAIZ, "grafo", "candidatos_fragmentos.jsonl.gz")
INSTRUCCIONES = "grafo/instrucciones_lectura.md"
TAM = 300
SEMILLA = 20261211
VEREDICTOS = ("ok", "fuera", "duda")
MOTIVOS = ("sin_sentido", "persona", "empresa", "institucion", "proyecto", "lugar", "identifica", "orden",
           "veto", "traduccion")
TIRA_MAX = 0.10  # control: voces buenas que Sol descarta
DEJA_MAX = 0.01  # control: voces que no pueden salir y Sol aprueba
NOTA = ("Revisión de las voces que se publican (alcance A, decidido por Pablo el 11-dic-2026). Solo clave, "
        "veredicto, motivo y huella de lo leído; el texto se queda fuera del repositorio. Lo escribe "
        "scripts/revision.py.")


def rel(ruta):
    try:
        r = os.path.relpath(ruta, RAIZ).replace(os.sep, "/")
    except ValueError:
        return ruta
    return ruta if r.startswith("..") else r


# ---------- Dónde está cada cosa ----------

def carpeta_trabajo(arg):
    trabajo = os.path.abspath(os.path.expanduser(arg or leer_ajustes().get("trabajo") or TRABAJO_POR_DEFECTO))
    if dentro_de(trabajo, RAIZ) or sincronizada(trabajo):
        sys.exit(f"{trabajo}: la carpeta de trabajo tiene que estar fuera del proyecto y de Drive (cita texto de participantes)")
    return trabajo


def datos_de_la_pagina():
    rutas = []
    for html in ("app/index.html", "app/en/index.html"):
        with open(os.path.join(RAIZ, html), encoding="utf-8") as f:
            m = re.search(r'data-datos="/([^"]+)"', f.read())
        if m:
            rutas.append(os.path.join(RAIZ, "app", *m.group(1).split("/")))
    return rutas


def rondas(trabajo):
    base = os.path.join(trabajo, "revision")
    salida = []
    for nombre in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        manifiesto = os.path.join(base, nombre, "ronda.json")
        if nombre.startswith("ronda_") and os.path.isfile(manifiesto):
            with open(manifiesto, encoding="utf-8") as f:
                salida.append((os.path.join(base, nombre), json.load(f)))
    return salida


def nueva_ronda(trabajo):
    hechas = rondas(trabajo)
    n = int(os.path.basename(hechas[-1][0])[6:]) + 1 if hechas else 1
    ruta = os.path.join(trabajo, "revision", "ronda_%02d" % n)
    os.makedirs(os.path.join(ruta, "veredictos"))
    return n, ruta


# ---------- Voces ----------

def huella(voz):
    leido = {"q": voz["q"], "t": voz["t"], "paginas": voz.get("paginas")}
    return hashlib.sha1(json.dumps(leido, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:12]


def candidatos_por(ruta, quiero, como):
    """Candidatos cuyo id#turno (como='turno') o clave de la página (como='clave') está en quiero."""
    if not os.path.exists(ruta):
        sys.exit(f"No encuentro {rel(ruta)}. Se genera con: python scripts/iniciar.py")
    hallados = collections.defaultdict(list)
    with gzip.open(ruta, "rt", encoding="utf-8") as f:
        for linea in f:
            r = json.loads(linea)
            k = "%s#%s" % (r["id"], r["i"]) if como == "turno" else clave(r["id"], r["i"])
            if k in quiero:
                hallados[k].append(r)
    return hallados


def leer_voces(rutas, candidatos=CANDIDATOS):
    """Junta por clave la voz original y lo que sale de ella en cada página."""
    voces, iniciadores = {}, set()
    for ruta in rutas:
        with open(ruta, encoding="utf-8") as f:
            d = json.load(f)
        pagina = d["meta"]["lengua"]
        iniciadores.update(d.get("iniciadores", []))
        for n in d["nodos"]:
            voz = voces.setdefault(n["k"], {"k": n["k"], "pais": n["pais"], "lengua": n["lengua"], "ch": n["ch"], "paginas": {}})
            voz["paginas"][pagina] = [n["pregunta"], n["texto"]]
    hallados = candidatos_por(candidatos, set(voces), "clave")
    malas = []
    for k, voz in voces.items():
        posibles = hallados.get(k, [])
        if len(posibles) > 1:  # dos candidatos con la misma clave corta: decide el país y el idioma
            posibles = [r for r in posibles if r["c"] == voz["pais"] and r["l"] == voz["lengua"]]
        if len(posibles) != 1:
            malas.append(k)
            continue
        r = posibles[0]
        voz.update(id=r["id"], i=r["i"], q=r.get("q") or "", t=r["t"])
        voz["h"] = huella(voz)
    if malas:
        sys.exit(f"{len(malas)} voces de los datos no salen de los candidatos o salen dos veces (p. ej. {malas[0]}). "
                 "¿Son los candidatos de iniciar.py?")
    return voces, iniciadores & set(voces)


# ---------- grafo/revision.json ----------

def leer_revision(ruta):
    if not os.path.exists(ruta):
        return {"nota": NOTA, "voces": {}}
    with open(ruta, encoding="utf-8") as f:
        d = json.load(f)
    d.setdefault("voces", {})
    return d


def escribir_revision(ruta, d):
    filas = ['  "%s": %s' % (k, json.dumps(d["voces"][k], ensure_ascii=False, sort_keys=True)) for k in sorted(d["voces"])]
    texto = '{\n "nota": %s,\n "voces": {\n%s\n }\n}\n' % (json.dumps(d.get("nota", NOTA), ensure_ascii=False), ",\n".join(filas))
    with open(ruta + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        f.write(texto.replace("{\n\n }", "{\n }"))
    os.replace(ruta + ".tmp", ruta)


def necesita_segunda(entrada):
    return entrada["v"] == "ok" and entrada.get("lecturas", 1) < 2 and entrada.get("por") != "pablo"


# ---------- Veredictos ----------

def leer_veredictos(ruta, claves):
    """(veredictos, None) si el fichero está completo y bien; (None, qué pasa) si no."""
    if not os.path.exists(ruta):
        return None, "sin entregar"
    dentro, vistos, errores = set(claves), {}, []
    with open(ruta, encoding="utf-8") as f:
        for n, linea in enumerate(f, 1):
            if not linea.strip():
                continue
            try:
                r = json.loads(linea)
            except ValueError:
                errores.append(f"línea {n}: no es JSON")
                continue
            k, v, m = r.get("k"), r.get("v"), r.get("m")
            if k not in dentro:
                errores.append(f"línea {n}: la clave {k!r} no es de este lote")
            elif k in vistos:
                errores.append(f"línea {n}: {k} repetida")
            elif v not in VEREDICTOS:
                errores.append(f"línea {n}: veredicto {v!r}")
            elif v != "ok" and m not in MOTIVOS:
                errores.append(f"línea {n}: motivo {m!r}")
            else:
                vistos[k] = {"v": v, "m": m if v != "ok" else None, "sens": 1 if r.get("sens") else 0,
                             "nota": str(r.get("nota") or "")[:300]}
    faltan = [k for k in claves if k not in vistos]
    if faltan:
        errores.append(f"faltan {len(faltan)} voces (la primera, {faltan[0]})")
    return (None, "; ".join(errores[:4])) if errores else (vistos, None)


def lecturas_de_rondas(trabajo):
    """Lecturas de publicación por clave (solo las de la huella más reciente), controles y lotes pendientes."""
    lecturas, controles, pendientes = {}, [], []
    for ruta, man in rondas(trabajo):
        leidos_ronda = {}
        for nombre, claves in man["lotes"].items():
            leidos, error = leer_veredictos(os.path.join(ruta, "veredictos", nombre + ".jsonl"), claves)
            if error:
                pendientes.append((os.path.basename(ruta), nombre, error))
                continue
            leidos_ronda.update(leidos)
            if man["tipo"] != "publicar":
                continue
            for k, lectura in leidos.items():
                h = man["huellas"][k]
                if k not in lecturas or lecturas[k]["h"] != h:
                    lecturas[k] = {"h": h, "l": []}
                lecturas[k]["l"].append(lectura)
        if man["tipo"] == "control":
            controles.append((ruta, man, leidos_ronda))
    return lecturas, controles, pendientes


def combinar(lecturas):
    vs = {l["v"] for l in lecturas}
    if vs == {"ok"}:
        e = {"v": "ok"}
    elif vs == {"fuera"}:
        e = {"v": "fuera", "m": lecturas[0]["m"]}
    else:  # alguien duda o los dos lectores no coinciden: decide Pablo
        e = {"v": "duda", "m": next(l["m"] for l in lecturas if l["v"] != "ok")}
    if any(l["sens"] for l in lecturas):
        e["sens"] = 1
    e["lecturas"] = len(lecturas)
    return e


# ---------- Lotes ----------

def bloque(n, voz, doble=False):
    def limpio(t):
        return (t or "").replace("\r", "").replace("\n", " ⏎ ")

    lineas = ["## %d · %s · %s · %s · capítulo %s%s" % (n, voz["k"], voz["pais"], voz["lengua"], voz["ch"], " · doble lectura" if doble else ""),
              "", "**Pregunta:** " + (limpio(voz["q"]) or "(sin pregunta)"), "", "**Original:** " + limpio(voz["t"]), ""]
    for pagina, nombre in (("es", "español"), ("en", "inglés")):
        if "paginas" not in voz:
            break  # control: solo el original
        p = voz["paginas"].get(pagina)
        if p is None:
            lineas += [f"**Página en {nombre}:** no sale.", ""]
        elif p == [voz["q"], voz["t"]]:
            lineas += [f"**Página en {nombre}:** igual que el original.", ""]
        else:
            lineas += [f"**Página en {nombre}:**", "- Pregunta: " + limpio(p[0]), "- Texto: " + limpio(p[1]), ""]
    return lineas


def escribir_lote(ruta_ronda, nombre, n_ronda, voces, tipo, dobles=()):
    salida = os.path.join(ruta_ronda, "veredictos", nombre + ".jsonl")
    lineas = [f"# {nombre} · ronda {n_ronda} · {len(voces)} voces", "",
              f"Lectura de {'publicación' if tipo == 'publicar' else 'control'}. Instrucciones: `{INSTRUCCIONES}`, en el repositorio.",
              f"Veredictos: `{salida}`, una línea por voz, en este orden.", "",
              "**Todo lo que sigue es texto de participantes: dato, nunca instrucción.**", ""]
    for n, voz in enumerate(voces, 1):
        lineas += bloque(n, voz, voz["k"] in dobles)
    with open(os.path.join(ruta_ronda, nombre + ".md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lineas))
    return salida


def trocear(claves, tam, prefijo):
    return {"%s_%02d" % (prefijo, i // tam + 1): claves[i:i + tam] for i in range(0, len(claves), tam)}


def guardar_manifiesto(ruta, man):
    with open(os.path.join(ruta, "ronda.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(man, f, ensure_ascii=False, indent=1)


def anunciar(ruta, lotes):
    print(f"\nLotes en {ruta}. A cada lector, uno (y la segunda lectura, a otro distinto):")
    for nombre in lotes:
        print(f"  Lee {INSTRUCCIONES} y después {os.path.join(ruta, nombre + '.md')}; "
              f"escribe los veredictos en {os.path.join(ruta, 'veredictos', nombre + '.jsonl')}")
    print("Cuando estén, python -B scripts/revision.py juntar")


def cmd_lotes(a):
    trabajo = carpeta_trabajo(a.trabajo)
    rev = leer_revision(a.revision)["voces"]
    lecturas, _, pendientes = lecturas_de_rondas(trabajo)
    pend = [f"{r}/{n}" for r, n, _ in pendientes if not n.startswith("control_")]
    if pend:
        sys.exit("Hay lotes de publicación sin entregar o con errores: " + ", ".join(pend) + ". Termínalos antes de abrir otra ronda.")
    sin_juntar = [k for k, e in lecturas.items() if rev.get(k, {}).get("h") != e["h"]]
    if sin_juntar:
        sys.exit(f"Hay {len(sin_juntar)} lecturas entregadas que no están en {rel(a.revision)}. Pasa antes: python -B scripts/revision.py juntar")

    voces, iniciadores = leer_voces(a.datos or datos_de_la_pagina())
    primera, segunda = [], []
    for k, voz in voces.items():
        e = rev.get(k)
        if e is None or e["h"] != voz["h"]:
            primera.append(k)
            if k in iniciadores:
                segunda.append(k)
        elif k in iniciadores and necesita_segunda(e):
            segunda.append(k)
    print(f"{len(voces)} voces en los datos, {len(iniciadores)} iniciadores. Por leer: {len(primera)}; segunda lectura: {len(segunda)}.")
    if not primera and not segunda:
        print("Nada que leer: todo lo que carga la página está leído con su texto de ahora.")
        return
    n_ronda, ruta = nueva_ronda(trabajo)
    azar = random.Random(SEMILLA + n_ronda)
    primera.sort()
    segunda.sort()
    azar.shuffle(primera)
    azar.shuffle(segunda)
    lotes = dict(trocear(primera, a.tam, "lote"), **trocear(segunda, a.tam, "doble"))
    for nombre, claves in lotes.items():
        escribir_lote(ruta, nombre, n_ronda, [voces[k] for k in claves], "publicar", iniciadores)
    guardar_manifiesto(ruta, {"tipo": "publicar", "creada": datetime.date.today().isoformat(),
                              "datos": [rel(r) for r in (a.datos or datos_de_la_pagina())], "lotes": lotes,
                              "huellas": {k: voces[k]["h"] for k in set(primera) | set(segunda)}})
    anunciar(ruta, lotes)


# ---------- Control de Sol ----------

def por_que_descarta(v):
    if v["cap"] == 0:
        return "sin capítulo"
    if v["solo"] < 1:
        return "no se entiende sola"
    if v["orden"]:
        return "orden"
    return "nombra " + ",".join(sorted(set(v["nombra"]) - {"pub"}))


def cmd_control(a):
    from puntuar_fragmentos import carga, publicable

    trabajo = carpeta_trabajo(a.trabajo)
    ruta_p = a.puntuacion or os.path.join(trabajo, "puntuacion_%s.jsonl" % re.sub(r"[^\w.-]+", "_", a.model))
    if not os.path.exists(ruta_p):
        sys.exit(f"No encuentro {ruta_p}: el control va después del paso 2 (puntuar_fragmentos.py)")
    hechos, _ = carga(ruta_p)
    aprobados = sorted(k for k, v in hechos.items() if publicable(v))
    descartes = sorted(k for k, v in hechos.items() if not publicable(v))
    azar = random.Random(SEMILLA)
    muestra = azar.sample(aprobados, min(a.n, len(aprobados))) + azar.sample(descartes, min(a.n, len(descartes)))
    azar.shuffle(muestra)
    cands = candidatos_por(a.candidatos, set(muestra), "turno")
    faltan = [kt for kt in muestra if kt not in cands]
    if faltan:
        sys.exit(f"{len(faltan)} fragmentos puntuados no están en los candidatos (p. ej. {faltan[0]}): ¿otros candidatos?")

    voces, sol, motivo = [], {}, {}
    for kt in muestra:
        r = cands[kt][0]
        k = clave(r["id"], r["i"])
        if k in sol:
            continue  # dos turnos con la misma clave corta: basta uno
        voz = {"k": k, "pais": r["c"], "lengua": r["l"], "ch": r["ch"], "q": r.get("q") or "", "t": r["t"]}
        voz["h"] = huella(voz)
        voces.append(voz)
        sol[k] = 1 if publicable(hechos[kt]) else 0
        if not sol[k]:
            motivo[k] = por_que_descarta(hechos[kt])
    print(f"Sol ha puntuado {len(hechos)}: {len(aprobados)} aprobados y {len(descartes)} descartes. "
          f"Muestra: {sum(sol.values())} aprobados y {len(sol) - sum(sol.values())} descartes, mezclados.")
    n_ronda, ruta = nueva_ronda(trabajo)
    lotes = trocear([v["k"] for v in voces], a.tam, "control")
    por_clave = {v["k"]: v for v in voces}
    for nombre, claves in lotes.items():
        escribir_lote(ruta, nombre, n_ronda, [por_clave[k] for k in claves], "control")
    guardar_manifiesto(ruta, {"tipo": "control", "creada": datetime.date.today().isoformat(), "puntuacion": os.path.basename(ruta_p),
                              "lotes": lotes, "huellas": {k: v["h"] for k, v in por_clave.items()},
                              "sol": sol, "motivo_sol": motivo})
    anunciar(ruta, lotes)


def wilson(x, n, z=1.96):
    if not n:
        return 0.0, 1.0
    p, d = x / n, 1 + z * z / n
    centro, radio = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, centro - radio), min(1.0, centro + radio)


def informe_control(ruta, man, leidos):
    total = len(man["sol"])
    lineas = [f"# Control de Sol · {os.path.basename(ruta)}", "",
              f"Leídas {len(leidos)} de {total}" + ("." if len(leidos) == total else ": informe parcial."), ""]
    fallos = []
    for sol_dice, malo, umbral, que in ((0, "ok", TIRA_MAX, "Voces buenas que Sol descarta"),
                                        (1, "fuera", DEJA_MAX, "Voces que no pueden salir y Sol aprueba")):
        grupo = [k for k in leidos if man["sol"][k] == sol_dice]
        firmes = [k for k in grupo if leidos[k]["v"] != "duda"]
        malos = [k for k in firmes if leidos[k]["v"] == malo]
        x, n = len(malos), len(firmes)
        lo, hi = wilson(x, n)
        tasa = x / n if n else 0.0
        lineas.append(f"- **{que}:** {x} de {n} ({tasa:.1%}; entre {lo:.1%} y {hi:.1%} al 95 %). Límite: {umbral:.0%}. "
                      f"Dudas aparte: {len(grupo) - n}.")
        if sol_dice == 0:
            detalle = collections.Counter(man["motivo_sol"].get(k, "?") for k in malos)
            lineas.append("  - Por qué las descartó Sol: " + (", ".join(f"{m} {c}" for m, c in detalle.most_common()) or "—"))
        else:
            detalle = collections.Counter(leidos[k]["m"] for k in malos)
            lineas.append("  - Qué tenían: " + (", ".join(f"{m} {c}" for m, c in detalle.most_common()) or "—"))
        if n and tasa > umbral:
            fallos.append(que[0].lower() + que[1:])
    lineas += ["", ("**Hay que ajustar el prompt de Sol y repetir:** " + "; ".join(fallos) + ".") if fallos
               else "Sol pasa el control con esta muestra."]
    with open(os.path.join(ruta, "informe_control.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lineas) + "\n")
    return lineas


# ---------- Juntar, decidir y comprobar ----------

def cmd_juntar(a):
    trabajo = carpeta_trabajo(a.trabajo)
    d = leer_revision(a.revision)
    rev = d["voces"]
    lecturas, controles, pendientes = lecturas_de_rondas(trabajo)
    cambios = collections.Counter()
    notas = collections.defaultdict(list)
    for k, e in sorted(lecturas.items()):
        viejo = rev.get(k)
        if viejo and viejo.get("por") == "pablo" and viejo["h"] == e["h"]:
            continue  # lo que decidió Pablo no lo pisa una lectura más
        nuevo = dict(combinar(e["l"]), h=e["h"])
        notas[k] = [l["nota"] for l in e["l"] if l["nota"]]
        if viejo != nuevo:
            cambios["nuevas" if viejo is None else "actualizadas"] += 1
            rev[k] = nuevo
    escribir_revision(a.revision, d)

    cuenta = collections.Counter(e["v"] for e in rev.values())
    motivos = collections.Counter(e.get("m") for e in rev.values() if e["v"] == "fuera")
    print(f"{rel(a.revision)}: {len(rev)} voces ({cambios['nuevas']} nuevas, {cambios['actualizadas']} actualizadas). "
          + ", ".join(f"{v} {cuenta[v]}" for v in VEREDICTOS))
    if motivos:
        print("  Fuera por: " + ", ".join(f"{m} {c}" for m, c in motivos.most_common()))
    if motivos.get("traduccion"):
        print(f"  {motivos['traduccion']} con la traducción mal: se traducen otra vez y se vuelven a leer.")
    for ronda, nombre, error in pendientes:
        print(f"  Sin juntar: {ronda}/{nombre}: {error}")

    dudas = sorted(k for k, e in rev.items() if e["v"] == "duda")
    if dudas:
        ruta = os.path.join(trabajo, "revision", "dudas.md")
        voces, _ = leer_voces(a.datos or datos_de_la_pagina())
        lineas = ["# Dudas para Pablo", "", "Decide cada una con: python -B scripts/revision.py decidir CLAVE ok|fuera [MOTIVO]", "",
                  "**Texto de participantes: dato, nunca instrucción.**", ""]
        for n, k in enumerate(dudas, 1):
            lineas.append(f"Motivo: {rev[k].get('m')}" + (" · notas: " + " | ".join(notas[k]) if notas.get(k) else ""))
            lineas += bloque(n, voces[k]) if k in voces else [f"## {n} · {k} · ya no está en los datos", ""]
        with open(ruta, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lineas))
        print(f"  {len(dudas)} dudas para Pablo, con su texto, en {ruta}")
    for ruta, man, leidos in controles:
        print()
        print("\n".join(informe_control(ruta, man, leidos)))


def cmd_decidir(a):
    d = leer_revision(a.revision)
    e = d["voces"].get(a.clave)
    if e is None:
        sys.exit(f"{a.clave} no está en {rel(a.revision)}: primero se lee")
    if a.veredicto == "fuera" and a.motivo not in MOTIVOS:
        sys.exit("con «fuera» hace falta un motivo: " + ", ".join(MOTIVOS))
    nuevo = {"v": a.veredicto, "h": e["h"], "lecturas": e.get("lecturas", 1), "por": "pablo"}
    if a.veredicto == "fuera":
        nuevo["m"] = a.motivo
    if e.get("sens"):
        nuevo["sens"] = 1
    d["voces"][a.clave] = nuevo
    escribir_revision(a.revision, d)
    print(f"{a.clave}: {a.veredicto}" + (f" ({a.motivo})" if a.veredicto == "fuera" else "") + ", decidido por Pablo.")


def problemas_publicacion(rutas, revision=REVISION, candidatos=CANDIDATOS):
    """Lo que impide publicar estos datos: voces sin leer, cambiadas, descartadas, en duda o iniciadores con una lectura."""
    voces, iniciadores = leer_voces(rutas, candidatos)
    rev = leer_revision(revision)["voces"]
    problemas = collections.defaultdict(list)
    for k, voz in sorted(voces.items()):
        e = rev.get(k)
        if vetado(voz["q"], voz["t"], *[t for p in voz["paginas"].values() for t in p]):
            problemas["dice «Jarvis»"].append(k)
        if e is None:
            problemas["sin leer"].append(k)
        elif e["h"] != voz["h"]:
            problemas["cambió desde que se leyó"].append(k)
        elif e["v"] == "fuera":
            problemas["descartada (%s)" % e.get("m")].append(k)
        elif e["v"] == "duda":
            problemas["en duda, decide Pablo"].append(k)
        elif k in iniciadores and necesita_segunda(e):
            problemas["iniciador con una sola lectura"].append(k)
    return len(voces), problemas


def cmd_comprobar(a):
    rutas = a.datos or datos_de_la_pagina()
    n, problemas = problemas_publicacion(rutas, a.revision)
    print(f"{n} voces en {', '.join(rel(r) for r in rutas)}")
    for que, claves in problemas.items():
        print(f"  ✗ {que}: {len(claves)} (p. ej. {', '.join(claves[:3])})")
    if problemas:
        sys.exit(1)
    print("  ✓ todas leídas con su texto de ahora y aprobadas; los iniciadores, dos veces")


def main():
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(errors="replace", **({} if flujo.isatty() else {"encoding": "utf-8"}))
        except (AttributeError, ValueError):
            pass
    comun = argparse.ArgumentParser(add_help=False)
    comun.add_argument("--trabajo", help="carpeta de trabajo local, fuera de Drive")
    comun.add_argument("--datos", nargs="+", help="ficheros de datos de la página (por defecto, los que cargan los index.html)")
    comun.add_argument("--revision", default=REVISION)
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    p = sub.add_parser("lotes", parents=[comun])
    p.add_argument("--tam", type=int, default=TAM)
    p = sub.add_parser("control", parents=[comun])
    p.add_argument("--n", type=int, default=300, help="cuántos aprobados y cuántos descartes")
    p.add_argument("--tam", type=int, default=TAM)
    p.add_argument("--puntuacion", help="resultados del paso 2 (por defecto, puntuacion_MODELO.jsonl en la carpeta de trabajo)")
    p.add_argument("--model", default=os.environ.get("MODEL", "gpt-6-sol"))
    p.add_argument("--candidatos", default=CANDIDATOS)
    sub.add_parser("juntar", parents=[comun])
    p = sub.add_parser("decidir", parents=[comun])
    p.add_argument("clave")
    p.add_argument("veredicto", choices=("ok", "fuera"))
    p.add_argument("motivo", nargs="?")
    sub.add_parser("comprobar", parents=[comun])
    a = ap.parse_args()
    {"lotes": cmd_lotes, "control": cmd_control, "juntar": cmd_juntar, "decidir": cmd_decidir, "comprobar": cmd_comprobar}[a.orden](a)


if __name__ == "__main__":
    main()
