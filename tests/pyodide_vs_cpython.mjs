import { loadPyodide } from "../node_modules/pyodide/pyodide.mjs";
import fs from "node:fs";
const py = await loadPyodide();
py.runPython(fs.readFileSync("python/circuits.py", "utf8"));
const run = py.globals.get("compute_json"), cases = JSON.parse(fs.readFileSync("/tmp/cases.json", "utf8"));
let bad = 0, maxd = 0;
const cmp = (a, b, path) => {
  if (typeof a === "number" && typeof b === "number") { const d = Math.abs(a - b) / Math.max(1, Math.abs(b)); maxd = Math.max(maxd, d); if (d > 1e-9) { bad++; if (bad < 5) console.log("DIFF", path, a, b); } }
  else if (a && typeof a === "object") { for (const k of Object.keys(a)) cmp(a[k], b?.[k], path + "." + k); }
  else if (a !== b) { bad++; if (bad < 5) console.log("DIFF", path, a, b); }
};
for (const [id, p, ref] of cases) cmp(JSON.parse(run(id, JSON.stringify(p))), ref, id);
console.log("Pyodide vs CPython:", cases.length, "cases, mismatches:", bad, ", max relative difference:", maxd);
