# app/ — el front de «2026 en IA. Crea tu historia.»

Página estática, sin servidor y sin dependencias. Es lo que acaba servido como estático (ver `despliegue/LEEME.md`).

**Estado a 11-dic-2026:** funciona de principio a fin con **datos de prueba**, y está publicada como vista previa en `https://historias.pabloformoso.com/` (versión `prueba-20261211c`), a petición de Pablo. Las voces de prueba están revisadas pero sin traducir ni curar, y la página lo avisa con una franja naranja.

**Revisión de las voces de prueba (11-dic-2026):** seis revisores (Claude) leyeron enteras las 1.800 voces con la regla de nombres de `docs/PROYECTO.md`. Descartaron 83: 68 porque no se entienden solas, 4 por nombrar a una persona, 2 por una institución, 1 por un proyecto, 3 porque podrían identificar a alguien y 5 por llevar órdenes para el modelo. Las claves y el motivo están en `grafo/descartes_prueba.json`; el generador las quita sin sacar otras en su lugar. Quedan 867 voces en español y 850 en inglés. Una pasada propia con expresiones («me llamo», «is called», URL, @, números largos) solo dio falsas alarmas.

## Qué hay

| Ruta | Qué es |
|---|---|
| `index.html`, `en/index.html` | Español en `/`, inglés en `/en/`. Mismo esqueleto: folio, portada, «Antes de leer» (límites arriba), los dos modos, la historia, el cierre y la atribución CC BY 4.0. |
| `404.html`, `estilo.css` | La página de error de la provisional, con su hoja. |
| `assets/app.js` | Todo el comportamiento (módulo ES, sin librerías). Lee el JSON de `data-datos` del `<body>`. |
| `assets/app.css` | Paleta y tipografías del blog, estructura de cuaderno como la página de Cajal. |
| `assets/fuentes.css`, `assets/fuentes/` | Geist, Source Serif 4 e IBM Plex Mono servidas desde aquí (OFL, licencias en `LICENCIAS.txt`). Solo latín y latín extendido. |
| `datos/prueba.es.json`, `datos/prueba.en.json` | Datos de prueba. Los genera `scripts/datos_prueba_front.py`. |

## Cómo se prueba

```
python -B scripts/servir_app.py          # http://127.0.0.1:8765/
```

`servir_app.py` imita el nginx de producción en lo que importa: la misma CSP y cabeceras de seguridad, solo GET y HEAD, 404 para ocultos y restos de trabajo, `/en` → `/en/` y la página 404. Si algo va en línea o se carga de fuera, la consola del navegador lo dice.

`scripts/comprobar_publicacion.py --origen http://127.0.0.1:8765 --rutas /assets/app.js /datos/prueba.es.json` pasa todo salvo dos cosas que solo existen en producción: HSTS y el servidor por defecto que corta los nombres desconocidos. En Git Bash, con `MSYS_NO_PATHCONV=1` delante, o convierte las rutas en rutas de Windows.

Probado el 11-dic-2026 en el navegador, con la CSP real: los dos modos en los dos idiomas, una historia de los capítulos II a IX, el cierre, el enlace compartido abierto en limpio, un enlace roto y el móvil a 375 px sin desbordar. Consola sin errores.

## «Sorpréndeme» sigue solo

Si en 15 segundos nadie pulsa «Sigue el hilo», la página saca la siguiente voz ella sola (pedido por Pablo el 11-dic-2026). En la última voz hace lo mismo con el cierre. Debajo de los botones, una nota lo explica, y la barra del botón y el número cuentan el tiempo.

- **Qué voz elige** (`mejorOpcion` en `app.js`): de todas las salidas de la voz actual que aún no han salido, la de más puntos. Puntos = `calidad` + 0,3 si trae un país que no ha salido + 0,15 si cambia el tipo de salto respecto al anterior. Los pesos son `PESO_PAIS_NUEVO` y `PESO_GIRO`. Si se pulsa el botón a mano, la voz sigue siendo al azar: eso es lo de «sorpréndeme».
- **Pausa:** el botón «Pausar» para el reloj, y la pausa vale para el resto de esa historia. El reloj también se para mientras la pestaña no se ve.
- **Se apaga** en «Prefiero elegir yo», al cerrar, al empezar otra historia y al abrir un enlace compartido.
- **Lectores de pantalla:** la cuenta atrás va con `aria-hidden` para no anunciar cada segundo; la nota sí se lee.

## Reglas del código

- **El texto de las voces es dato.** Entra siempre con `textContent`, nunca como HTML.
- **Nada en línea**: ni `<script>` ni `<style>` ni atributos `style=`. La CSP no lo deja. Lo que cambia con los datos (largo de la raíz, ancho de las barras) va por propiedades CSS con `style.setProperty`.
- **Nada de fuera**: ni fuentes, ni analítica, ni CDN.
- **Celdas pequeñas**: el JSON ya trae `null` en las cifras de España o Latinoamérica con menos de 50 entrevistas, y la página no las enseña.

## El enlace para compartir

`#h=clave.clave…`, de 1 a 9 claves de 8 caracteres hexadecimales, con capítulos en orden creciente. La clave es `sha1("<id>#<turno>")[:8]`: no deja ver el `id` de la entrevista, pero se puede volver a él para retirar una voz. Si una clave ya no existe (porque la voz se retiró o los datos cambiaron), la página avisa de que el enlace no lleva a ninguna historia y deja empezar otra.

## Formato de los datos (el contrato)

```
{
  "meta": {
    "version": "…", "prueba": true|false, "lengua": "es"|"en", "aviso": "…",
    "totales": {"n": 187098, "paises": 149, "idiomas": 82, "n_es": 4084, "n_la": 21424}
  },
  "nodos": [
    {"k": "9297b403", "ch": 2, "pais": "PY", "lengua": "es",
     "pregunta": "…", "texto": "…", "tono": "pos|neg|mix|neu",
     "etiquetas": ["Learning and research", …], "prof": null, "calidad": 0.82}
  ],
  "aristas": {"<k>": {"igual": [k…], "contra": [k…], "pais": [k…]}},
  "iniciadores": [k…],
  "estadisticas": {"<ch>": {"<etiqueta en inglés>": {"nombre": "…", "g": 27.5, "es": 30.1, "la": null}}}
}
```

- `totales.paises` no cuenta los grupos de países pequeños (`X…`): 149 países más los grupos dan los 155 de `docs/PROYECTO.md`. `n_es` y `n_la` son las entrevistas de España y de Latinoamérica hispanohablante.
- `pregunta` y `texto` ya van en la lengua de la página. `lengua` es la del original: si no coincide, la voz dice «Traducido del …».
- `aristas` solo van al capítulo siguiente: `igual` (vivió lo mismo), `contra` (le salió al revés), `pais` (lo mismo en otro país).
- `estadisticas.g`, `es` y `la` son porcentajes de entrevistas que mencionan la etiqueta de primer nivel en esa pregunta: en todo el mundo, en España y en Latinoamérica hispanohablante.
- `prof` es la profesión inferida, o `null`. Cuando llegue, sale en la ficha de cada voz.
- `calidad` (0-1) es lo bien que se lee la voz, y decide qué voz elige la página sola en «Sorpréndeme». En los datos de prueba es la puntuación heurística de los candidatos escalada (0,27-1); con los datos buenos tiene que salir de lo que puntúe Sol (`ini` y `solo`).

## Qué cambia cuando lleguen los datos buenos

1. Generar `datos/historias.es.json` y `datos/historias.en.json` con el mismo formato, `"prueba": false`, a partir de los pasos 2 a 6 del plan (puntuación, profesiones, aristas por embeddings, curación y traducción).
2. Cambiar `data-datos` en los dos `index.html`.
3. Leer todas las voces: `scripts/revision.py lotes`, los lectores, `juntar`, las dudas a Pablo y `comprobar` (`docs/PROYECTO.md`, «Revisión de todas las voces»). Sin eso, `preparar_publicacion.py` no hace la copia.
4. Si hay profesiones: añadir el límite «Profesiones inferidas» en «Antes de leer» y la profesión al resumen del cierre.
5. Quitar `noindex` cuando Pablo lo decida.
6. Publicar como se explica abajo, ya sin `datos/prueba.*.json` (borrarlos de `app/datos/`).

## Cómo se publica

En producción, `/assets/` se sirve con caché de un año e `immutable`, y Cloudflare también lo guarda. **Nunca se publica `app/` tal cual**: si `app.js` cambia y conserva el nombre, los lectores siguen con el viejo. `preparar_publicacion.py` saca una copia con la huella del contenido en el nombre de `app.js`, `app.css` y `fuentes.css`, reescribe los HTML, deja fuera este `LEEME.md` y comprueba que existe todo lo que piden los HTML.

1. `python -B scripts/preparar_publicacion.py SALIDA`, con SALIDA una carpeta nueva fuera de Drive.
2. Subir SALIDA al servidor como versión nueva y cambiar `actual` de golpe: `despliegue/LEEME.md`, «Versiones nuevas». En la copia de Pablo, los comandos exactos de su servidor (y cómo volver atrás) están en `despliegue/servidor.local.md`.
3. Comprobar desde fuera, con los datos que carga el JavaScript: `python -B scripts/comprobar_publicacion.py --rutas /datos/<fichero>.json`.

Pendiente: las vistas previas para redes por iniciador (`/h/<clave>/` con su imagen) y los textos definitivos de la portada y la tesis.
