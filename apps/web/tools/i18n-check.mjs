// CI check: every locale has exactly the same keys and placeholders as English (REQ-I18-001).
import { readFileSync } from "node:fs";

const load = (f) => {
  const src = readFileSync(new URL(`../src/i18n/${f}.ts`, import.meta.url), "utf8");
  const map = new Map();
  for (const m of src.matchAll(/^\s*"([^"]+)":\s*"((?:[^"\\]|\\.)*)",?\s*$/gm)) map.set(m[1], m[2]);
  return map;
};
const ph = (s) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort().join(",");

const en = load("en");
let failed = false;
for (const loc of ["zh", "ar"]) {
  const d = load(loc);
  for (const [k, v] of en) {
    if (!d.has(k)) { console.error(`[${loc}] missing key ${k}`); failed = true; }
    else if (ph(d.get(k)) !== ph(v)) { console.error(`[${loc}] placeholder mismatch in ${k}`); failed = true; }
  }
  for (const k of d.keys()) if (!en.has(k)) { console.error(`[${loc}] unused key ${k}`); failed = true; }
}
console.log(failed ? "i18n check FAILED" : `i18n check passed (${en.size} keys x 3 locales)`);
process.exit(failed ? 1 : 0);
