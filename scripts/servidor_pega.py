#!/usr/bin/env python3
"""Servidor de pega compatible con /v1/chat/completions, para probar los scripts sin gastar.
uso: servidor_pega.py PUERTO [--fallos 0.03] [--rotos 0.02] [--salida 45] [--cache 0.5]

Entiende las tres peticiones de los scripts (puntuar fragmentos, profesión, traducción) y responde con valores
deterministas sacados de un hash del texto. Simula errores HTTP 500 (--fallos), JSON roto o incompleto (--rotos),
tokens de salida por fragmento (--salida) y la fracción de peticiones con el prompt de sistema en caché (--cache).
Solo escucha en 127.0.0.1. Exige cabecera Authorization, pero no comprueba su valor.
"""
import argparse, hashlib, json, random, re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FRAG = re.compile(r'<excerpt key="(\w+)"[^>]*>.*?<answer>(.*?)</answer>', re.S)
FAM = ["SW", "BIZ", "STU", "LEG", "SCI", "EDU", "SRV", "CRE", "NOW", "HEA", "OTH", "UNK"]


def h(s, n):
    return int(hashlib.md5(s.encode()).hexdigest()[:8], 16) % n


def puntua(k, t):
    nombra = ["pers"] if h(t, 7) == 0 else ["lugar", "emp"] if h(t, 23) == 0 else ["pub"] if h(t, 31) == 0 else []
    return {"k": k, "cap": h(t, 10), "solo": h(t + "s", 3), "ini": 1 + h(t + "i", 5), "tono": ["pos", "neg", "mix", "neu"][h(t, 4)],
            "nombra": nombra, "nombres": ["Nombre"] * len(nombra), "orden": int(h(t + "o", 100) == 0), "sens": int(h(t + "x", 9) == 0)}


class H(BaseHTTPRequestHandler):
    def log_message(self, *x):
        pass

    def responde(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b)))
        self.end_headers(); self.wfile.write(b)

    def do_POST(self):
        a = self.server.a
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        if not self.headers.get("Authorization", "").startswith("Bearer "):
            return self.responde(401, {"error": "sin clave"})
        if random.random() < a.fallos:
            return self.responde(500, {"error": "fallo simulado"})
        sysm, user = body["messages"][0]["content"], body["messages"][1]["content"]
        frags = FRAG.findall(user)
        if frags:
            items = [puntua(k, t) for k, t in frags]
            if random.random() < a.rotos and len(items) > 1:
                items.pop()  # se deja un fragmento sin respuesta
            content, n = json.dumps({"items": items}), len(items)
        elif "occupation family" in sysm:
            content, n = json.dumps({"family": FAM[h(user, len(FAM))], "evidence": "IE-"[h(user, 3)]}), 1
        else:
            content, n = json.dumps({"es": "[es] " + user[:80], "en": "[en] " + user[:80]}), 1
        if random.random() < a.rotos:
            content = content[: len(content) // 2]  # JSON cortado
        pin = (len(sysm) + len(user)) // 4
        cached = len(sysm) // 4 if random.random() < a.cache else 0
        self.responde(200, {"choices": [{"message": {"role": "assistant", "content": content}}],
                            "usage": {"prompt_tokens": pin, "completion_tokens": a.salida * n,
                                      "prompt_tokens_details": {"cached_tokens": cached}}})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("puerto", type=int)
    ap.add_argument("--fallos", type=float, default=0.03)
    ap.add_argument("--rotos", type=float, default=0.02)
    ap.add_argument("--salida", type=int, default=45, help="tokens de salida por fragmento")
    ap.add_argument("--cache", type=float, default=0.5)
    a = ap.parse_args()
    s = ThreadingHTTPServer(("127.0.0.1", a.puerto), H)
    s.a = a
    print("servidor de pega en http://127.0.0.1:%d/v1" % a.puerto, flush=True)
    s.serve_forever()
