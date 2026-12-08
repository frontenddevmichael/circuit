import { loadPyodide } from "pyodide";

// All circuit maths lives in python/circuits.py. This file only loads it and passes JSON across.
export async function initPython() {
  const base = import.meta.env.BASE_URL;
  const py = await loadPyodide({ indexURL: `${base}pyodide/` });
  py.runPython(await (await fetch(`${base}circuits.py`)).text());
  const specs = JSON.parse(py.globals.get("specs_json")());
  const stepFn = py.globals.get("step_json");
  // step: new slider values + the key just moved -> { params, limits, result }, with linked sliders already followed.
  const step = (id, params, changed) => JSON.parse(stepFn(id, JSON.stringify(params), changed || ""));
  return { specs, step };
}
