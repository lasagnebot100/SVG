/* plotart Studio – TypeScript im Hintergrund (Web Worker): übersetzen, Typen prüfen, Vorschläge beim Tippen.
   Lädt vendor/typescript.pack und vendor/types.pack einmal; danach braucht es kein Netz. Oberfläche: tslang.js. */
"use strict";
let types = null, version = 0;                      // „ts“ legt typescript.js selbst global an
const services = {}, files = { "/skizze.ts": "", "/plotart.d.ts": "" };

async function pack(name) {                       // gzip-gepacktes JSON; manche Server packen es schon beim Senden aus
  const res = await fetch(name);
  if (!res.ok) throw new Error(`${name} fehlt (${res.status})`);
  const data = new Uint8Array(await res.arrayBuffer());
  const plain = data[0] === 0x1f && data[1] === 0x8b ? new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream("gzip"))) : new Response(data);
  return plain.json();
}
const loadTs = async () => {
  if (self.ts) return;
  const p = await pack("vendor/typescript.pack"), url = URL.createObjectURL(new Blob([p["typescript.js"]], { type: "text/javascript" }));
  importScripts(url); URL.revokeObjectURL(url);
  ts.setLocalizedDiagnosticMessages(JSON.parse(p.de));
};

// plotart selbst und die Erweiterungen, für die es keine Typen gibt
const PLOTART = `
interface PlotartHelper {
  /** Seed des Studios: gleicher Seed, gleiches Bild */
  readonly seed: number;
  readonly width: number;
  readonly height: number;
  /** Bildgröße in Pixeln (Three.js) */
  size(width: number, height: number): { width: number; height: number };
  /** Regler im Studio */
  param(name: string, value: number, min?: number, max?: number, step?: number): number;
  param(name: string, value: boolean): boolean;
  param<T extends string>(name: string, value: T, choices: readonly T[]): T;
  param(name: string, value: string): string;
}
declare const plotart: PlotartHelper;
`;
const P5 = `/// <reference path="/node_modules/@types/p5/global.d.ts" />
declare const Matter: any, brush: any, p5grain: any, Hydra: any, Figure: any, keys: any, world: any;
declare function createFigure(...a: any[]): any; declare function createGroup(...a: any[]): any;
declare function createLevel(...a: any[]): any; declare function pixelArt(...a: any[]): any; declare function drawFigures(...a: any[]): any;
declare function applyMonochromaticGrain(...a: any[]): any; declare function applyChromaticGrain(...a: any[]): any;
declare function textureOverlay(...a: any[]): any; declare function textureAnimate(...a: any[]): any;
`;

const options = (strict) => ({
  target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ESNext, moduleResolution: ts.ModuleResolutionKind.Bundler,
  moduleDetection: ts.ModuleDetectionKind.Force, strict, noImplicitAny: strict, skipLibCheck: true, noEmit: true, allowJs: true, types: [],
  lib: ["lib.es2022.d.ts", "lib.dom.d.ts", "lib.dom.iterable.d.ts"], useDefineForClassFields: true,
});
async function service(mode, strict) {
  const key = mode + strict;
  await loadTs();
  types ||= await pack("vendor/types.pack");
  const p5 = "/node_modules/@types/p5/index.d.ts";               // „p5.Vector“ soll auch ohne import p5 gelten
  if (!types[p5].includes("as namespace")) types[p5] += "\nexport as namespace p5;\n";
  files["/plotart.d.ts"] = PLOTART; files["/p5global.d.ts"] = P5;
  const get = (n) => files[n] ?? types[n];
  const dirs = new Set();
  if (!services[key]) {
    for (const n of Object.keys(types)) for (let d = n; (d = d.slice(0, d.lastIndexOf("/"))) && !dirs.has(d);) dirs.add(d);
    services[key] = ts.createLanguageService({
      getCompilationSettings: () => options(strict), getScriptFileNames: () => ["/skizze.ts", "/plotart.d.ts", ...(mode === "p5" ? ["/p5global.d.ts"] : [])],
      getScriptVersion: (n) => n === "/skizze.ts" ? String(version) : "1",
      getScriptSnapshot: (n) => get(n) === undefined ? undefined : ts.ScriptSnapshot.fromString(get(n)),
      getCurrentDirectory: () => "/", getDefaultLibFileName: () => "/lib/lib.es2022.d.ts",
      fileExists: (n) => get(n) !== undefined, readFile: get, directoryExists: (d) => dirs.has(d.replace(/\/$/, "")) || d === "/", getDirectories: () => [],
    });
  }
  return services[key];
}
const setCode = (code) => { if (files["/skizze.ts"] !== code) { files["/skizze.ts"] = code; version++; } };

const report = (code, d) => ({ code: d.code, line: d.start === undefined ? null : code.slice(0, d.start).split("\n").length,
  message: ts.flattenDiagnosticMessageText(d.messageText, "\n").split("\n").slice(0, 3).map((l) => l.trim()).join(" ") });

/** Zeile im Ergebnis → Zeile im Code, aus der Source Map */
function lineMap(map) {
  const B = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/", out = [];
  let src = 0;
  for (const row of map.split(";")) {
    let first = null;
    for (const seg of row.split(",")) if (seg) {
      const v = []; let n = 0, shift = 0;
      for (const ch of seg) { const b = B.indexOf(ch); n |= (b & 31) << shift; if (b & 32) shift += 5; else { v.push(n & 1 ? -(n >> 1) : n >> 1); n = shift = 0; } }
      if (v.length > 3) { src += v[2]; first ??= src + 1; }
    }
    out.push(first ?? out.at(-1) ?? 1);
  }
  return out;
}

const jobs = {
  async compile({ code }) {
    await loadTs();
    const r = ts.transpileModule(code, { fileName: "/skizze.ts", reportDiagnostics: true, compilerOptions: { ...options(false), noEmit: false, sourceMap: true, removeComments: false } });
    const imports = ts.preProcessFile(code, true, true).importedFiles.map((f) => ({ name: f.fileName, line: code.slice(0, f.pos).split("\n").length }));
    return { js: r.outputText.replace(/\n?\/\/# sourceMappingURL=.*\s*$/, ""), lines: lineMap(JSON.parse(r.sourceMapText).mappings), errors: r.diagnostics.map((d) => report(code, d)), imports };
  },
  async check({ code, mode, strict }) {
    const s = await service(mode, strict); setCode(code);
    return s.getSemanticDiagnostics("/skizze.ts").filter((d) => d.category === ts.DiagnosticCategory.Error).map((d) => report(code, d));
  },
  async complete({ code, mode, pos }) {
    const s = await service(mode, false); setCode(code);
    const r = s.getCompletionsAtPosition("/skizze.ts", pos, { includeCompletionsForModuleExports: false }), word = /[\w$]*$/.exec(code.slice(0, pos))[0].toLowerCase();
    const list = (r?.entries || []).filter((e) => e.name.toLowerCase().startsWith(word) && (word || r.isMemberCompletion));
    return { names: list.sort((a, b) => (a.sortText + a.name < b.sortText + b.name ? -1 : 1)).slice(0, 200).map((e) => e.name), word: word.length };
  },
};
self.onmessage = async (e) => {
  const { id, job, ...rest } = e.data;
  try { postMessage({ id, result: await jobs[job](rest) }); } catch (err) { postMessage({ id, error: String(err?.message || err) }); }
};
