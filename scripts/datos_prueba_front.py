#!/usr/bin/env python3
"""Datos de PRUEBA para montar el front, sin modelo.

Uso:
  python -B scripts/datos_prueba_front.py            # escribe app/datos/prueba.es.json y prueba.en.json

Qué hace, y por qué NO se puede publicar:
- Coge candidatos en español y en inglés (sin traducir) de grafo/candidatos_fragmentos.jsonl.gz.
- Solo los de capítulo fiable (ok=1), uno por entrevista, y quita los que llevan una palabra
  con mayúscula a media frase que no esté en la lista de comunes, para esquivar nombres.
  No hay revisión con modelo ni a mano: puede colarse algún nombre.
- Quita también los que dicen «Jarvis» en la respuesta o en la pregunta (ver vetos.py).
- Si existe grafo/descartes_prueba.json (claves descartadas en una revisión, por lengua), quita esas
  voces de la selección sin sacar otras en su lugar: así lo publicado es exactamente lo revisado.
- El tono y las aristas del grafo son heurísticos (palabras clave y etiquetas), no embeddings.
- Los iniciadores salen de los capítulos 1 y 2 por puntuación heurística, sin curar.
- Las cifras del cierre sí son reales: salen de agregados_etiquetas.json, con la regla de
  no enseñar ningún cruce con menos de 50 entrevistas.

El texto de las entrevistas es dato: aquí solo se copia, nunca se interpreta.
El formato de salida es el contrato con el front (ver app/LEEME.md); los datos buenos
del pipeline tendrán que salir con este mismo formato.
"""

import gzip
import hashlib
import json
import os
import random
import re
import sys
from collections import Counter, defaultdict
from datetime import date

sys.dont_write_bytecode = True  # sin __pycache__ en la carpeta sincronizada con Drive
from vetos import vetado

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANDIDATOS = os.path.join(RAIZ, "grafo", "candidatos_fragmentos.jsonl.gz")
AGREGADOS = os.path.join(RAIZ, "agregados_etiquetas.json")
SALIDA = os.path.join(RAIZ, "app", "datos")
DESCARTES = os.path.join(RAIZ, "grafo", "descartes_prueba.json")

SEMILLA = 20261211
POR_CAPITULO = 100
INICIADORES = 40
ARISTAS = 3
MIN_CELDA = 50

QLABEL = {1: "The last thing they used AI for", 2: "Their most memorable moment with AI",
          3: "A time AI made something better", 4: "A time AI made something worse",
          5: "What they won't use AI for, or are uneasy about", 6: "What they'd like AI to help change",
          7: "What they wouldn't want AI to change", 8: "What they'd want Anthropic to do",
          9: "Anything else they wanted to share"}

LATAM = {"MX", "AR", "CO", "CL", "PE", "EC", "VE", "BO", "PY", "UY", "CR", "PA", "DO", "GT", "HN",
         "SV", "NI", "CU", "PR"}

# Palabras con mayúscula que no delatan a nadie: asistentes, productos de uso masivo,
# días, meses, países grandes. Lo demás con mayúscula a media frase descarta el fragmento.
COMUNES = set("""
IA AI I I'm I've I'd I'll Claude Anthropic ChatGPT GPT OpenAI Gemini Google Copilot Microsoft Apple
Excel Word PowerPoint WhatsApp Python JavaScript SQL Internet Wikipedia YouTube LLM LLMs API PDF
Dios God OK Ok Okay Mr Ms Dr
Monday Tuesday Wednesday Thursday Friday Saturday Sunday January February March April May June July
August September October November December English Spanish
España Spain México Mexico Argentina Colombia Chile Perú Peru Latinoamérica Europa Europe America
Estados Unidos United States US USA UK EEUU
""".split())

TONO = {
    "es": {
        "neg": ["mal", "error", "equivoc", "frustr", "miedo", "preocup", "problema", "peor", "falló",
                "inventó", "invent", "mintió", "perdí", "triste", "enfad", "molest", "peligr", "riesgo",
                "daño", "no funcion", "incorrect", "falso", "falsa", "alucin", "ansiedad", "depend"],
        "pos": ["ayudó", "me ayuda", "increíble", "genial", "mejor", "encant", "feliz", "logré", "pude",
                "aprendí", "útil", "fácil", "rápid", "sorprend", "maravill", "gracias", "salvó",
                "resolv", "alivio", "emocion"],
    },
    "en": {
        "neg": ["wrong", "error", "mistake", "frustrat", "afraid", "scared", "worr", "problem", "worse",
                "fail", "made up", "hallucinat", "lied", "lost", "sad", "angry", "annoy", "danger",
                "risk", "harm", "didn't work", "incorrect", "false", "anxi", "dependen"],
        "pos": ["helped", "amazing", "incredible", "great", "better", "love", "happy", "managed to",
                "learned", "useful", "easy", "quick", "surpris", "wonderful", "thank", "saved",
                "solved", "relief", "excit"],
    },
}

ES_ETIQUETAS = {
    "AI products": "Productos de IA",
    "AI products and behavior": "Productos de IA y cómo se comportan",
    "AI under human control": "IA bajo control humano",
    "AI's nature and meaning": "Qué es la IA y qué significa",
    "AI's place in society": "El lugar de la IA en la sociedad",
    "Arts, culture and media": "Arte, cultura y medios",
    "Authenticity": "Autenticidad",
    "Bad judgment or tone": "Mal criterio o mal tono",
    "Better health and science": "Mejor salud y ciencia",
    "Better learning": "Aprender mejor",
    "Better-informed decisions": "Decisiones mejor informadas",
    "Business and careers": "Negocios y carrera profesional",
    "Business and governance": "Empresas y gobernanza",
    "Climate and infrastructure": "Clima e infraestructuras",
    "Creativity and play": "Creatividad y juego",
    "Culture and media": "Cultura y medios",
    "Develop AI more safely": "Desarrollar la IA con más seguridad",
    "Direction and impact of AI": "El rumbo y el impacto de la IA",
    "Documents and writing": "Documentos y escritura",
    "Education": "Educación",
    "Education and learning": "Educación y aprendizaje",
    "Facts and figures": "Datos y cifras",
    "Fairer opportunity": "Oportunidades más justas",
    "Fairness": "Equidad",
    "False information": "Información falsa",
    "Government and military": "Gobierno y ejército",
    "Government and politics": "Gobierno y política",
    "Harm to jobs and reputation": "Daño al trabajo y a la reputación",
    "Harm to others": "Daño a otras personas",
    "Harm to thinking and wellbeing": "Daño al pensamiento y al bienestar",
    "Harmful or illicit content": "Contenido dañino o ilícito",
    "Harms and safeguards": "Riesgos y salvaguardas",
    "Health and wellbeing": "Salud y bienestar",
    "Health care": "Sanidad",
    "Health, money and legal questions": "Salud, dinero y asuntos legales",
    "Help people and society": "Ayudar a la gente y a la sociedad",
    "Home and daily life": "Casa y vida diaria",
    "Honest, accountable power": "Un poder honesto y que rinda cuentas",
    "Human connection": "La conexión humana",
    "Human control": "El control humano",
    "Human dignity": "La dignidad humana",
    "Human skills and thinking": "Capacidades y pensamiento humanos",
    "Improve Claude's responses": "Mejorar las respuestas de Claude",
    "Improve access to it": "Mejorar el acceso",
    "Justice and safety": "Justicia y seguridad",
    "Keep things as they are": "Que todo siga como está",
    "Learning and research": "Aprender e investigar",
    "Less drudgery": "Menos tareas pesadas",
    "Letting AI decide or act alone": "Dejar que la IA decida o actúe sola",
    "Lost time and access": "Tiempo y acceso perdidos",
    "Meaningful work": "Un trabajo con sentido",
    "Money and admin": "Dinero y papeleo",
    "More AI in society": "Más IA en la sociedad",
    "Natural environment": "El medio natural",
    "Not following the request": "No hacer lo que se le pide",
    "Other": "Otros temas",
    "Own writing and ideas": "La escritura y las ideas propias",
    "Personal and inner life": "La vida personal e interior",
    "Personal freedom": "La libertad personal",
    "Poor or broken work": "Trabajo mal hecho o roto",
    "Privacy": "La privacidad",
    "Relationships": "Las relaciones",
    "Rethink company direction": "Replantear el rumbo de la empresa",
    "Safer, more peaceful world": "Un mundo más seguro y en paz",
    "Safety": "La seguridad",
    "Science and technology": "Ciencia y tecnología",
    "Sharing private and sensitive data": "Compartir datos privados y sensibles",
    "Smoother services": "Servicios más ágiles",
    "Society and AI": "Sociedad e IA",
    "Software and automation": "Software y automatización",
    "Speed up development and remove restrictions": "Acelerar el desarrollo y quitar restricciones",
    "Stability": "La estabilidad",
    "Tasks they do themselves": "Tareas que prefieren hacer por sí mismos",
    "The natural course of life": "El curso natural de la vida",
    "Thinking and values": "Pensamiento y valores",
    "Thinking for ourselves": "Pensar por nosotros mismos",
    "Tradition": "La tradición",
    "Truth": "La verdad",
    "Visual and audio media": "Imagen, vídeo y audio",
    "Wellbeing and relationships": "Bienestar y relaciones",
    "Work and livelihoods": "Trabajo y sustento",
    "Work and the economy": "Trabajo y economía",
}


def clave(id_, turno):
    return hashlib.sha1(f"{id_}#{turno}".encode("utf-8")).hexdigest()[:8]


MAYUS = re.compile(r"(?<![.!?¿¡:;\n\"«(])\s+([A-ZÁÉÍÓÚÑ][\w'’]+)")


def tiene_nombres(texto):
    for m in MAYUS.finditer(texto):
        palabra = m.group(1).strip("'’")
        if palabra not in COMUNES:
            return True
    return False


def tono(texto, lengua):
    t = texto.lower()
    neg = sum(t.count(p) for p in TONO[lengua]["neg"])
    pos = sum(t.count(p) for p in TONO[lengua]["pos"])
    if pos - neg >= 2:
        return "pos"
    if neg - pos >= 2:
        return "neg"
    if pos and neg:
        return "mix"
    return "neu"


def cargar_candidatos(lengua):
    por_cap = defaultdict(list)
    vistos = set()
    with gzip.open(CANDIDATOS, "rt", encoding="utf-8") as f:
        for linea in f:
            d = json.loads(linea)
            if d["l"] != lengua or not d["ok"] or d["id"] in vistos:
                continue
            if tiene_nombres(d["t"]) or vetado(d["t"], d.get("q")):
                continue
            vistos.add(d["id"])
            por_cap[d["ch"]].append(d)
    return por_cap


def estadisticas(ag, traducir):
    """Por capítulo y etiqueta de primer nivel: % global, España y Latinoamérica hispanohablante."""
    n = ag["n"]
    paises = ag["country"]
    n_es = paises.get("ES", 0)
    n_la = sum(v for c, v in paises.items() if c in LATAM)
    cap_de = {q: ch for ch, q in QLABEL.items()}
    cuenta = defaultdict(lambda: {"g": 0, "es": 0, "la": 0})
    for k, v in ag["ctag"].items():
        pais, q, _lista, etiqueta = k.split("\t")
        ch = cap_de.get(q)
        if not ch:
            continue
        celda = cuenta[(ch, etiqueta)]
        celda["g"] += v
        if pais == "ES":
            celda["es"] += v
        elif pais in LATAM:
            celda["la"] += v
    salida = defaultdict(dict)
    for (ch, etiqueta), c in cuenta.items():
        if c["g"] < MIN_CELDA:
            continue
        salida[str(ch)][etiqueta] = {
            "nombre": traducir(etiqueta),
            "g": round(100 * c["g"] / n, 1),
            "es": round(100 * c["es"] / n_es, 1) if c["es"] >= MIN_CELDA else None,
            "la": round(100 * c["la"] / n_la, 1) if c["la"] >= MIN_CELDA else None,
        }
    return salida, {"n": n, "paises": len([c for c in paises if not c.startswith("X")]),
                    "idiomas": len(ag["lang"]), "n_es": n_es, "n_la": n_la}


def generar(lengua, ag):
    rnd = random.Random(f"{SEMILLA}-{lengua}")
    por_cap = cargar_candidatos(lengua)
    descartes = set()
    if os.path.exists(DESCARTES):
        with open(DESCARTES, encoding="utf-8") as f:
            descartes = set(json.load(f).get(lengua, {}))

    nodos = []
    por_cap_sel = {}
    for ch in range(1, 10):
        lista = sorted(por_cap[ch], key=lambda d: -d["s"])[: POR_CAPITULO * 3]
        elegidos = rnd.sample(lista, min(POR_CAPITULO, len(lista)))
        por_cap_sel[ch] = []
        for d in elegidos:
            if clave(d["id"], d["i"]) in descartes:
                continue  # el sorteo ya está hecho: quitar no cambia qué otras salen
            etiquetas = sorted({t[1][0] for t in d["tags"] if t and t[1]})
            nodo = {"k": clave(d["id"], d["i"]), "ch": ch, "pais": d["c"], "lengua": lengua,
                    "pregunta": d["q"], "texto": d["t"], "tono": tono(d["t"], lengua),
                    "etiquetas": etiquetas, "prof": None, "_s": d["s"],
                    # calidad 0-1: con qué gusto se lee. Aquí, la puntuación heurística (0,1-5,1) escalada;
                    # con los datos buenos saldrá de lo que puntúe Sol (ini y solo).
                    "calidad": round(min(1.0, d["s"] / 5.1), 2)}
            nodos.append(nodo)
            por_cap_sel[ch].append(nodo)

    # Aristas hacia el capítulo siguiente.
    opuesto = {"pos": {"neg", "mix"}, "neg": {"pos"}, "mix": {"pos", "neg"}, "neu": {"neg", "mix"}}
    aristas = {}
    for ch in range(1, 9):
        siguientes = por_cap_sel[ch + 1]
        for nodo in por_cap_sel[ch]:
            et = set(nodo["etiquetas"])
            igual = [s for s in siguientes if et & set(s["etiquetas"]) and s["tono"] == nodo["tono"]]
            if len(igual) < ARISTAS:
                igual += [s for s in siguientes if et & set(s["etiquetas"]) and s not in igual]
            contra = [s for s in siguientes if s["tono"] in opuesto[nodo["tono"]]]
            pais = [s for s in siguientes if s["pais"] != nodo["pais"]]
            def elegir(lista):
                lista = list({s["k"]: s for s in lista}.values())
                return [s["k"] for s in rnd.sample(lista, min(ARISTAS, len(lista)))]
            aristas[nodo["k"]] = {"igual": elegir(igual), "contra": elegir(contra), "pais": elegir(pais)}

    inicio = [n for n in nodos if n["ch"] in (1, 2) and 250 <= len(n["texto"]) <= 650]
    inicio.sort(key=lambda n: (-(n["ch"] == 2), -n["_s"]))
    iniciadores = [n["k"] for n in inicio[:INICIADORES]]
    for n in nodos:
        del n["_s"]

    traducir = (lambda e: ES_ETIQUETAS.get(e, e)) if lengua == "es" else (lambda e: e)
    stats, totales = estadisticas(ag, traducir)

    claves = Counter(n["k"] for n in nodos)
    assert max(claves.values()) == 1, "claves repetidas"
    return {
        "meta": {"version": f"prueba-{date.today().isoformat()}", "prueba": True, "lengua": lengua,
                 "aviso": ("Datos de prueba revisados, sin traducir y sin la selección final." if descartes
                           else "Datos de prueba sin revisar ni traducir. No publicar."),
                 "totales": totales},
        "nodos": nodos,
        "aristas": aristas,
        "iniciadores": iniciadores,
        "estadisticas": stats,
    }


def main():
    with open(AGREGADOS, encoding="utf-8") as f:
        ag = json.load(f)
    faltan = sorted({k.split("\t")[3] for k in ag["ctag"]} - set(ES_ETIQUETAS))
    if faltan:
        print("AVISO: etiquetas sin traducir al español:", faltan, file=sys.stderr)
    os.makedirs(SALIDA, exist_ok=True)
    for lengua in ("es", "en"):
        datos = generar(lengua, ag)
        ruta = os.path.join(SALIDA, f"prueba.{lengua}.json")
        with open(ruta, "w", encoding="utf-8", newline="\n") as f:
            json.dump(datos, f, ensure_ascii=False, separators=(",", ":"))
        n = datos["nodos"]
        sin = sum(1 for v in datos["aristas"].values() if not (v["igual"] or v["contra"] or v["pais"]))
        print(f"{lengua}: {len(n)} nodos, {len(datos['iniciadores'])} iniciadores, "
              f"{len(datos['aristas'])} con aristas ({sin} sin salida), "
              f"tonos {dict(Counter(x['tono'] for x in n))}, "
              f"países {len({x['pais'] for x in n})}, {os.path.getsize(ruta) // 1024} KB")


if __name__ == "__main__":
    main()
