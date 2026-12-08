// Copies the Python model and the self-hosted Pyodide runtime into public/ so the app works offline.
import { cpSync, mkdirSync, existsSync } from "node:fs";
mkdirSync("public/pyodide", { recursive: true });
cpSync("python/circuits.py", "public/circuits.py");
for (const f of ["pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]) {
  const src = `node_modules/pyodide/${f}`;
  if (!existsSync(src)) throw new Error(`Missing ${src}: run npm install first`);
  cpSync(src, `public/pyodide/${f}`);
}
console.log("assets ready");
