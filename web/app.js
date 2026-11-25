/* Nómina Clara: interfaz. Una pregunta por pantalla; el cálculo lo hace el motor de Python en un
   Web Worker (motor.js). Todo el texto que viene de archivos o del motor se inserta como texto
   (textContent), nunca como HTML. */
"use strict";

// ------------------------------------------------------------------ motor
const motor = new Worker("motor.js");
const pendientes = new Map();
let siguienteId = 1;
let motorListo = false;
motor.onmessage = (e) => {
  const m = e.data;
  if (m.tipo === "estado") {
    motorListo = m.texto === "Motor listo";
    document.getElementById("estado-motor").textContent = m.texto;
    document.body.dataset.motor = motorListo ? "listo" : "cargando";
    return;
  }
  const p = pendientes.get(m.id);
  if (!p) return;
  pendientes.delete(m.id);
  m.ok ? p.resolve(m.res) : p.reject(new Error(m.error));
};
function llamar(fn, args, transferir) {
  return new Promise((resolve, reject) => {
    const id = siguienteId++;
    pendientes.set(id, { resolve, reject });
    motor.postMessage({ id, fn, args }, transferir || []);
  });
}

// ------------------------------------------------------------------ utilidades
function el(tag, attrs, ...hijos) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else if (k === "texto") n.textContent = v;
    else if (k === "style") n.style.cssText = v;          // CSSOM: permitido por la CSP (style-src 'self')
    else n.setAttribute(k, v === true ? "" : v);
  }
  for (const h of hijos.flat(Infinity)) if (h !== null && h !== undefined && h !== false) n.append(h);
  return n;
}
const fmt = new Intl.NumberFormat("es-CO", { maximumFractionDigits: 0 });
const pesos = (x) => "$ " + fmt.format(Math.round(x));
function numero(txt) {
  if (txt === null || txt === undefined) return NaN;
  let s = String(txt).trim().replace(/[$\s]/g, "");
  if (!s) return NaN;
  if (/^\d{1,3}(\.\d{3})+(,\d+)?$/.test(s)) s = s.replace(/\./g, "").replace(",", ".");
  else if (/^\d{1,3}(,\d{3})+(\.\d+)?$/.test(s)) s = s.replace(/,/g, "");
  else s = s.replace(",", ".");
  return /^\d+(\.\d+)?$/.test(s) ? Number(s) : NaN;
}
const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
               "octubre", "noviembre", "diciembre"];
function quincenasRecientes(n) {
  const hoy = new Date();
  let a = hoy.getFullYear(), m = hoy.getMonth() + 1, q = hoy.getDate() >= 16 ? 2 : 1;
  const out = [];
  for (let i = 0; i < n; i++) {
    const ultimo = new Date(a, m, 0).getDate();
    out.push({ valor: `${a}-${m}-${q}`, texto: q === 1 ? `1 al 15 de ${MESES[m - 1]} de ${a}` : `16 al ${ultimo} de ${MESES[m - 1]} de ${a}` });
    if (q === 2) q = 1; else { q = 2; m -= 1; if (m === 0) { m = 12; a -= 1; } }
  }
  return out;
}
const app = () => document.getElementById("app");
function pantalla(...hijos) {
  const a = app();
  a.replaceChildren(...hijos);
  a.focus({ preventScroll: true });
  window.scrollTo(0, 0);
}

// ------------------------------------------------------------------ flujos
const MOTIVOS = [
  ["renuncia", "Renuncié", ["indefinido", "fijo", "obra_labor"]],
  ["sin_justa_causa", "Me despidieron sin justa causa", ["indefinido", "fijo", "obra_labor"]],
  ["justa_causa", "Me despidieron con justa causa", ["indefinido", "fijo", "obra_labor"]],
  ["mutuo_acuerdo", "Lo terminamos de mutuo acuerdo", ["indefinido", "fijo", "obra_labor"]],
  ["vencimiento_plazo", "Se venció el plazo del contrato", ["fijo"]],
  ["fin_obra", "Terminó la obra o labor", ["obra_labor"]],
  ["incumplimiento_empleador", "Renuncié porque el empleador incumplió gravemente", ["indefinido", "fijo", "obra_labor"]],
];
const HORAS = [
  ["nocturnas", "¿Cuántas horas trabajó de noche (de 7 p. m. a 6 a. m.), sin contar extras?"],
  ["dominicales_diurnas", "¿Cuántas horas trabajó de día en domingo o festivo?"],
  ["dominicales_nocturnas", "¿Cuántas horas trabajó de noche en domingo o festivo?"],
  ["extra_diurnas", "¿Cuántas horas extra hizo de día?"],
  ["extra_nocturnas", "¿Cuántas horas extra hizo de noche?"],
];

const FLUJOS = {
  trabajador: {
    titulo: "¿Me pagaron bien esta quincena?",
    pasos: [
      { id: "salario", tipo: "dinero", pregunta: "¿Cuál es su salario mensual?", ayuda: "El salario básico del contrato, sin auxilio de transporte ni extras." },
      { id: "quincena", tipo: "opciones_lista", pregunta: "¿De qué quincena hablamos?", opciones: () => quincenasRecientes(24) },
      { id: "especiales", tipo: "opciones", pregunta: "¿Trabajó de noche, en domingo o festivo, o hizo horas extra?",
        opciones: [{ valor: "si", texto: "Sí" }, { valor: "no", texto: "No" }] },
      ...HORAS.map(([k, p]) => ({ id: "h_" + k, tipo: "horas", pregunta: p, ayuda: "Escriba 0 si no aplica.",
                                  mostrarSi: (e) => e.especiales === "si" })),
      { id: "pagado", tipo: "dinero", opcional: true, pregunta: "¿Cuánto recibió en total (neto)?",
        ayuda: "Lo que le consignaron o le entregaron. Si no lo sabe, siga sin escribir nada." },
    ],
    async calcular(e) {
      const [anio, mes, quincena] = e.quincena.split("-").map(Number);
      const horas = {};
      for (const [k] of HORAS) horas[k] = e.especiales === "si" ? (e["h_" + k] || 0) : 0;
      const r = await llamar("revisar_quincena", { salario_mensual: e.salario, anio, mes, quincena, horas,
                                                   pagado: e.pagado ?? null });
      return resultadoTrabajador(r);
    },
  },
  liquidacion: {
    titulo: "Liquidación del contrato",
    pasos: [
      { id: "fecha_ingreso", tipo: "fecha", pregunta: "¿Qué día empezó a trabajar?" },
      { id: "fecha_retiro", tipo: "fecha", pregunta: "¿Cuál fue su último día de trabajo?" },
      { id: "tipo", tipo: "opciones", pregunta: "¿Qué tipo de contrato tenía?",
        opciones: [{ valor: "indefinido", texto: "A término indefinido" }, { valor: "fijo", texto: "A término fijo" },
                   { valor: "obra_labor", texto: "Por obra o labor" }] },
      { id: "fecha_fin_pactada", tipo: "fecha", mostrarSi: (e) => e.tipo !== "indefinido",
        pregunta: "¿Cuándo terminaba el contrato según lo pactado?", ayuda: "La fecha final del plazo o la fecha estimada de fin de la obra." },
      { id: "motivo", tipo: "opciones", pregunta: "¿Por qué terminó el contrato?",
        opciones: (e) => MOTIVOS.filter((m) => m[2].includes(e.tipo)).map(([valor, texto]) => ({ valor, texto })) },
      { id: "salario", tipo: "dinero", pregunta: "¿Cuál era su salario mensual?", casilla: { id: "integral", texto: "Es salario integral" } },
      { id: "vacaciones", tipo: "horas", pregunta: "¿Cuántos días de vacaciones disfrutó en todo el contrato?", ayuda: "Escriba 0 si no tomó vacaciones." },
    ],
    async calcular(e) {
      const r = await llamar("liquidar_contrato", {
        fecha_ingreso: e.fecha_ingreso, fecha_retiro: e.fecha_retiro, tipo: e.tipo, motivo: e.motivo,
        salario_mensual: e.salario, fecha_fin_pactada: e.tipo !== "indefinido" ? e.fecha_fin_pactada : null,
        dias_vacaciones_disfrutados: e.vacaciones || 0, salario_integral: !!e.integral,
      });
      return resultadoLiquidacion(r);
    },
  },
  empleador: {
    titulo: "Revisar un cuadro de turnos",
    pasos: [
      { id: "archivo", tipo: "archivo", pregunta: "Suba su cuadro de turnos",
        ayuda: "Archivo CSV o Excel (.xlsx), una fila por turno. Use códigos en vez de nombres." },
      { id: "salario_defecto", tipo: "dinero", mostrarSi: (e) => e._faltaSalario,
        pregunta: "¿Cuál es el salario mensual de quienes no lo tienen en el archivo?",
        ayuda: "Algunas personas del cuadro no traen salario_mensual. Se usará este valor para ellas." },
    ],
    async alSalir(paso, e) {
      if (paso.id !== "archivo") return;
      const r = await llamar("analizar_cuadro", { contenido: e.archivo.bytes.slice(), nombre: e.archivo.nombre });
      e._previo = r;
      e._faltaSalario = !r.error && r.personas.some((p) => p.error && p.error.startsWith("Falta el salario"));
    },
    async calcular(e) {
      let r = e._previo;
      if (e._faltaSalario) {
        r = await llamar("analizar_cuadro", { contenido: e.archivo.bytes.slice(), nombre: e.archivo.nombre,
                                              salario_por_defecto: e.salario_defecto });
      }
      return resultadoEmpleador(r);
    },
  },
};

// ------------------------------------------------------------------ inicio
function inicio() {
  history.replaceState(null, "", "#inicio");
  const b = (flujo, titulo, texto) => el("button", { class: "boton-grande", "data-flujo": flujo, onclick: () => empezar(flujo) },
    el("strong", { texto: titulo }), el("span", { texto }));
  pantalla(
    el("h1", { texto: "Cuentas claras de nómina" }),
    el("p", { class: "ayuda", texto: "Recargos, horas extra, quincena y liquidación según la ley colombiana. Cada peso con la norma de la que sale." }),
    el("div", { class: "opciones-inicio" },
      b("trabajador", "¿Me pagaron bien esta quincena?", "Soy trabajador o trabajadora"),
      b("liquidacion", "Liquidación al terminar el contrato", "Cesantías, prima, vacaciones e indemnización"),
      b("empleador", "Revisar un cuadro de turnos", "Soy empleador: recargos, alertas y costo total"),
    ),
  );
}

// ------------------------------------------------------------------ asistente: una pregunta por pantalla
let flujo = null, estado = {}, indice = 0;

function empezar(nombre) {
  flujo = FLUJOS[nombre];
  flujo.nombre = nombre;
  estado = {};
  indice = 0;
  history.pushState(null, "", "#" + nombre);
  mostrarPaso();
}
const visibles = () => flujo.pasos.filter((p) => !p.mostrarSi || p.mostrarSi(estado));

function mostrarPaso() {
  const pasos = visibles();
  const paso = pasos[indice];
  const total = pasos.length;
  const error = el("p", { class: "error", role: "alert", id: "error" });
  let leer;
  const campo = [];
  const idCampo = "campo-" + paso.id;

  if (paso.tipo === "dinero" || paso.tipo === "horas") {
    const valor = estado[paso.id];
    const inp = el("input", { type: "text", inputmode: paso.tipo === "dinero" ? "numeric" : "decimal", id: idCampo,
                              autocomplete: "off", value: valor ?? "", placeholder: paso.tipo === "dinero" ? "Ej.: 1.750.905" : "0" });
    const vista = el("p", { class: "ayuda", id: "vista-" + paso.id });
    const actualizar = () => { const n = numero(inp.value); vista.textContent = paso.tipo === "dinero" && !isNaN(n) ? pesos(n) : ""; };
    inp.addEventListener("input", actualizar);
    actualizar();
    campo.push(inp, vista);
    let casilla = null;
    if (paso.casilla) {
      casilla = el("input", { type: "checkbox", id: "campo-" + paso.casilla.id, checked: !!estado[paso.casilla.id] });
      campo.push(el("label", { class: "casilla" }, casilla, paso.casilla.texto));
    }
    leer = () => {
      if (casilla) estado[paso.casilla.id] = casilla.checked;
      if (!inp.value.trim()) {
        if (paso.opcional) { estado[paso.id] = null; return true; }
        if (paso.tipo === "horas") { estado[paso.id] = 0; return true; }
        error.textContent = "Escriba un valor."; return false;
      }
      const n = numero(inp.value);
      if (isNaN(n) || n < 0) { error.textContent = "Escriba solo números (por ejemplo 1.750.905)."; return false; }
      if (paso.tipo === "horas" && n > 400) { error.textContent = "Revise el número: es demasiado alto."; return false; }
      estado[paso.id] = n; return true;
    };
  } else if (paso.tipo === "fecha") {
    const inp = el("input", { type: "date", id: idCampo, value: estado[paso.id] || "", min: "1991-01-01", max: "2040-12-31" });
    campo.push(inp);
    leer = () => {
      if (!/^\d{4}-\d{2}-\d{2}$/.test(inp.value)) { error.textContent = "Elija una fecha."; return false; }
      estado[paso.id] = inp.value; return true;
    };
  } else if (paso.tipo === "opciones") {
    const ops = typeof paso.opciones === "function" ? paso.opciones(estado) : paso.opciones;
    const grupo = el("div", { class: "lista-opciones", role: "radiogroup" },
      ops.map((o) => el("label", { class: "opcion" },
        el("input", { type: "radio", name: paso.id, value: o.valor, checked: estado[paso.id] === o.valor }), o.texto)));
    campo.push(grupo);
    leer = () => {
      const s = grupo.querySelector("input:checked");
      if (!s) { error.textContent = "Elija una opción."; return false; }
      estado[paso.id] = s.value; return true;
    };
  } else if (paso.tipo === "opciones_lista") {
    const ops = paso.opciones(estado);
    const sel = el("select", { id: idCampo }, ops.map((o) => el("option", { value: o.valor, selected: estado[paso.id] === o.valor, texto: o.texto })));
    campo.push(sel);
    leer = () => { estado[paso.id] = sel.value; return true; };
  } else if (paso.tipo === "archivo") {
    const inp = el("input", { type: "file", id: idCampo, accept: ".csv,.xlsx,.txt" });
    campo.push(inp,
      el("p", { class: "ayuda" }, "Plantillas: ",
        el("a", { href: "plantillas/cuadro_turnos.xlsx", download: true, texto: "Excel" }), " · ",
        el("a", { href: "plantillas/cuadro_turnos.csv", download: true, texto: "CSV" }),
        ". El archivo se lee en su navegador: no se sube a ningún servidor."));
    leer = async () => {
      const f = inp.files && inp.files[0];
      if (!f && estado.archivo) return true;
      if (!f) { error.textContent = "Elija un archivo."; return false; }
      if (f.size > 5 * 1024 * 1024) { error.textContent = "El archivo pesa más de 5 MB."; return false; }
      estado.archivo = { nombre: f.name, bytes: new Uint8Array(await f.arrayBuffer()) };
      return true;
    };
  }

  const siguiente = el("button", { class: "boton", id: "siguiente", texto: indice === total - 1 ? "Ver resultado" : "Siguiente" });
  const atras = el("button", { class: "boton secundario", id: "atras", texto: "Atrás" });
  atras.addEventListener("click", () => { if (indice === 0) inicio(); else { indice--; mostrarPaso(); } });
  const form = el("form", { novalidate: true },
    el("div", { class: "progreso", "aria-hidden": "true" }, el("span", { style: `width:${Math.round(100 * (indice + 1) / (total + 1))}%` })),
    el("p", { class: "ayuda", texto: `${flujo.titulo} · paso ${indice + 1} de ${total}` }),
    el("label", { class: "pregunta", for: idCampo, texto: paso.pregunta }),
    paso.ayuda ? el("p", { class: "ayuda", texto: paso.ayuda }) : null,
    campo, error,
    el("div", { class: "acciones" }, atras, siguiente));
  form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    error.textContent = "";
    siguiente.disabled = true;
    try {
      if (!(await leer())) return;
      if (flujo.alSalir) {
        siguiente.textContent = motorListo ? "Leyendo…" : "Preparando el motor…";
        await flujo.alSalir(paso, estado);
      }
      const ahora = visibles();
      const pos = ahora.indexOf(paso);
      if (pos < ahora.length - 1) { indice = pos + 1; mostrarPaso(); }
      else await resultado();
    } catch (e) {
      error.textContent = "No se pudo calcular: " + e.message;
    } finally {
      siguiente.disabled = false;
    }
  });
  pantalla(form);
  const primero = form.querySelector("input,select");
  if (primero && primero.type !== "file" && primero.type !== "radio") primero.focus();
}

async function resultado() {
  pantalla(el("p", { class: "cargando", id: "calculando",
                     texto: motorListo ? "Calculando…" : "Calculando… la primera vez se descarga el motor (unos 6 MB)." }));
  let nodo;
  try { nodo = await flujo.calcular(estado); }
  catch (e) { nodo = el("p", { class: "error", texto: "No se pudo calcular: " + e.message }); }
  pantalla(nodo, el("div", { class: "acciones" },
    el("button", { class: "boton secundario", id: "corregir", texto: "Corregir datos", onclick: () => { indice = visibles().length - 1; mostrarPaso(); } }),
    el("button", { class: "boton", id: "volver", texto: "Inicio", onclick: inicio })));
}

// ------------------------------------------------------------------ resultados
function renglon(concepto, valor, cita, extra) {
  const n = [el("div", { class: "renglon" + (extra && extra.total ? " total" : ""), "data-concepto": concepto, "data-valor": String(valor) },
    el("span", { texto: concepto }), el("span", { class: "valor", texto: pesos(valor) }))];
  if (cita) n.push(el("details", { class: "cita" }, el("summary", { texto: "¿De dónde sale?" }), el("p", { texto: cita })));
  return n;
}
function lista(clase, items) {
  return items && items.length ? el("ul", { class: clase }, items.map((t) => el("li", { texto: t }))) : null;
}
function bloqueFuentes(r) {
  if (!r.fuentes || !r.fuentes.length) return null;
  return el("div", { class: "tarjeta" }, el("h3", { texto: "Normas usadas" }),
    el("ul", { class: "fuentes" }, r.fuentes.map((f) => el("li", {},
      f.url ? el("a", { href: f.url, target: "_blank", rel: "noopener", texto: f.fuente }) : f.fuente, " ",
      el("span", { class: "etiqueta" + (f.estado === "verificado" ? "" : " pendiente"),
                   texto: f.estado === "verificado" ? "verificada " + (f.consultado || "") : "por verificar" })))),
    el("p", { class: "ayuda", texto: r.aviso }));
}
function errorMotor(r) {
  return el("div", { class: "tarjeta", id: "resultado", "data-error": "1" }, el("h2", { texto: "Revise los datos" }),
    el("p", { class: "error", texto: r.error }), el("p", { class: "ayuda", texto: r.aviso }));
}

function resultadoTrabajador(r) {
  if (r.error) return errorMotor(r);
  return el("section", { id: "resultado" },
    el("h2", { texto: "Su quincena: " + r.periodo }),
    r.veredicto ? el("div", { class: "veredicto " + r.veredicto, id: "veredicto", "data-veredicto": r.veredicto, texto: r.mensaje }) : null,
    el("div", { class: "tarjeta" }, el("p", { class: "ayuda", texto: "Debería recibir al menos (neto)" }),
      el("div", { class: "cifra", id: "neto-esperado", "data-valor": String(r.neto_esperado), texto: pesos(r.neto_esperado) })),
    el("div", { class: "tarjeta" }, el("h3", { texto: "Pagos" }), r.pagos.map((p) => renglon(p.concepto, p.valor, p.cita)),
      renglon("Total devengado", r.devengado, null, { total: true })),
    el("div", { class: "tarjeta" }, el("h3", { texto: "Descuentos de ley" }), r.descuentos.map((p) => renglon(p.concepto, p.valor, p.cita)),
      renglon("Total descuentos", r.total_descuentos, null, { total: true })),
    r.retencion && r.retencion.tope_mes > 0 ? el("div", { class: "tarjeta", id: "retencion" },
      el("h3", { texto: "Retención en la fuente" }),
      el("p", { class: "ayuda", texto: "Lo máximo que la empresa puede retener en el mes, sin deducciones. No está restado del neto: búsquelo en el desprendible." }),
      renglon("Tope del mes", r.retencion.tope_mes, r.retencion.detalle.join(" · ") + " [" + r.retencion.cita + "]")) : null,
    lista("alertas", r.alertas),
    bloqueFuentes(r));
}

function resultadoLiquidacion(r) {
  if (r.error) return errorMotor(r);
  return el("section", { id: "resultado" },
    el("h2", { texto: "Su liquidación" }),
    el("div", { class: "tarjeta" }, el("p", { class: "ayuda", texto: `Total a pagar (${r.dias_servicio} días de servicio)` }),
      el("div", { class: "cifra", id: "total-liquidacion", "data-valor": String(r.total), texto: pesos(r.total) })),
    el("div", { class: "tarjeta" }, el("h3", { texto: "Qué incluye" }), r.rubros.map((x) => renglon(x.concepto, x.valor, x.cita))),
    r.alertas.length ? el("div", {}, el("h3", { texto: "Tenga en cuenta" }), lista("alertas", r.alertas)) : null,
    r.supuestos.length ? el("div", {}, el("h3", { texto: "Supuestos del cálculo" }), lista("problemas", r.supuestos)) : null,
    bloqueFuentes(r));
}

function resultadoEmpleador(r) {
  if (r.error) return errorMotor(r);
  const graves = r.problemas.filter((p) => p.grave).length;
  return el("section", { id: "resultado" },
    el("h2", { texto: "Resultado del cuadro" }),
    el("div", { class: "tarjeta" }, el("p", { class: "ayuda", texto: "Costo total del mes para la empresa" }),
      el("div", { class: "cifra", id: "total-costo", "data-valor": String(r.total_costo), texto: pesos(r.total_costo) }),
      el("p", { class: "ayuda" }, "De eso, recargos y horas extra: ",
        el("strong", { id: "total-recargos", "data-valor": String(r.total_recargos), texto: pesos(r.total_recargos) }))),
    r.problemas.length ? el("div", { class: "tarjeta", id: "problemas" },
      el("h3", { texto: graves ? `El archivo tiene ${graves} error(es): esas filas no se contaron` : "Avisos sobre el archivo" }),
      el("ul", { class: "problemas" }, r.problemas.map((p) => el("li", { class: p.grave ? "grave" : "", texto: p.texto })))) : null,
    lista("alertas", r.avisos_generales),
    r.personas.map((p) => p.error
      ? el("div", { class: "tarjeta persona", "data-empleado": p.empleado }, el("h3", { texto: p.empleado }), el("p", { class: "error", texto: p.error }))
      : el("details", { class: "tarjeta persona", "data-empleado": p.empleado, "data-costo": String(p.costo_total) },
          el("summary", {}, el("strong", { texto: p.empleado }), ` · ${p.turnos} turnos, ${p.horas} h · ${pesos(p.costo_total)}`),
          el("h3", { texto: "Recargos y horas extra" }),
          p.lineas.length ? p.lineas.map((l) => renglon(`${l.concepto} (${l.horas} h)`, l.valor, l.citas.join(" · "))) : el("p", { class: "ayuda", texto: "Sin recargos." }),
          renglon("Total recargos", p.total_recargos, null, { total: true }),
          p.alertas.length ? el("div", {}, el("h3", { texto: "Alertas" }), lista("alertas", p.alertas)) : null,
          el("h3", { texto: "Costo del mes" }),
          p.rubros.filter((x) => x.valor).map((x) => renglon(x.concepto, x.valor, x.cita)),
          renglon("Costo total", p.costo_total, null, { total: true }))),
    bloqueFuentes(r));
}

// ------------------------------------------------------------------ arranque
window.addEventListener("popstate", () => inicio());
document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("ir-inicio").addEventListener("click", (e) => { e.preventDefault(); inicio(); });
  const h = location.hash.slice(1);
  if (FLUJOS[h]) empezar(h); else inicio();
});
