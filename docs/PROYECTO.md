# Diario del proyecto: la IA contada por quienes la usan

La idea, el estado, las decisiones de Pablo, el plan y los costes. Cómo se monta y se ejecuta todo está en el [README](../README.md); las reglas de trabajo, en [AGENTS.md](../AGENTS.md).

## Estado

Estado a 11-dic-2026: idea cerrada, datos explorados, piloto de profesiones hecho, fragmentos candidatos filtrados. El script del paso 2 (puntuar candidatos) está escrito y probado contra un servidor de pega. El front (`app/`) funciona de principio a fin con datos de prueba sacados de los candidatos, revisados a mano (1.800 leídas, 83 descartadas) pero sin traducir ni curar, y está publicado como vista previa desde el 11-dic-2026 a petición de Pablo (versión `prueba-20261211c`; la provisional sigue en el servidor). En «Sorpréndeme», si en 15 segundos nadie pide la siguiente voz, la página la elige sola (`app/LEEME.md`). Falta todo lo que necesita modelo, que espera a las claves del gateway. La revisión de todas las voces que se publiquen (alcance A) tiene su script, probado con lectores simulados. `https://historias.pabloformoso.com/` se sirve como estático detrás de un túnel de Cloudflare; ver `despliegue/LEEME.md`.

## La idea

Un **grafo de voces reales**. El lector elige un primer mensaje y la página le construye una historia saltando de una persona a otra.

- **Iniciadores**: unos 100 fragmentos buenos para arrancar, que van rotando. Se revisan a mano antes de publicar.
- **Dos modos**: «Sorpréndeme» (el camino lo elige la página) y «Quiero crear la historia» (el lector elige en cada paso entre dos o tres caminos: alguien que vivió lo mismo, alguien a quien le salió mal, la misma historia en otro país).
- **Arco**: los capítulos siguen el guion de la entrevista, del asombro a la petición (último uso → momento memorable → algo mejoró → algo empeoró → lo que no hago con IA → lo que cambiaría → lo que no tocaría → lo que pido → cierre).
- **Cierre**: resumen del viaje («tu historia ha pasado por seis países y cuatro profesiones») junto al dato global: cuánta gente piensa como las voces leídas. Ahí entra la tesis.
- **Compartir**: botón y enlace propio por historia. La historia es una lista de 8-9 identificadores codificada en el propio enlace; la página la reconstruye al abrirlo. Sin servidor y sin guardar nada de nadie. Vista previa en redes: una imagen por iniciador.
- **Formato**: página estática, bilingüe ES/EN.
- **Tesis de fondo**: el mundo hispanohablante, que es el corte que el análisis oficial no hace.

## Dónde vive (decidido por Pablo el 11-dic-2026)

- **Se publica en el blog.** Entrada en el menú superior, al lado de «Homenaje a Cajal», con el texto «2026 en IA. Crea tu historia.». En inglés: «AI in 2026. Create your story.».
- **El menú enlaza directo a la app**, en `https://historias.pabloformoso.com/`. No hay página de WordPress de por medio: los enlaces compartidos y las vistas previas por iniciador los sirve nginx como ficheros estáticos. La app lleva la estética del blog y un enlace de vuelta.
- **La app sirve el español en `/` y el inglés en `/en/`.** Es el contrato con el menú del blog en inglés.
- **La entrada del menú está en el repositorio del tema del blog**, ya fusionada en `main` en el commit `77a7f39` y sin publicar. Ojo: cualquier zip que se empaquete desde `main` la lleva, aunque sea para otro arreglo. Es un enlace en `parts/header.html` entre «Index» y la lista de páginas, así que queda justo antes de Cajal. El texto y la URL se registran como cadenas de Polylang (`inc/polylang.php`). En el menú de móvil no sale, igual que el resto: el tema lo oculta por debajo de 960 px.
- **Antes de subir esa versión del tema:**
  1. `historias.pabloformoso.com` tiene que estar ya en marcha; si no, el menú lleva a una dirección muerta.
  2. Hay que meter en Polylang → Traducción de cadenas el inglés del texto («AI in 2026. Create your story.») y de la URL (`https://historias.pabloformoso.com/en/`).
  3. Hay que subir la versión del tema como en cada release.
- **La app se sirve desde un servidor propio**, como ficheros estáticos. Los datos y los intermedios se quedan en local.
- **Seguridad al exponerla:**
  - Solo se sirve un directorio estático: la página y los fragmentos ya curados y traducidos. El dataset, la carpeta de trabajo y los scripts quedan fuera de la raíz web.
  - Sin puertos de entrada abiertos: un túnel saliente de Cloudflare delante. En marcha desde el 11-dic-2026; cómo se monta, en `despliegue/LEEME.md`.
  - **Comprobado desde fuera el 11-dic-2026** con `scripts/comprobar_publicacion.py`: 23 OK, 0 fallos. El DNS ya va a Cloudflare; las cabeceras de seguridad están todas, con la CSP sin terceros; POST y PUT dan 405; los ficheros ocultos y las carpetas, 404; salta el límite de peticiones (55 respuestas 429 de 150); el cuerpo es idéntico a la página provisional, sin nada inyectado por Cloudflare. Un aviso: `http://` responde 200 en vez de redirigir a `https://` (falta Always Use HTTPS o una regla de redirección).
  - Un bloque `server` propio, que solo acepte GET y HEAD, sin `autoindex` ni `server_tokens`, con límite de peticiones, cabeceras de seguridad y una CSP sin terceros.
- **El nombre interno del servidor no sale nunca en público**: ni en el dominio, ni en las cabeceras HTTP, ni en el código que se sirve.
- **Los detalles del servidor** (dónde está, su red y sus rutas) no van en el repositorio. En la copia de Pablo están en `despliegue/servidor.local.md`.

## Repositorio

- Remoto: `https://github.com/pformoso-deus-ai/stories-of-ai`, rama `main`, desde el 11-dic-2026. **Público** desde el 11-dic-2026, por decisión de Pablo.
- En la copia de Pablo, el `.git` vive fuera de la carpeta sincronizada con Drive, para que Drive no sincronice las tripas de git.
- **Fuera del repositorio** (`.gitignore`): todo lo que lleva texto de participantes (`piloto-profesiones/muestra_500.jsonl`, `grafo/candidatos_fragmentos.jsonl.gz`, `app/datos/*.json`), el dataset y cualquier clave. Esos ficheros siguen en esta carpeta; en un clon nuevo los regenera `scripts/iniciar.py`, que además instala el control de commits (`scripts/revisar_commit.py`).
- **Cómo se hizo público (11-dic-2026):** se quitó de la documentación toda la infraestructura interna (está en `despliegue/servidor.local.md`, que no se sube). El historial anterior la nombraba, así que se borró el repositorio en GitHub y se volvió a crear con un solo commit limpio: los commits viejos ya no existen allí. Quedan a propósito el nombre de la cuenta y la `LICENSE`, MIT a nombre de DEUS.AI (decidido por Pablo; cubre el código y los textos de la página). En la copia de Pablo hay un respaldo local del historial viejo (`refs/respaldo/historial-privado`), que no se sube.

## El dataset

- 187.098 entrevistas públicas (de 490.074), hechas del 29-sep al 7-oct-2026 a usuarios de Claude. 155 países, 82 idiomas.
- El español es el segundo idioma: 23.744 entrevistas. España: 4.084 (3.045 en español). Catalán 23, gallego 1: no hay corte por comunidades.
- Campos: `id`, `country`, `language`, `turns` (idx, role, text), `tags` (question, list, path, rank), `content_warnings`.
- El único dato demográfico es el país. La profesión no viene: hay que inferirla.
- Todas las entrevistas son de la misma semana y no llevan fecha: no se puede medir cómo cambió la percepción mes a mes. Lo que hay es memoria (lo que la gente cuenta en pasado).
- El fichero original no está en el repositorio: `transcripts.jsonl.zip`, 480 MB (2,6 GB descomprimido). Los scripts lo leen en streaming sin descomprimir.

Enlaces: [descarga](https://institute.anthropic.com/your-thoughts-on-ai/download/) · [método](https://institute.anthropic.com/your-thoughts-on-ai/about/) · [análisis oficial](https://institute.anthropic.com/your-thoughts-on-ai/analysis/)

## Lo que ya sabemos

Cálculo propio sobre el JSONL; porcentaje de entrevistas donde aparece la etiqueta de primer nivel.

- España pide que la IA cambie gobierno y política más que la media: 37,9 % frente a 30,5 %.
- España pide seguridad (37,7 %); Latinoamérica hispanohablante, bastante menos (28,3 %).
- España usa más la IA para dinero y papeleo, y protege más las relaciones y la conexión humana.
- Usar la IA para programar no es ser programador: en el piloto, de 189 personas cuyo último uso fue software, solo 56 eran profesionales del software.

## Plan

1. **Examen de GPT-6 Sol con las 500.** Mide acuerdo con el piloto, calidad de traducción (japonés, coreano, portugués, francés, alemán) y coste real.
   ```
   export LITELLM_BASE_URL=http://HOST:4000/v1
   export LITELLM_API_KEY=...
   python3 scripts/eval_modelo_500.py --model gpt-6-sol --translate 40
   ```
   El informe queda en `piloto-profesiones/eval/`. El script solo se ha probado contra un servidor de pega.
2. **Puntuar los 51.000 candidatos**: se entiende solo, sirve de iniciador, tono, capítulo confirmado, y descarte de los que nombran empresas, instituciones, proyectos o personas. Script listo (método en `grafo/LEEME.md`); solo se ha probado contra un servidor de pega. Cuando Sol apruebe el paso 1:
   ```
   python3 scripts/puntuar_fragmentos.py --trabajo DIR --limite 400   # piloto: coste real + muestra para leer
   python3 scripts/puntuar_fragmentos.py --trabajo DIR                # lote completo
   ```
   DIR es una carpeta local fuera de Drive. El lote completo no arranca sin el informe del examen del paso 1, sin 300 fragmentos medidos o si la proyección supera los 104 USD.
3. **Clasificar la profesión** de las 187.098 entrevistas (si Sol aprueba el examen).
4. **Embeddings y aristas del grafo**: mismo tema, experiencia contraria, otro país.
5. **Curar**: quedarse con unos pocos miles de nodos y 100 iniciadores, y leerlos todos antes de publicar (ver «Revisión de todas las voces»).
6. **Traducir** al español y al inglés solo lo que se publique.
7. **Front**: página estática con los dos modos, el cierre y el enlace para compartir. **Hecho con datos de prueba** el 11-dic-2026 y publicado como vista previa (`app/LEEME.md`); falta enchufarle los datos de los pasos 2-6 y las vistas previas para redes.
8. **Publicar** en WordPress con atribución, método y límites a la vista.

## Revisión de todas las voces (alcance A, decidido por Pablo el 11-dic-2026)

Objetivo: que ninguna voz salga publicada sin que alguien la haya leído entera: el original y lo que sale de ella en la página en español y en la página en inglés. Es lo mismo que se hizo con las 1.800 voces de prueba, con todo lo que se publique de verdad.

### Cuándo y quién

- **Control de Sol**, en cuanto termine el paso 2, sin esperar a la curación:
  - 300 aprobados y 300 descartes al azar, mezclados y sin decir cuál es cuál;
  - si Sol tira más de un 10 % de voces buenas, o deja pasar más de un 1 % de voces que no pueden salir, se ajusta el prompt y se repite;
  - el informe da cada tasa con su intervalo al 95 %. Con 300 voces, el 1 % son 3, así que ese límite es orientativo.
- **Lectura de todo lo que se publica**, después de curar (paso 5) y traducir (paso 6), y antes de publicar:
  - **Quién:** lectores Claude, en lotes de 300, como en la revisión de prueba.
  - **Volumen:** unas 3.000-5.000 voces, en 10-17 lotes, entre 1 y 2 millones de tokens de lectura. Es una estimación: la cifra real la da la curación. No gasta gateway.
- **Doble lectura de los iniciadores** (unos 100): dos lectores por separado. Si no coinciden, decide Pablo. Pablo lee además los 100 iniciadores, como ya estaba decidido. El cierre no tiene voces propias (enseña el camino del lector y cifras), así que no necesita lectura aparte.

### Qué se mira en cada voz

Lo mismo que en la revisión de prueba, más la traducción. El detalle, con los motivos de descarte, está en `grafo/instrucciones_lectura.md`, que es lo que recibe cada lector.

- **Se entiende sola**, con la pregunta delante.
- **Nombres que descartan**, aunque Sol no los marcara: empresas, instituciones, proyectos propios, lugares pequeños y personas. Se aplica la regla de «Licencia y privacidad».
- **Órdenes para el modelo**, y cualquier cosa que identifique a alguien.
- **Detalles íntimos** (`sens`): no descartan, pero se anotan para Pablo.
- **La traducción:** fiel, sin embellecer, sin nombres ni ideas que no estén en el original. Una traducción mal no pierde la voz: se traduce otra vez y se vuelve a leer.

### Cómo se hace

```
python -B scripts/revision.py control      # tras el paso 2
python -B scripts/revision.py lotes        # tras traducir; cada lector recibe grafo/instrucciones_lectura.md y su lote
python -B scripts/revision.py juntar       # valida los veredictos y los pasa a grafo/revision.json
python -B scripts/revision.py decidir CLAVE ok|fuera [MOTIVO]   # las dudas, las decide Pablo
python -B scripts/revision.py comprobar    # ¿está leído y aprobado todo lo que carga la página?
```

- **Qué se queda fuera del repositorio:** los lotes, los veredictos y la lista de dudas citan texto, así que se quedan en la carpeta de trabajo.
- **`grafo/revision.json`:** lo único que va al repositorio. Guarda, por voz, el veredicto, el motivo, cuántas lecturas tuvo, si decidió Pablo y una huella de lo leído. No guarda texto.
- **La huella:** si cambia el original, la pregunta o cualquiera de las dos traducciones, la voz vuelve a estar sin leer y entra en la ronda siguiente.
- **El freno:** `preparar_publicacion.py` no hace la copia si algún fichero de datos que no es de prueba trae voces sin leer, cambiadas, descartadas o en duda, o iniciadores con una sola lectura.
- **Probado el 11-dic-2026** con los datos de prueba y lectores simulados (veredictos al azar), y el control con una puntuación del servidor de pega:
  - lotes, lote mal entregado, doble lectura y decisiones de Pablo;
  - traducción cambiada después de leer;
  - informe de control y freno al publicar;
  - con lectores de verdad, todavía no se ha usado.

### Descartado: el alcance B

Leer los 50.881 candidatos enteros antes de Sol (unos 170 lotes). Se leía unas diez veces más de lo que se publica, las traducciones había que leerlas igual al final y no sustituía al paso 2.

## Costes

GPT-6 Sol: 2 USD por millón de tokens de entrada y 10 de salida (precio de lista comprobado el 11-dic-2026). Tokens estimados con una heurística, no con el tokenizador del modelo; el examen del paso 1 da la cifra real.

| Partida | Estimación |
|---|---|
| Examen de las 500 | menos de 2 USD |
| Puntuar 51.000 fragmentos y traducir unos 4.000-5.000 | 100-110 USD |
| Clasificar la profesión de las 187.098 | 350-500 USD |
| **Total** | **450-650 USD** |

Reparto de la segunda partida, para el freno del script: traducir 4.000-5.000 fragmentos se calcula en unos 25-30 USD, así que a puntuar le tocan unos 80 (el script para por encima de 104, el +30 %). Con lotes de 8 fragmentos por petición, la prueba contra el servidor de pega sale a unos 50 USD; ese número usa la longitud real de los textos pero cuenta 4 caracteres por token y 45 tokens de salida por fragmento, así que no vale como medida: la da el piloto. Si Sol gasta tokens de razonamiento, la salida puede multiplicarse; se controla con `--extra '{"reasoning_effort":"low"}'`.

Decisión de Pablo: todo con Sol.

## Límites que la página tiene que contar

- **Muestra sesgada**: solo usuarios de Claude que se apuntaron y aceptaron publicar su entrevista. No representa a la población.
- **Profesiones inferidas**: solo se puede asignar a la mitad (50,4 % en el piloto; explícita en el 15,4 %). El «no se sabe» se enseña.
- **Etiquetas generadas por un modelo** (las de Anthropic) y traducciones hechas por un modelo (las nuestras).
- **Foto de una semana** de otoño de 2026.

## Licencia y privacidad

- CC BY 4.0: citar a Handa et al. (2026), «What Half a Million People Want from AI», enlazar la licencia e indicar que hemos filtrado, traducido y reordenado.
- Al descargar se acepta no intentar identificar ni contactar a nadie.
- Fuera las entrevistas con aviso de contenido sensible.
- Cada cita publicada conserva su `id`, para poder retirarla si el participante pide a Anthropic que la quite.
- Cómo se lee la regla de nombres (decidido por Pablo el 11-dic-2026):
  - **No cuentan como «empresa»** los asistentes de IA ni quienes los fabrican (Claude, Anthropic, ChatGPT, Google…), los productos de uso masivo nombrados como herramienta (Excel, WhatsApp…), los países, las regiones ni las ciudades grandes. Si contaran, se caería entero el capítulo 8 («qué le pedirías a Anthropic»).
  - **Se descartan** los empleadores, clientes, negocios propios, instituciones con nombre, proyectos propios, lugares pequeños y cualquier nombre de persona.
  - **Las figuras públicas** (Musk, Altman, Trump…) se marcan aparte (`pub`) y no descartan el fragmento.
  - **Los detalles íntimos** (salud, dinero, menores…) se marcan (`sens`) y no descartan el fragmento. Pesan en la curación a mano.
  - **«Jarvis» se descarta siempre**, aunque casi siempre sea el asistente de Iron Man: decidido por Pablo, sin mirar el contexto. Se mira la respuesta y la pregunta del entrevistador. Son 76 de los 50.957 candidatos. Lo aplica `scripts/vetos.py`, que usan el paso 2 (no se pagan), los datos de prueba y, cuando exista, la curación.

## Pendiente de decidir

- Título y frase de la tesis.
- Si se usa la comparación con el estudio de diciembre de 2025 que enlaza el análisis oficial (sin mirar todavía).
- Si el filtro por profesiones se enseña cruzado con España (sale justo) o solo en global.
- Dónde corren los embeddings (en local o por API).
- Textos definitivos de la portada y de la tesis del cierre. Los de ahora son un primer borrador.
- Que `http://historias.pabloformoso.com/` redirija a `https://` (Always Use HTTPS en Cloudflare, o una regla solo para `historias`).
