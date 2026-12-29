// Hilfsprogramm für tests/test_typescript.py: ts-worker.js ohne Browser. Eingabe: JSON-Liste von Aufträgen, Ausgabe: Ergebnisse.
const fs = require("fs"), path = require("path"), vm = require("vm");
const STATIC = path.join(__dirname, "../plotart/static"), blobs = new Map(), results = [];
const box = { console, Response, Blob, DecompressionStream, Uint8Array, performance, setTimeout, clearTimeout,
  fetch: async (name) => new Response(fs.readFileSync(path.join(STATIC, name))),
  URL: { createObjectURL: (b) => { blobs.set("blob:1", b.text); return "blob:1"; }, revokeObjectURL() {} },
  importScripts: (url) => vm.runInContext(blobs.get(url), box), postMessage: (m) => results.push(m) };
box.Blob = class extends Blob { constructor(parts, o) { super(parts, o); if (o) this.text = parts.join(""); } };
box.self = box; vm.createContext(box);
vm.runInContext(fs.readFileSync(path.join(STATIC, "ts-worker.js"), "utf8"), box);
(async () => {
  for (const [id, job] of JSON.parse(fs.readFileSync(0, "utf8")).entries()) await box.self.onmessage({ data: { id, ...job } });
  process.stdout.write(JSON.stringify(results));
})();
