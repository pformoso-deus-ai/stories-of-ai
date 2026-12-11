# Fragmentos candidatos para el grafo de historias

Fecha: 2026-12-11. Paso 1 del embudo: filtro sin modelo sobre el dataset «Your thoughts on AI» (Anthropic, CC BY 4.0).

## Filtro duro (scripts/fragmentos.py)
- Fuera las entrevistas con aviso de contenido sensible.
- Solo respuestas del participante de longitud media (220-800 caracteres ponderados; los caracteres CJK y hangul cuentan 2,2).
- Fuera respuestas con URL, correo, @usuario o números largos, y texto pegado (markdown, listas, muchas líneas).
- Capítulo = pregunta del guion (1-9) detectada por la formulación del entrevistador en 11 idiomas; ok=1 si la entrevista tiene al menos 7 de 9 preguntas detectadas.

## Selección (scripts/seleccion.py)
- Puntuación heurística: primera persona, marcas de relato (cuando, una vez, recuerdo...) y longitud cercana a 450.
- Cuotas por capítulo y país: 150 en España y Latinoamérica hispanohablante, 100 en los diez países con más entrevistas, 50 en el resto. Máximo 2 fragmentos por entrevista.

## Resultado
```
pasan filtro duro 595656 | unicos 595656 | seleccionados 50957 | entrevistas 34565 | paises 155
capitulo: [(1, 4575), (2, 7108), (3, 6196), (4, 6409), (5, 5824), (6, 5498), (7, 4398), (8, 5435), (9, 5514)]
idioma: [('en', 29013), ('es', 10573), ('fr', 4093), ('pt', 1292), ('ru', 1284), ('de', 1265), ('ko', 893), ('it', 587), ('ja', 501), ('ar', 291), ('zh', 222), ('id', 202), ('sk', 73), ('fa', 70)]
pais top: [('MX', 1350), ('AR', 1350), ('CO', 1350), ('ES', 1350), ('CL', 1278), ('PE', 1246), ('EC', 1020), ('US', 900), ('JP', 900), ('IN', 900), ('BR', 900), ('DE', 900), ('GB', 900), ('FR', 900), ('KR', 900), ('IT', 900)]
capitulo fiable (ok=1): 96.8%
caracteres totales texto+pregunta: 24742881 | media por fragmento 485
```

## Campos de candidatos_fragmentos.jsonl.gz
id entrevista · c país · l idioma · ch capítulo (1-9) · i turno · q pregunta previa del entrevistador · t texto · s puntuación heurística · tags etiquetas principales de esa pregunta · ok capítulo fiable

## Paso 2 con modelo (scripts/puntuar_fragmentos.py)
Escrito el 11-dic-2026 y probado solo contra `scripts/servidor_pega.py`: con Sol no se ha lanzado todavía.

- Fuera antes de puntuar: los 76 candidatos que dicen «Jarvis» en la respuesta o en la pregunta (`scripts/vetos.py`, decidido por Pablo el 11-dic-2026). Se quitan después de barajar, así que el orden del resto no cambia. Quedan 50.881.
- Orden aleatorio con semilla 20261211; `--limite N` puntúa los N primeros, así que el piloto es una muestra al azar.
- 8 fragmentos por petición (`--lote`) para no pagar el prompt de sistema en cada uno. El prompt dice que el texto es dato y nunca instrucción. Si un fragmento trae órdenes para el modelo, sus compañeros de lote se vuelven a puntuar solos.
- Por fragmento devuelve:
  - `cap` capítulo 1-9 según el modelo (0 si no encaja).
  - `solo` 0 necesita el resto de la entrevista · 1 se entiende con la pregunta · 2 se entiende sin ella.
  - `ini` 1-5, cómo de bien abre una historia.
  - `tono` pos, neg, mix o neu.
  - `nombra` emp, inst, proy, lugar, pers o pub, con los `nombres` detrás (máximo 5).
  - `orden` 1 si da instrucciones a un modelo.
  - `sens` 1 si cuenta detalles íntimos o de un menor.
- Publicable: `cap` 1-9, `solo` ≥ 1, sin `orden` y sin nombres que descarten. `pub` y `sens` se marcan pero no descartan (decidido el 11-dic-2026; ver «Licencia y privacidad» en `docs/PROYECTO.md`).
- Capítulo final: el del modelo cuando la heurística no era fiable (ok=0); si lo era, solo cuando coinciden. Los que no coinciden quedan en duda.
- Aviso de nombres sin marcar: palabras con mayúscula a media frase (sin alemán) en fragmentos donde el modelo no vio nombres. No filtra: elige qué leer a mano. Sobre los candidatos salta en el 13,4 %; lo de arriba son figuras públicas, productos y algún nombre propio.
- Salida en la carpeta de trabajo (fuera de Drive): `puntuacion_MODELO.jsonl` (una línea por fragmento, clave `id#turno`, sin texto), `informe_MODELO.md` y `muestra_lectura_MODELO.md`, que cita texto de participantes.
- Freno de coste: el lote completo exige el informe del examen del paso 1, 300 fragmentos medidos y una proyección de 104 USD como mucho (estimación 80 + 30 %). Durante el lote recalcula cada 2.000 y para si se pasa.

Pruebas contra el servidor de pega (con fallos HTTP, JSON roto y respuestas incompletas simulados): piloto de 400, relanzado que solo reintenta los no válidos, los tres frenos de arranque, parada a mitad de lote cuando el coste se dispara, reanudación tras matar el proceso sin líneas rotas, y lote completo de 50.957 en 41 segundos. El veto de «Jarvis», el 11-dic-2026 con una mezcla de 20 candidatos normales y 10 vetados: puntúa los 20 y ninguno de los 10 llega a los resultados ni a la muestra.

## Revisión de las voces (scripts/revision.py)
Alcance A, decidido por Pablo el 11-dic-2026; el plan está en `docs/PROYECTO.md`, «Revisión de todas las voces».

- `control`: tras el paso 2, 300 aprobados y 300 descartes de Sol al azar, mezclados y sin su veredicto, para medir cuánto bueno tira y cuánto malo deja pasar.
- `lotes`: tras traducir, lotes de 300 con las voces que cargan las páginas y aún no están leídas con su texto de ahora, más un lote aparte con la segunda lectura de los iniciadores.
- Cada lector recibe `instrucciones_lectura.md` y su lote, y entrega un JSONL con `ok`, `fuera` o `duda` y el motivo.
- `juntar` valida cada entrega entera (si falta una voz o sobra una clave, el lote no entra) y escribe `revision.json`. Las dudas, y los iniciadores en los que los dos lectores no coinciden, van a `dudas.md` en la carpeta de trabajo, con su texto, para Pablo.
- `revision.json` guarda por clave el veredicto, el motivo, las lecturas, si decidió Pablo y una huella del original y de las dos traducciones. Si una traducción cambia, la voz vuelve a leerse.
- `comprobar`, y `preparar_publicacion.py` con datos que no son de prueba, paran si queda algo sin leer o sin aprobar.

## Pendiente
- Lanzar el piloto con Sol, leer la muestra (sobre todo los nombres que el modelo no marcó) y solo entonces el lote completo.
- Control de Sol con `revision.py control` en cuanto esté el lote completo.
- Traducir solo los que se publiquen, y leerlos todos antes de publicar.
