// 2026 en IA. Crea tu historia.
//
// Página estática: lee un JSON de datos (formato en app/LEEME.md) y va de voz en voz.
// Sin servidor y sin guardar nada: la historia compartida viaja en el propio enlace
// (#h=clave.clave.clave…).
//
// El texto de las voces es dato. Siempre entra en la página con textContent, nunca como HTML.
// Sin estilos en línea: la CSP solo deja usar la hoja propia. Los valores que cambian
// (largo de la raíz, ancho de las barras) van por propiedades CSS con style.setProperty.

const LENGUA = document.documentElement.lang.startsWith("en") ? "en" : "es";

const TEXTOS = {
	es: {
		romanos: ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"],
		capitulos: [
			"El último uso",
			"El momento memorable",
			"Algo que mejoró",
			"Algo que empeoró",
			"Lo que no le dejo hacer",
			"Lo que cambiaría",
			"Lo que no tocaría",
			"Lo que le pido",
			"Lo que queda por decir",
		],
		contexto: [
			"al contar para qué usó la IA la última vez",
			"al contar su momento más memorable con la IA",
			"al contar algo que la IA mejoró",
			"al contar algo que la IA empeoró",
			"al hablar de lo que no hace con IA o le inquieta",
			"al hablar de lo que le gustaría que la IA ayudara a cambiar",
			"al hablar de lo que no querría que la IA cambiara",
			"al decir qué le pediría a Anthropic",
			"al añadir lo que quedaba por decir",
		],
		rel: {
			igual: "Alguien que vivió lo mismo",
			contra: "A alguien le salió mal",
			pais: "Lo mismo, en otro país",
		},
		lePreguntaron: "Le preguntaron",
		escritoEn: (l) => `Escrito en ${l}`,
		traducidoDe: (l) => `Traducido del ${l}`,
		grupoPaises: "Grupo de países pequeños",
		grupoEnFrase: "un grupo de países pequeños",
		sigue: "Sigue el hilo",
		elegirYo: "Prefiero elegir yo",
		eligePagina: "Que elija la página",
		porDonde: "¿Por dónde sigue?",
		verFinal: "Mira cómo ha crecido",
		terminarAqui: "Terminar aquí",
		pausar: "Pausar",
		reanudar: "Reanudar",
		notaSigue: "Si no tocas nada, en 15 segundos la página sigue sola con la voz que mejor encaja.",
		notaFinal: "Si no tocas nada, en 15 segundos verás cómo ha crecido.",
		finDelHilo: "Aquí se acaba el hilo.",
		error: "No se han podido cargar las voces. Prueba a recargar la página.",
		enlaceRoto: "Este enlace no lleva a ninguna historia. Puede que las voces hayan cambiado desde que se compartió.",
		pct: (n) => `${n} %`,
		resumen: (nPaises, nVoces, desde, hasta) => {
			const partes = ["Tu historia ha pasado por ", fuerte(`${nVoces} ${nVoces === 1 ? "voz" : "voces"}`)];
			if (nPaises === 1) {
				partes.push(", todas en ", fuerte(desde), ".");
			} else {
				partes.push(" y ", fuerte(`${nPaises} países`), `, ${con("de", desde)} ${con("a", hasta)}.`);
			}
			return partes;
		},
		raizEtiqueta: (n) => `Mapa del camino: ${n} voces, una por capítulo de la entrevista.`,
		cifra: (total, etiqueta, contexto, pais) => [
			`de las ${total} personas habló de `,
			fuerte(`«${etiqueta}»`),
			` ${contexto}, como la voz ${con("de", pais)}.`,
		],
		tesisTitulo: "El mundo hispanohablante",
		tesisTexto: (etiqueta, contexto) => [
			"No en todas partes se habla igual de ",
			fuerte(`«${etiqueta}»`),
			` ${contexto}:`,
		],
		tesisNota: "Porcentaje de entrevistas que lo mencionan. Solo se enseñan grupos de 50 entrevistas o más.",
		espana: "España",
		latam: "Latinoamérica hispanohablante",
		mundo: "Todo el mundo",
		compartirTexto: "Esta es la historia que ha crecido al ir de voz en voz. Pásasela a quien quieras.",
		compartir: "Compartir",
		copiado: "Enlace copiado.",
		copiaAMano: "Copia el enlace a mano.",
		otra: "Empezar otra",
		enlaceEtiqueta: "Enlace de tu historia",
	},
	en: {
		romanos: ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"],
		capitulos: [
			"The last use",
			"The memorable moment",
			"Something that got better",
			"Something that got worse",
			"What I won't let it do",
			"What I'd change",
			"What I'd leave alone",
			"What I ask for",
			"What's left to say",
		],
		contexto: [
			"when telling what they last used AI for",
			"when telling their most memorable moment with AI",
			"when telling about something AI made better",
			"when telling about something AI made worse",
			"when talking about what they won't use AI for or feel uneasy about",
			"when talking about what they'd like AI to help change",
			"when talking about what they wouldn't want AI to change",
			"when saying what they'd ask Anthropic for",
			"when adding what was left to say",
		],
		rel: {
			igual: "Someone who lived the same",
			contra: "Someone it went wrong for",
			pais: "Same story, another country",
		},
		lePreguntaron: "They were asked",
		escritoEn: (l) => `Written in ${l}`,
		traducidoDe: (l) => `Translated from ${l}`,
		grupoPaises: "Group of small countries",
		grupoEnFrase: "a group of small countries",
		sigue: "Follow the thread",
		elegirYo: "I'd rather choose",
		eligePagina: "Let the page choose",
		porDonde: "Where does it go next?",
		verFinal: "See how it grew",
		terminarAqui: "End here",
		pausar: "Pause",
		reanudar: "Resume",
		notaSigue: "If you don't touch anything, in 15 seconds the page carries on with the voice that fits best.",
		notaFinal: "If you don't touch anything, in 15 seconds you'll see how it grew.",
		finDelHilo: "The thread ends here.",
		error: "The voices couldn't be loaded. Try reloading the page.",
		enlaceRoto: "This link doesn't lead to any story. The voices may have changed since it was shared.",
		pct: (n) => `${n}%`,
		resumen: (nPaises, nVoces, desde, hasta) => {
			const partes = ["Your story has gone through ", fuerte(`${nVoces} ${nVoces === 1 ? "voice" : "voices"}`)];
			if (nPaises === 1) {
				partes.push(", all in ", fuerte(desde), ".");
			} else {
				partes.push(" and ", fuerte(`${nPaises} countries`), `, from ${desde} to ${hasta}.`);
			}
			return partes;
		},
		raizEtiqueta: (n) => `Map of the path: ${n} voices, one per interview chapter.`,
		cifra: (total, etiqueta, contexto, pais) => [
			`of the ${total} people talked about `,
			fuerte(`“${etiqueta}”`),
			` ${contexto}, like the voice from ${pais}.`,
		],
		tesisTitulo: "The Spanish-speaking world",
		tesisTexto: (etiqueta, contexto) => [
			"Not everywhere talks the same way about ",
			fuerte(`“${etiqueta}”`),
			` ${contexto}:`,
		],
		tesisNota: "Share of interviews that mention it. Only groups of 50 interviews or more are shown.",
		espana: "Spain",
		latam: "Spanish-speaking Latin America",
		mundo: "Everyone",
		compartirTexto: "This is the story that grew as you went from voice to voice. Pass it on to anyone you like.",
		compartir: "Share",
		copiado: "Link copied.",
		copiaAMano: "Copy the link by hand.",
		otra: "Start another",
		enlaceEtiqueta: "Link to your story",
	},
};

const T = TEXTOS[LENGUA];
const RELACIONES = ["igual", "contra", "pais"];
const CLAVE = /^[0-9a-f]{8}$/;
const MOVIMIENTO = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;

const estado = {
	datos: null,
	nodos: new Map(),
	modo: "sorpresa",
	camino: [], // [{k, rel}]
	semillasVistas: new Set(),
};

// ---------- Utilidades ----------

const $ = (id) => document.getElementById(id);

function el(etiqueta, attrs = {}, ...hijos) {
	const e = document.createElement(etiqueta);
	for (const [k, v] of Object.entries(attrs)) {
		if (v === null || v === undefined || v === false) continue;
		if (k === "class") e.className = v;
		else if (k === "text") e.textContent = v;
		else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
		else e.setAttribute(k, v === true ? "" : String(v));
	}
	for (const h of hijos.flat()) {
		if (h !== null && h !== undefined && h !== false) e.append(h);
	}
	return e;
}

function svg(etiqueta, attrs = {}) {
	const e = document.createElementNS("http://www.w3.org/2000/svg", etiqueta);
	for (const [k, v] of Object.entries(attrs)) {
		if (k === "class") e.setAttribute("class", v);
		else if (k === "text") e.textContent = v;
		else e.setAttribute(k, String(v));
	}
	return e;
}

function fuerte(texto) {
	return el("strong", { text: texto });
}

function azar(lista) {
	return lista[Math.floor(Math.random() * lista.length)];
}

function barajar(lista) {
	const copia = [...lista];
	for (let i = copia.length - 1; i > 0; i--) {
		const j = Math.floor(Math.random() * (i + 1));
		[copia[i], copia[j]] = [copia[j], copia[i]];
	}
	return copia;
}

function cortar(texto, n) {
	if (texto.length <= n) return texto;
	const corte = texto.lastIndexOf(" ", n);
	return `${texto.slice(0, corte > n * 0.6 ? corte : n).trim()}…`;
}

const numero = new Intl.NumberFormat(LENGUA === "es" ? "es-ES" : "en-GB");
const decimal = new Intl.NumberFormat(LENGUA === "es" ? "es-ES" : "en-GB", {
	minimumFractionDigits: 1,
	maximumFractionDigits: 1,
});

const nombrePais = (() => {
	let dn = null;
	try {
		dn = new Intl.DisplayNames([LENGUA], { type: "region" });
	} catch {
		// Sin Intl.DisplayNames se enseña el código.
	}
	return (codigo) => {
		if (!codigo) return "";
		if (/^X[A-Z]$/.test(codigo)) return T.grupoPaises;
		try {
			return (dn && dn.of(codigo)) || codigo;
		} catch {
			return codigo;
		}
	};
})();

const nombreLengua = (() => {
	let dn = null;
	try {
		dn = new Intl.DisplayNames([LENGUA], { type: "language" });
	} catch {
		// Sin Intl.DisplayNames se enseña el código.
	}
	return (codigo) => {
		try {
			return (dn && dn.of(codigo)) || codigo;
		} catch {
			return codigo;
		}
	};
})();

// Países que llevan artículo dentro de una frase («la voz del Reino Unido», «the voice from the Netherlands»).
const ARTICULOS = {
	es: { GB: "el", NL: "los", AE: "los", DO: "la", CD: "la", CF: "la", CG: "el" },
	en: {
		US: "the", GB: "the", NL: "the", AE: "the", PH: "the", DO: "the", CD: "the", CG: "the",
		CF: "the", BS: "the", GM: "the", KM: "the", MV: "the", MH: "the", SB: "the", SC: "the", VA: "the",
	},
};

function paisEnFrase(codigo) {
	if (/^X[A-Z]$/.test(codigo)) return T.grupoEnFrase;
	const articulo = ARTICULOS[LENGUA][codigo];
	return articulo ? `${articulo} ${nombrePais(codigo)}` : nombrePais(codigo);
}

// «de» + «el Reino Unido» = «del Reino Unido»; «a» + «el …» = «al …».
function con(preposicion, nombre) {
	if (nombre.startsWith("el ")) return `${preposicion === "de" ? "del" : "al"} ${nombre.slice(3)}`;
	return `${preposicion} ${nombre}`;
}

function nombreCapitulo(ch) {
	return `${T.romanos[ch - 1]} · ${T.capitulos[ch - 1]}`;
}

function desplazar(elemento) {
	elemento.scrollIntoView({ behavior: MOVIMIENTO ? "smooth" : "auto", block: "start" });
}

function mostrar(id, visible = true) {
	$(id).hidden = !visible;
}

// ---------- Datos ----------

async function cargarDatos() {
	const url = document.body.dataset.datos;
	const respuesta = await fetch(url, { credentials: "same-origin" });
	if (!respuesta.ok) throw new Error(`HTTP ${respuesta.status}`);
	const datos = await respuesta.json();
	estado.datos = datos;
	for (const nodo of datos.nodos) estado.nodos.set(nodo.k, nodo);
	if (datos.meta && datos.meta.prueba) mostrar("avisoPrueba");
}

function visitadas() {
	return new Set(estado.camino.map((p) => p.k));
}

function opciones() {
	const ultimo = estado.camino[estado.camino.length - 1];
	const aristas = estado.datos.aristas[ultimo.k];
	if (!aristas) return [];
	const usadas = visitadas();
	const salida = [];
	for (const rel of RELACIONES) {
		const candidatos = (aristas[rel] || []).filter(
			(k) => estado.nodos.has(k) && !usadas.has(k) && !salida.some((o) => o.k === k),
		);
		if (candidatos.length) salida.push({ k: azar(candidatos), rel });
	}
	return salida;
}

// La voz que la página elige sola cuando nadie toca nada en «Sorpréndeme». Mira todas las
// salidas de la voz actual, no solo las tres que se enseñan, y se queda con la que más puntúa:
// lo bien que se lee (calidad, 0-1), más un empujón si trae un país que aún no ha salido y otro
// si cambia el tipo de salto respecto al anterior, para que la historia no se quede en bucle.
const PESO_PAIS_NUEVO = 0.3;
const PESO_GIRO = 0.15;

function mejorOpcion() {
	const ultimo = estado.camino[estado.camino.length - 1];
	const aristas = estado.datos.aristas[ultimo.k] || {};
	const usadas = visitadas();
	const paises = new Set(estado.camino.map((p) => estado.nodos.get(p.k).pais));
	let mejor = null;
	for (const rel of RELACIONES) {
		for (const k of aristas[rel] || []) {
			if (!estado.nodos.has(k) || usadas.has(k)) continue;
			const nodo = estado.nodos.get(k);
			const puntos =
				(typeof nodo.calidad === "number" ? nodo.calidad : 0.5) +
				(paises.has(nodo.pais) ? 0 : PESO_PAIS_NUEVO) +
				(rel !== ultimo.rel ? PESO_GIRO : 0);
			if (!mejor || puntos > mejor.puntos) mejor = { k, rel, puntos };
		}
	}
	return mejor;
}

// ---------- Reloj de «Sorpréndeme» ----------
// Si en ESPERA ms nadie pide la siguiente voz, la página la saca sola con mejorOpcion().
// Se puede pausar (la pausa vale para el resto de la historia), y se para solo mientras la pestaña no se ve.

const ESPERA = 15000;
const reloj = { id: null, fin: 0, restante: ESPERA, pausado: false, accion: null, boton: null, cuenta: null, pausa: null };

function pararReloj() {
	clearInterval(reloj.id);
	reloj.id = null;
	reloj.accion = null;
}

function detenerReloj() {
	if (!reloj.id) return;
	reloj.restante = Math.max(0, reloj.fin - Date.now());
	clearInterval(reloj.id);
	reloj.id = null;
}

function seguirReloj() {
	if (!reloj.accion || reloj.id || reloj.pausado || document.hidden) return;
	reloj.fin = Date.now() + reloj.restante;
	reloj.id = setInterval(tic, 100);
	tic();
}

function tic() {
	const queda = Math.max(0, reloj.fin - Date.now());
	reloj.cuenta.textContent = String(Math.ceil(queda / 1000));
	reloj.boton.style.setProperty("--progreso", (1 - queda / ESPERA).toFixed(3));
	if (queda === 0) {
		const accion = reloj.accion;
		pararReloj();
		accion();
	}
}

function alternarPausa() {
	reloj.pausado = !reloj.pausado;
	if (reloj.pausado) detenerReloj();
	else seguirReloj();
	reloj.pausa.textContent = reloj.pausado ? T.reanudar : T.pausar;
	reloj.pausa.setAttribute("aria-pressed", String(reloj.pausado));
}

document.addEventListener("visibilitychange", () => {
	if (document.hidden) detenerReloj();
	else if (!reloj.pausado) seguirReloj();
});

// Botón principal con cuenta atrás, botón de pausa y la nota que explica qué pasará.
// aMano: lo que hace el botón; solo: lo que hace la página cuando se acaba el tiempo.
function controlesConReloj(texto, aMano, solo, extras, nota) {
	const cuenta = el("span", { class: "cuenta", "aria-hidden": "true", text: String(ESPERA / 1000) });
	const boton = el(
		"button",
		{
			type: "button",
			class: "boton boton-con-reloj",
			onclick: () => {
				pararReloj();
				aMano();
			},
		},
		el("span", { text: texto }),
		cuenta,
		el("span", { class: "boton-reloj", "aria-hidden": "true" }),
	);
	const pausa = el("button", {
		type: "button",
		class: "boton-sec",
		"aria-pressed": String(reloj.pausado),
		text: reloj.pausado ? T.reanudar : T.pausar,
		onclick: alternarPausa,
	});
	Object.assign(reloj, { accion: solo, boton, cuenta, pausa, restante: ESPERA });
	seguirReloj();
	return [el("div", { class: "acciones" }, boton, pausa, extras), el("p", { class: "reloj-nota", text: nota })];
}

// ---------- Inicio y semillas ----------

function empezarModo(modo) {
	estado.modo = modo;
	if (modo === "sorpresa") {
		empezarHistoria(azar(estado.datos.iniciadores));
	} else {
		pintarSemillas();
		mostrar("semillas");
		desplazar($("semillas"));
	}
}

function pintarSemillas() {
	let disponibles = estado.datos.iniciadores.filter((k) => !estado.semillasVistas.has(k));
	if (disponibles.length < 4) {
		estado.semillasVistas.clear();
		disponibles = estado.datos.iniciadores;
	}
	const elegidas = barajar(disponibles).slice(0, 4);
	const lista = $("semillasLista");
	lista.replaceChildren(
		...elegidas.map((k) => {
			estado.semillasVistas.add(k);
			const nodo = estado.nodos.get(k);
			return el(
				"li",
				{},
				el(
					"button",
					{ type: "button", class: "semilla", onclick: () => empezarHistoria(k) },
					el("span", { class: "tarjeta-meta", text: `${nombrePais(nodo.pais)} · ${T.capitulos[nodo.ch - 1]}` }),
					el("span", { class: "tarjeta-texto", text: cortar(nodo.texto, 220) }),
				),
			);
		}),
	);
}

// ---------- Historia ----------

function empezarHistoria(k) {
	estado.camino = [];
	reloj.pausado = false;
	history.replaceState(null, "", location.pathname);
	$("voces").replaceChildren();
	mostrar("compartida", false);
	mostrar("cierre", false);
	mostrar("historia");
	anadirVoz(k, null);
}

function anadirVoz(k, rel, { enfocar = true } = {}) {
	const nodo = estado.nodos.get(k);
	estado.camino.push({ k, rel });

	const meta = [nombrePais(nodo.pais)];
	meta.push(nodo.lengua === LENGUA ? T.escritoEn(nombreLengua(nodo.lengua)) : T.traducidoDe(nombreLengua(nodo.lengua)));
	if (nodo.prof) meta.push(nodo.prof);

	const titulo = el("h3", { class: "voz-cap", tabindex: "-1", text: nombreCapitulo(nodo.ch) });
	const voz = el(
		"li",
		{ class: "voz", "data-k": k },
		titulo,
		nodo.pregunta ? el("p", { class: "voz-pregunta" }, el("span", { text: T.lePreguntaron }), nodo.pregunta) : null,
		el("blockquote", { class: "voz-texto", text: nodo.texto }),
		el(
			"div",
			{ class: "voz-meta" },
			...meta.map((m) => el("span", { text: m })),
			rel ? el("span", { class: "voz-rel", text: `↳ ${T.rel[rel]}` }) : null,
		),
	);
	$("voces").append(voz);
	pintarProgreso();

	if (enfocar) {
		titulo.focus({ preventScroll: true });
		desplazar(voz);
		pintarCaminos();
	}
}

function pintarProgreso() {
	const hechos = new Set(estado.camino.map((p) => estado.nodos.get(p.k).ch));
	const primero = estado.nodos.get(estado.camino[0].k).ch;
	const actual = estado.nodos.get(estado.camino[estado.camino.length - 1].k).ch;
	$("progreso").replaceChildren(
		...T.capitulos.map((nombre, i) => {
			const ch = i + 1;
			let clase = "";
			if (ch === actual) clase = "actual";
			else if (hechos.has(ch)) clase = "hecho";
			else if (ch < primero) clase = "saltado";
			return el(
				"li",
				{ class: clase, title: nombre, "aria-current": ch === actual ? "step" : null },
				el("span", { "aria-hidden": "true", text: T.romanos[i] }),
				el("span", { class: "oculto", text: nombre }),
			);
		}),
	);
}

function pintarCaminos() {
	const caja = $("caminos");
	const posibles = opciones();
	const ultimo = estado.nodos.get(estado.camino[estado.camino.length - 1].k);
	const final = ultimo.ch >= 9 || !posibles.length;

	pararReloj();

	// replaceChildren pinta null como el texto «null»: el título solo entra si hay que enseñarlo.
	const finDelHilo = ultimo.ch < 9 ? [el("p", { class: "caminos-titulo", text: T.finDelHilo })] : [];

	if (final) {
		if (estado.modo === "sorpresa") {
			caja.replaceChildren(...finDelHilo, ...controlesConReloj(T.verFinal, cerrar, cerrar, [], T.notaFinal));
		} else {
			caja.replaceChildren(
				...finDelHilo,
				el("div", { class: "acciones" }, el("button", { type: "button", class: "boton", onclick: cerrar, text: T.verFinal })),
			);
		}
		return;
	}

	const terminar =
		estado.camino.length >= 3
			? el("button", { type: "button", class: "boton-sec", onclick: cerrar, text: T.terminarAqui })
			: null;

	if (estado.modo === "sorpresa") {
		const alAzar = () => {
			const o = azar(opciones());
			anadirVoz(o.k, o.rel);
		};
		const laMejor = () => {
			const o = mejorOpcion();
			anadirVoz(o.k, o.rel);
		};
		const elegirYo = el("button", {
			type: "button",
			class: "boton-sec",
			text: T.elegirYo,
			onclick: () => {
				estado.modo = "crear";
				pintarCaminos();
			},
		});
		caja.replaceChildren(...controlesConReloj(T.sigue, alAzar, laMejor, [elegirYo, terminar], T.notaSigue));
		return;
	}

	const lista = el(
		"ul",
		{ class: "caminos-lista" },
		posibles.map((o) => {
			const nodo = estado.nodos.get(o.k);
			return el(
				"li",
				{},
				el(
					"button",
					{ type: "button", class: "camino", "data-rel": o.rel, onclick: () => anadirVoz(o.k, o.rel) },
					el("span", { class: "camino-rel", text: T.rel[o.rel] }),
					el("span", { class: "tarjeta-meta", text: nombrePais(nodo.pais) }),
					el("span", { class: "camino-texto", text: cortar(nodo.texto, 160) }),
				),
			);
		}),
	);
	caja.replaceChildren(
		el("p", { class: "caminos-titulo", text: T.porDonde }),
		lista,
		el(
			"div",
			{ class: "acciones" },
			el("button", {
				type: "button",
				class: "boton-sec",
				text: T.eligePagina,
				onclick: () => {
					estado.modo = "sorpresa";
					pintarCaminos();
				},
			}),
			terminar,
		),
	);
}

// ---------- Cierre ----------

function enlace() {
	return `${location.origin}${location.pathname}#h=${estado.camino.map((p) => p.k).join(".")}`;
}

function cerrar() {
	pararReloj();
	$("caminos").replaceChildren();
	history.replaceState(null, "", `#h=${estado.camino.map((p) => p.k).join(".")}`);
	pintarCierre();
	mostrar("cierre");
	desplazar($("cierre"));
}

function pintarCierre() {
	const nodos = estado.camino.map((p) => estado.nodos.get(p.k));
	const paises = [];
	for (const n of nodos) if (!paises.includes(n.pais)) paises.push(n.pais);

	const contenido = [
		el(
			"p",
			{ class: "resumen" },
			T.resumen(paises.length, nodos.length, paisEnFrase(paises[0]), paisEnFrase(paises[paises.length - 1])),
		),
		pintarRaiz(nodos),
	];

	const cifras = elegirCifras(nodos);
	if (cifras.length) {
		const total = numero.format(estado.datos.meta.totales.n);
		contenido.push(
			el(
				"ul",
				{ class: "cifras" },
				cifras.map(({ nodo, stat }) =>
					el(
						"li",
						{ class: "cifra" },
						el("span", { class: "cifra-n", text: T.pct(decimal.format(stat.g)) }),
						el(
							"p",
							{ class: "cifra-texto" },
							T.cifra(total, stat.nombre, T.contexto[nodo.ch - 1], paisEnFrase(nodo.pais)),
						),
					),
				),
			),
		);
	}

	const tesis = elegirTesis(nodos);
	if (tesis) contenido.push(pintarTesis(tesis));

	contenido.push(pintarCompartir());
	$("cierreContenido").replaceChildren(...contenido);

	const camino = $("cierreContenido").querySelector(".raiz-camino");
	if (camino) camino.style.setProperty("--largo", Math.ceil(camino.getTotalLength()));
}

function statsDe(nodo) {
	const delCapitulo = (estado.datos.estadisticas || {})[String(nodo.ch)] || {};
	return (nodo.etiquetas || [])
		.filter((e) => e !== "Other" && delCapitulo[e])
		.map((e) => ({ etiqueta: e, ...delCapitulo[e] }));
}

function elegirCifras(nodos) {
	// Una cifra por voz, como mucho tres, empezando por las etiquetas más compartidas.
	const salida = [];
	const usadas = new Set();
	for (const nodo of nodos) {
		const mejor = statsDe(nodo)
			.filter((s) => !usadas.has(s.etiqueta))
			.sort((a, b) => b.g - a.g)[0];
		if (mejor) {
			salida.push({ nodo, stat: mejor });
			usadas.add(mejor.etiqueta);
		}
	}
	return salida.sort((a, b) => b.stat.g - a.stat.g).slice(0, 3);
}

function elegirTesis(nodos) {
	// La etiqueta del camino donde España o Latinoamérica más se separan de la media.
	let mejor = null;
	for (const nodo of nodos) {
		for (const s of statsDe(nodo)) {
			if (s.es === null || s.la === null || s.es === undefined || s.la === undefined) continue;
			const distancia = Math.max(Math.abs(s.es - s.g), Math.abs(s.la - s.g));
			if (distancia >= 2 && (!mejor || distancia > mejor.distancia)) mejor = { nodo, stat: s, distancia };
		}
	}
	return mejor;
}

function pintarTesis({ nodo, stat }) {
	const filas = [
		[T.espana, stat.es],
		[T.latam, stat.la],
		[T.mundo, stat.g],
	];
	const maximo = Math.max(...filas.map((f) => f[1]));
	const barras = el(
		"ul",
		{ class: "barras" },
		filas.map(([nombre, valor]) => {
			const relleno = el("span", { class: "barra-valor" });
			relleno.style.setProperty("--v", ((100 * valor) / maximo).toFixed(1));
			return el(
				"li",
				{ class: "barra" },
				el("span", { text: nombre }),
				el("span", { class: "barra-pista", "aria-hidden": "true" }, relleno),
				el("span", { class: "barra-n", text: T.pct(decimal.format(valor)) }),
			);
		}),
	);
	return el(
		"aside",
		{ class: "tesis" },
		el("h3", { text: T.tesisTitulo }),
		el("p", {}, T.tesisTexto(stat.nombre, T.contexto[nodo.ch - 1])),
		barras,
		el("p", { class: "tarjeta-meta", text: T.tesisNota }),
	);
}

function posicion(k, ch) {
	const h = parseInt(k.slice(0, 6), 16);
	return { x: 90 + (h % 500), y: 40 + (ch - 1) * 56 + (((h >> 9) % 21) - 10) };
}

function pintarRaiz(nodos) {
	const alto = 40 + 8 * 56 + 40;
	const raiz = svg("svg", {
		class: "raiz",
		viewBox: `0 0 640 ${alto}`,
		role: "img",
		"aria-label": T.raizEtiqueta(nodos.length),
	});

	for (let ch = 1; ch <= 9; ch++) {
		const y = 40 + (ch - 1) * 56;
		raiz.append(svg("line", { class: "raiz-guia", x1: 70, x2: 610, y1: y, y2: y }));
		raiz.append(svg("text", { class: "raiz-cap", x: 24, y: y + 4, text: T.romanos[ch - 1] }));
	}

	// El resto del grafo, de fondo: unas cuantas voces por capítulo.
	const porCapitulo = new Map();
	for (const n of estado.datos.nodos) {
		const lista = porCapitulo.get(n.ch) || [];
		if (lista.length < 28) {
			lista.push(n);
			porCapitulo.set(n.ch, lista);
		}
	}
	for (const lista of porCapitulo.values()) {
		for (const n of lista) {
			const p = posicion(n.k, n.ch);
			raiz.append(svg("circle", { class: "raiz-fondo", cx: p.x, cy: p.y, r: 2 }));
		}
	}

	const puntos = nodos.map((n) => ({ ...posicion(n.k, n.ch), pais: n.pais }));
	let d = `M ${puntos[0].x} ${puntos[0].y}`;
	for (let i = 1; i < puntos.length; i++) {
		const a = puntos[i - 1];
		const b = puntos[i];
		const medio = (b.y - a.y) / 2;
		d += ` C ${a.x} ${a.y + medio}, ${b.x} ${b.y - medio}, ${b.x} ${b.y}`;
	}
	raiz.append(svg("path", { class: "raiz-camino", d }));
	for (const p of puntos) {
		raiz.append(svg("circle", { class: "raiz-nodo", cx: p.x, cy: p.y, r: 6 }));
		raiz.append(svg("text", { class: "raiz-pais", x: p.x + 11, y: p.y + 4, text: p.pais }));
	}
	return raiz;
}

function pintarCompartir() {
	const url = enlace();
	const campo = el("input", { class: "enlace", type: "text", readonly: true, value: url, "aria-label": T.enlaceEtiqueta });
	const estadoTexto = el("p", { class: "estado", role: "status" });
	campo.addEventListener("focus", () => campo.select());

	async function compartir() {
		try {
			if (navigator.share) {
				await navigator.share({ title: document.title, url });
				return;
			}
			await navigator.clipboard.writeText(url);
			estadoTexto.textContent = T.copiado;
		} catch (e) {
			if (e && e.name === "AbortError") return;
			campo.focus();
			estadoTexto.textContent = T.copiaAMano;
		}
	}

	return el(
		"div",
		{ class: "compartir" },
		el("p", { text: T.compartirTexto }),
		el(
			"div",
			{ class: "acciones" },
			el("button", { type: "button", class: "boton", onclick: compartir, text: T.compartir }),
			el("button", { type: "button", class: "boton-sec", onclick: otraHistoria, text: T.otra }),
		),
		campo,
		estadoTexto,
	);
}

function otraHistoria() {
	pararReloj();
	estado.camino = [];
	history.replaceState(null, "", location.pathname);
	mostrar("historia", false);
	mostrar("cierre", false);
	mostrar("semillas", false);
	desplazar($("inicio"));
	$("inicio").querySelector(".modo").focus({ preventScroll: true });
}

// ---------- Historia compartida ----------

function leerEnlace() {
	const m = location.hash.match(/^#h=([0-9a-f.]+)$/);
	if (!m) return null;
	const claves = m[1].split(".").filter(Boolean);
	if (!claves.length || claves.length > 9 || !claves.every((k) => CLAVE.test(k))) return [];
	if (!claves.every((k) => estado.nodos.has(k))) return [];
	const capitulos = claves.map((k) => estado.nodos.get(k).ch);
	if (!capitulos.every((ch, i) => i === 0 || ch > capitulos[i - 1])) return [];
	return claves;
}

function abrirCompartida(claves) {
	pararReloj();
	estado.camino = [];
	$("voces").replaceChildren();
	mostrar("historia");
	mostrar("compartida");
	for (const k of claves) anadirVoz(k, null, { enfocar: false });
	pintarCierre();
	mostrar("cierre");
}

// ---------- Arranque ----------

async function arrancar() {
	for (const boton of document.querySelectorAll(".modo")) {
		boton.addEventListener("click", () => empezarModo(boton.dataset.modo));
	}
	$("otrasSemillas").addEventListener("click", pintarSemillas);

	try {
		await cargarDatos();
	} catch {
		$("inicio").append(el("p", { class: "error", role: "alert", text: T.error }));
		for (const boton of document.querySelectorAll(".modo")) boton.disabled = true;
		return;
	}

	abrirDesdeEnlace();
	// Si alguien pega otro enlace de historia en la misma pestaña.
	window.addEventListener("hashchange", abrirDesdeEnlace);
}

function abrirDesdeEnlace() {
	const claves = leerEnlace();
	if (claves && claves.length) {
		abrirCompartida(claves);
		desplazar($("historia"));
	} else if (claves) {
		$("inicio").append(el("p", { class: "error", role: "alert", text: T.enlaceRoto }));
	}
}

arrancar();
