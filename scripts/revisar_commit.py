#!/usr/bin/env python3
"""Control previo a cada commit: frena lo que no puede entrar en el repositorio.

Lo lanza .githooks/pre-commit (lo instala scripts/iniciar.py). También se puede lanzar a mano:
  python scripts/revisar_commit.py            # revisa lo que está en el índice (git add)

Frena el commit si algún fichero del índice:
  - es de un tipo que solo puede llevar datos: .jsonl, .jsonl.gz, .zip, app/datos/*.json, .env, ajustes.local.json;
  - es una nota privada (*.local.md: el servidor y las rutas de la máquina de Pablo);
  - tiene la forma de una entrevista del dataset (turnos con "role" y "text");
  - tiene la forma de una voz o un candidato (campos "texto" o "t" con frases largas);
  - parece una clave (sk-…, ghp_…, claves privadas, LITELLM_API_KEY con valor);
  - pesa más de 5 MB.

Si algo tiene que entrar de verdad (por ejemplo, los datos finales del front cuando se decida), se cambia
esta regla y el .gitignore a propósito, en el mismo commit, y se explica en el mensaje. Saltarse el control
con --no-verify no es la forma.
"""
import re
import subprocess
import sys

sys.dont_write_bytecode = True
for flujo in (sys.stdout, sys.stderr):
    try:  # en una consola de verdad Python ya escribe bien; por tubería (Git Bash, registros) va mejor UTF-8
        flujo.reconfigure(errors="replace", **({} if flujo.isatty() else {"encoding": "utf-8"}))
    except (AttributeError, ValueError):
        pass

MAX_BYTES = 5 * 1024 * 1024
ESTE = "scripts/revisar_commit.py"

RUTAS = [
    (re.compile(r"\.jsonl(\.gz)?$", re.I), "fichero de datos .jsonl"),
    (re.compile(r"\.zip$", re.I), "zip (¿el dataset?)"),
    (re.compile(r"^app/datos/[^/]+\.json$"), "datos del front: llevan texto de participantes"),
    (re.compile(r"(^|/)\.env(\.|$)"), "fichero .env"),
    (re.compile(r"(^|/)ajustes\.local\.json$"), "ajustes locales"),
    (re.compile(r"\.local\.md$", re.I), "notas privadas: el servidor y las rutas de la máquina de Pablo"),
]

# Las comillas se parten para que este fichero no se frene a sí mismo.
Q = '"'
CONTENIDO = [
    (re.compile(Q + r"role" + Q + r"\s*:\s*" + Q + r"(?:user|assistant)" + Q + r"\s*,\s*" + Q + r"text" + Q + r"\s*:"),
     "forma de entrevista del dataset (turnos con role y text)"),
    (re.compile(Q + r"texto" + Q + r"\s*:\s*" + Q + r"[^" + Q + r"]{60,}"), "forma de voz del front (campo texto con frases)"),
    (re.compile(Q + r"t" + Q + r"\s*:\s*" + Q + r"[^" + Q + r"]{60,}"), "forma de candidato (campo t con frases)"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"), "clave con forma sk-…"),
    (re.compile(r"\b(?:ghp|gho|ghs|ghu)_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{30,}"), "token de GitHub"),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"), "token de Slack"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "clave de AWS"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE" + r" KEY-----"), "clave privada"),
    (re.compile(r"LITELLM_API_KEY\s*[:=]\s*[" + Q + r"']?(?![.…<$%{(\[])[A-Za-z0-9_\-]{12,}"), "LITELLM_API_KEY con valor"),
]


def git(*args, binario=False):
    r = subprocess.run(["git"] + list(args), capture_output=True)
    if r.returncode != 0:
        sys.exit("revisar_commit: git %s ha fallado: %s" % (args[0], r.stderr.decode("utf-8", "replace").strip()))
    return r.stdout if binario else r.stdout.decode("utf-8", "replace")


def main():
    rutas = [r for r in git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z").split("\0") if r]
    frenos = []
    for ruta in rutas:
        for rx, motivo in RUTAS:
            if rx.search(ruta):
                frenos.append((ruta, motivo))
        tam = int(git("cat-file", "-s", ":" + ruta).strip() or 0)
        if tam > MAX_BYTES:
            frenos.append((ruta, "pesa %.1f MB (máximo 5)" % (tam / 1048576)))
            continue
        if ruta == ESTE:
            continue
        contenido = git("show", ":" + ruta, binario=True)
        if b"\0" in contenido[:8000]:
            continue  # binario (fuentes): no se lee
        texto = contenido.decode("utf-8", "replace")
        for rx, motivo in CONTENIDO:
            m = rx.search(texto)
            if m:
                linea = texto.count("\n", 0, m.start()) + 1
                frenos.append(("%s:%d" % (ruta, linea), motivo))
    if not frenos:
        return 0
    print("\n✗ Commit frenado: esto no puede entrar en el repositorio (AGENTS.md, «Reglas de datos»).\n", file=sys.stderr)
    for donde, motivo in frenos:
        print("  %s — %s" % (donde, motivo), file=sys.stderr)
    print("\n  Sácalo del índice con: git restore --staged RUTA", file=sys.stderr)
    print("  Si es un falso positivo, cuéntalo y ajusta scripts/revisar_commit.py en el mismo commit.\n", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
