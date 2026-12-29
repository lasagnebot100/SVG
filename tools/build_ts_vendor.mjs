/* TypeScript, Three.js und ihre Typen für das Studio zusammenpacken (plotart/static/vendor/*.pack).

   Nur nötig, wenn neue Fassungen ins Programm sollen. In einem leeren Ordner außerhalb des Projekts:

     npm init -y
     npm install --ignore-scripts three@0.188.0 @types/three@0.188.0 typescript@6.0.3 @types/p5@1.7.7 opentype.js@1.3.4 esbuild@0.28.2
     node <Projekt>/tools/build_ts_vendor.mjs .

   Eine .pack-Datei ist gzip-gepacktes JSON { Name: Inhalt }. TypeScript 6 ist die letzte Fassung, die in
   JavaScript geschrieben ist und deshalb im Browser läuft; TypeScript 7 ist ein Programm für den Computer. */
import { readFileSync, readdirSync, statSync, writeFileSync, existsSync } from "node:fs";
import { createRequire } from "node:module";
import { gzipSync } from "node:zlib";
import path from "node:path";
import { fileURLToPath } from "node:url";

const base = path.resolve(process.argv[2] || "."), mods = path.join(base, "node_modules");
const out = path.join(path.dirname(fileURLToPath(import.meta.url)), "../plotart/static/vendor");
const require = createRequire(path.join(base, "package.json")), esbuild = require("esbuild"), ts = require("typescript");
const read = (...p) => readFileSync(path.join(mods, ...p), "utf8");
const version = (name) => JSON.parse(read(name, "package.json")).version;
const minify = (code) => esbuild.transformSync(code, { minify: true, legalComments: "inline", target: "es2022", charset: "utf8" }).code;
function* walk(dir) {
  for (const f of readdirSync(dir).sort()) {
    const p = path.join(dir, f);
    if (statSync(p).isDirectory()) yield* walk(p); else yield p;
  }
}
function pack(name, content) {
  const data = gzipSync(JSON.stringify(content), { level: 9 });
  writeFileSync(path.join(out, name), data);
  console.log(name, Math.round(data.length / 1024), "KB,", Object.keys(content).length, "Einträge");
}

// ---- TypeScript mit den deutschen Meldungen
pack("typescript.pack", { version: version("typescript"), "typescript.js": minify(read("typescript/lib/typescript.js")),
  de: read("typescript/lib/de/diagnosticMessages.generated.json") });

// ---- Three.js und seine Zusätze: relative Importe werden zu festen Namen ("three/addons/…"), weil die Module im
//      abgeschirmten Rahmen als blob:-Adressen laufen
const three = { version: version("three"), "three/core": minify(read("three/build/three.core.js")),
  three: minify(read("three/build/three.module.js").replaceAll(/(["'])\.\/three\.core\.js\1/g, '"three/core"')) };
const jsm = path.join(mods, "three/examples/jsm"), addons = {};
const SKIP = /^(?:tsl|inspector|transpiler|webxr|physics|offscreen|Addons\.js|libs\/(?:ammo|draco|basis|meshopt|rapier|rhino|mikktspace|demuxer|ktx|zstd|surfaces|chevrotain|motion|utif))/;
const OPENTYPE = "three/addons/libs/opentype.module.js";
const imports = (code) => ts.preProcessFile(code, true, true).importedFiles;
/** Importe umbenennen: rename(Name) → neuer Name. Von hinten nach vorne, damit die Stellen stimmen. */
function renameImports(code, rename) {
  for (const f of imports(code).sort((a, b) => b.pos - a.pos)) {
    const at = code.indexOf(f.fileName, f.pos);
    code = code.slice(0, at) + rename(f.fileName) + code.slice(at + f.fileName.length);
  }
  return code;
}
for (const file of walk(jsm)) {
  const rel = path.relative(jsm, file).split(path.sep).join("/");
  if (!rel.endsWith(".js") || SKIP.test(rel)) continue;
  addons["three/addons/" + rel] = renameImports(minify(readFileSync(file, "utf8")), (spec) => spec.includes("/opentype.js@") ? OPENTYPE
    : spec.startsWith(".") ? "three/addons/" + path.posix.normalize(path.posix.join(path.posix.dirname(rel), spec)) : spec);
}
addons[OPENTYPE] = minify(read("opentype.js/dist/opentype.module.js"));
const needs = (code) => imports(code).map((f) => f.fileName);
for (let again = true; again;) {                        // was etwas Fehlendes braucht (WebGPU, TSL, WASM), fällt weg
  again = false;
  for (const [name, code] of Object.entries(addons))
    if (name !== OPENTYPE && needs(code).some((n) => n !== "three" && !(n in addons))) { delete addons[name]; again = true; console.log("  ohne", name); }
}
pack("three.pack", { ...three, ...addons });

// ---- Typen: Sprache, Browser, Three.js, p5.js
const types = {};
for (const f of readdirSync(path.join(mods, "typescript/lib")))
  if (/^lib\.(?:es(?:5|2015|2016|2017|2018|2019|2020|2021|2022)(?:\.(?!full)[\w.]+)?|dom(?:\.iterable|\.asynciterable)?|decorators(?:\.legacy)?)\.d\.ts$/.test(f)) types["/lib/" + f] = read("typescript/lib", f);
for (const pkg of ["three", "p5", "webxr"])
  for (const file of walk(path.join(mods, "@types", pkg)))
    if (/\.d\.ts$|package\.json$/.test(file) && !/webgpu|\btsl\b|\/nodes\/|inspector/.test(file.slice(mods.length)))
      types["/node_modules/" + path.relative(mods, file).split(path.sep).join("/")] = readFileSync(file, "utf8").replace(/^[ \t]*\/\*\*[\s\S]*?\*\/[ \t]*\n/gm, "");      // ohne Beschreibungen
pack("types.pack", types);
if (!existsSync(path.join(out, "TYPESCRIPT-THREE-LICENSE"))) console.log("Achtung: TYPESCRIPT-THREE-LICENSE fehlt");
