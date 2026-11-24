/* Web Worker: corre el motor de Python (Pyodide) en el navegador. Ningún dato sale del equipo:
   lo único que se descarga es código (Pyodide desde jsDelivr y los paquetes de ./paquete/). */
"use strict";
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.29.5/full/";
const LIB = "/home/pyodide/lib";

function estado(texto) { postMessage({ tipo: "estado", texto }); }

async function desempacar(py, nombre) {
  const r = await fetch("paquete/" + nombre);
  if (!r.ok) throw new Error("No se encontró paquete/" + nombre + " (corra: python web/construir.py)");
  py.unpackArchive(await r.arrayBuffer(), "zip", { extractDir: LIB });
}

let conExcel = false;
const listo = (async () => {
  estado("Descargando el motor (una sola vez, unos 6 MB)…");
  importScripts(PYODIDE + "pyodide.js");
  const py = await loadPyodide({ indexURL: PYODIDE });
  estado("Cargando reglas…");
  await py.loadPackage(["pyyaml", "python-dateutil", "six"], { messageCallback: () => {} });
  await desempacar(py, "holidays_co.zip");
  await desempacar(py, "nomina_clara.zip");
  py.runPython(`
import sys, json
sys.path.insert(0, "${LIB}")
import nomina_clara.web_api as api
`);
  estado("Motor listo");
  return py;
})();
listo.catch((e) => estado("No se pudo cargar el motor: " + e.message));

onmessage = async (e) => {
  const { id, fn, args } = e.data;
  try {
    const py = await listo;
    if (!["analizar_cuadro", "revisar_quincena", "liquidar_contrato"].includes(fn)) throw new Error("función desconocida");
    let res;
    if (fn === "analizar_cuadro") {
      if (/\.xlsx?$/i.test(args.nombre) && !conExcel) {
        estado("Cargando lector de Excel…");
        await desempacar(py, "openpyxl.zip");
        conExcel = true;
        estado("Motor listo");
      }
      py.globals.set("CONTENIDO", args.contenido);
      py.globals.set("OPCIONES", JSON.stringify({ nombre: args.nombre, salario_por_defecto: args.salario_por_defecto ?? null }));
      res = py.runPython("json.dumps(api.analizar_cuadro(bytes(CONTENIDO.to_py()), **json.loads(OPCIONES)), ensure_ascii=False)");
      py.globals.delete("CONTENIDO");
    } else {
      py.globals.set("DATOS", JSON.stringify(args));
      res = py.runPython(`json.dumps(api.${fn}(json.loads(DATOS)), ensure_ascii=False)`);
    }
    postMessage({ id, ok: true, res: JSON.parse(res) });
  } catch (err) {
    postMessage({ id, ok: false, error: String(err && err.message || err) });
  }
};
