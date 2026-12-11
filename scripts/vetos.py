"""Palabras que sacan un fragmento de lo publicable, sea cual sea el contexto.

Jarvis: casi siempre es el asistente de Iron Man, pero no sale. Decidido por Pablo el 11-dic-2026:
fuera, sin mirar el contexto. Se busca en la respuesta y en la pregunta del entrevistador, que a veces
repite la palabra. Incluye las grafías en japonés, coreano, ruso y chino.

Lo usan puntuar_fragmentos.py (no se pagan) y datos_prueba_front.py; la curación tendrá que usarlo también.
"""
import re

VETADAS = re.compile(r"(?i)jarvis|ジャービス|자비스|джарвис|贾维斯")


def vetado(*textos):
    return any(VETADAS.search(t or "") for t in textos)
