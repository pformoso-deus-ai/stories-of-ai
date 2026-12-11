# Piloto: ¿se puede inferir la profesión en "Your thoughts on AI"?

Fecha: 2026-12-11. Dataset: Anthropic, "Your thoughts on AI" v1 (CC BY 4.0), `transcripts.jsonl.zip`.

## Método
- Muestra aleatoria de 500 entrevistas (semilla 20261211) entre las 182.288 sin aviso de contenido sensible. Todos los idiomas.
- Clasificación hecha por Claude leyendo un extracto por entrevista: la primera respuesta + hasta 3 ventanas de texto alrededor de menciones a trabajo/estudios (`scripts/show_batch.py`).
- Una familia por entrevista, o UNK. Evidencia: E = dice su ocupación; I = se deduce de un contexto laboral claro ("mis alumnos", "el código de mi empresa").
- Regla conservadora: programar o crear sin contexto laboral = UNK. Trabaja pero no se sabe en qué = UNK.
- Control: 12 UNK al azar releídas con el texto completo; ninguna daba una familia clara.

## Familias
SW software, datos y TI · BIZ negocio, dirección, ventas, marketing, consultoría · STU estudiantes ·
LEG legal, finanzas y administración · SCI ingeniería, arquitectura y ciencia · EDU docencia ·
SRV oficios, servicios y logística · CRE creativos y medios · NOW sin empleo actual (jubilados, buscando trabajo) ·
HEA salud · OTH otras · UNK no se sabe

## Resultado
- Con familia: 252/500 = 50,4 % (IC95 46-55 %). Explícita 15,4 %, implícita 35,0 %.
- Patrón regex sobre la misma muestra: 22/500 = 4,4 %.
- SW 13,2 % · BIZ 12,6 % · STU 6,8 % · LEG 5,2 % · SCI 4,4 % · EDU 2,0 % · SRV 1,8 % · CRE 1,6 % · NOW 1,2 % · HEA 1,0 % · OTH 0,6 %.
- De 189 entrevistas cuyo último uso fue software, 56 son profesionales de software, 50 de otra familia y 83 sin familia.

## Límites
- Un solo clasificador, sin segunda revisión humana. La parte implícita (35 %) es la que hay que validar a mano.
- Familias por debajo del 2 % tienen menos de 10 casos en la muestra.
- `piloto_profesiones_500.csv`: idx, id, country, language, family, evidence, regex_hit, uses_software.
