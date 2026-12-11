"""Selección con cuotas sobre los fragmentos que pasan el filtro duro.
uso: seleccion.py DIR_TRABAJO salida.jsonl
Cuotas: por capítulo y país (150 en España y Latinoamérica hispanohablante, 100 en los diez países con más entrevistas, 50 en el resto), máx. 2 fragmentos por entrevista."""
import json, sys, glob, os, collections, random, hashlib, re
work, out = sys.argv[1], sys.argv[2]
HISP = set("ES MX AR CO CL PE EC BO DO GT CR PY UY PA SV HN NI VE PR CU XE".split())
BIG = set("US JP BR IN DE FR KR IT GB CA".split())  # países con más de 4.000 entrevistas
CAP_HISP, CAP_BIG, CAP_REST, PER_INTERVIEW = 150, 100, 50, 2
rnd = random.Random(20261211)
rows = []; seen = set(); total = 0
for p in sorted(glob.glob(os.path.join(work, "frag_[0-9].jsonl"))):
    for line in open(p, encoding="utf-8"):
        total += 1
        r = json.loads(line)
        h = hashlib.md5(re.sub(r"\W+", "", r["t"].lower()).encode()).digest()[:8]
        if h in seen: continue
        seen.add(h); r["_k"] = (-r["ok"], -r["s"], rnd.random()); rows.append(r)
rows.sort(key=lambda r: r["_k"])
cap = collections.Counter(); per = collections.Counter(); sel = []
for r in rows:
    c = r["c"] or "--"; key = (r["ch"], c)
    if cap[key] >= (CAP_HISP if c in HISP else CAP_BIG if c in BIG else CAP_REST) or per[r["id"]] >= PER_INTERVIEW: continue
    cap[key] += 1; per[r["id"]] += 1; del r["_k"]; sel.append(r)
rnd.shuffle(sel)
with open(out, "w", encoding="utf-8", newline="\n") as o:  # LF también en Windows: así sale idéntico en cualquier sistema
    for r in sel: o.write(json.dumps(r, ensure_ascii=False) + "\n")
C = collections.Counter
print("pasan filtro duro", total, "| unicos", len(rows), "| seleccionados", len(sel), "| entrevistas", len(per), "| paises", len({r["c"] for r in sel}))
print("capitulo:", sorted(C(r["ch"] for r in sel).items()))
print("idioma:", C(r["l"] for r in sel).most_common(14))
print("pais top:", C(r["c"] for r in sel).most_common(16))
print("capitulo fiable (ok=1): %.1f%%" % (100 * sum(r["ok"] for r in sel) / len(sel)))
chars = sum(len(r["t"]) + len(r["q"]) for r in sel); print("caracteres totales texto+pregunta:", chars, "| media por fragmento", chars // len(sel))
