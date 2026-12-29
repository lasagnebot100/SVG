// plotart für VS Code: Die Skizze läuft beim Tippen mit, Vorschau und Regler stehen daneben.
// Gerechnet wird im plotart-Server auf demselben Computer (dieselben Befehle wie im Studio). Läuft keiner,
// startet die Erweiterung einen und beendet ihn mit VS Code wieder.
"use strict";
const vscode = require("vscode");
const http = require("http");
const path = require("path");
const { spawn } = require("child_process");

const PYTHON = __PYTHON__;                       // das Python, in dem plotart installiert ist
let panel = null, doc = null, server = null, problems = null, log = null, words = null;
let params = {}, seed = 1, known = [], timer = null, running = false, again = false, gen = 0;

const config = (key) => vscode.workspace.getConfiguration("plotart").get(key);

function call(cmd, body, timeout = 60000) {
  return new Promise((resolve, reject) => {
    const data = Buffer.from(JSON.stringify(body || {}));
    const req = http.request({ host: "127.0.0.1", port: config("port"), path: "/api/" + cmd, method: "POST", timeout,
      headers: { "Content-Type": "application/json", "Content-Length": data.length } }, (res) => {
      const parts = [];
      res.on("data", (d) => parts.push(d));
      res.on("end", () => {
        let out;
        try { out = JSON.parse(Buffer.concat(parts).toString()); } catch (e) { return reject(new Error("Auf diesem Port läuft etwas anderes als plotart.")); }
        out.error ? reject(new Error(out.error)) : resolve(out);
      });
    });
    req.on("timeout", () => req.destroy(new Error("plotart antwortet nicht.")));
    req.on("error", reject);
    req.end(data);
  });
}

/** Läuft plotart? Sonst starten und warten, bis es antwortet. */
let starting = null;
function ensureServer() {
  starting = starting || start().finally(() => { starting = null; });
  return starting;
}
async function start() {
  try { await call("sketch_reference", {}, 3000); return; } catch (e) { if (e.code !== "ECONNREFUSED") throw e; }
  // Ein fremder Ordner darf nicht bestimmen, welches Programm startet: Workspace Trust und scope "machine"
  if (!vscode.workspace.isTrusted) throw new Error("Bitte zuerst diesem Ordner vertrauen (Workspace Trust).");
  const own = config("command"), folder = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath;
  const args = ["studio", "--no-browser", "--port", String(config("port"))];
  if (folder) args.push("--ordner", folder);
  // ohne Shell, damit ein Ordnername nie als Befehl gelesen wird; -P: Dateien im Ordner verdecken keine Module
  server = own ? spawn(own, args, { cwd: folder }) : spawn(PYTHON, ["-P", "-m", "plotart", ...args], { cwd: folder });
  let failed = null;
  server.on("error", (e) => { failed = e; });
  server.on("exit", (code) => { failed = failed || new Error(`plotart hat sich beendet (${code}). Mehr unter Ausgabe > plotart.`); server = null; });
  server.stdout.on("data", (d) => log.append(d.toString()));
  server.stderr.on("data", (d) => log.append(d.toString()));
  for (let i = 0; i < 100; i++) {
    await new Promise((r) => setTimeout(r, 200));
    if (failed) throw new Error("plotart lässt sich nicht starten: " + failed.message);
    try { await call("sketch_reference", {}, 2000); return; } catch (e) { /* noch nicht so weit */ }
  }
  throw new Error("plotart ist nach 20 Sekunden noch nicht bereit.");
}

const isSketch = (d) => d && d.languageId === "python" && (d === doc || /\b(size|param|setup|draw|background)\s*\(/.test(d.getText()));
const post = (m) => { if (panel) panel.webview.postMessage(m); };
const request = () => ({ source: doc.getText(), params, seed });

function mark(error) {
  if (!doc) return;
  if (!error) { problems.delete(doc.uri); return; }
  const line = Math.max(0, Math.min(doc.lineCount - 1, (error.line || 1) - 1));
  const d = new vscode.Diagnostic(doc.lineAt(line).range, error.message, vscode.DiagnosticSeverity.Error);
  d.source = "plotart";
  problems.set(doc.uri, [d]);
}

async function run() {
  if (!panel || !doc) return;
  if (running) { again = true; return; }
  running = true;
  const mine = ++gen;                              // hält eine laufende Animation an
  try {
    await ensureServer();
    const r = await call("sketch_run", request());
    mark(r.sketch_error);
    if (r.log && r.log.trim()) log.append(r.log);
    if (r.sketch_error) post({ type: "error", text: (r.sketch_error.line ? `Zeile ${r.sketch_error.line}: ` : "") + r.sketch_error.message });
    else {
      known = r.params;
      for (const k of Object.keys(params)) if (!known.some((p) => p.name === k)) delete params[k];
      post({ type: "sketch", params: known, values: params, seed, width: r.width, height: r.height, title: path.basename(doc.fileName) });
      if (r.animated) animate(mine, r.fps || 30);
      else post({ type: "frame", svg: r.svg, clears: true });
    }
  } catch (e) { post({ type: "error", text: e.message }); }
  running = false;
  if (again) { again = false; run(); }
}

async function animate(mine, fps) {
  let restart = true;
  while (panel && mine === gen) {
    const t0 = Date.now();
    let r;
    try { r = await call("anim_live", { ...request(), restart }); } catch (e) { post({ type: "error", text: e.message }); return; }
    if (mine !== gen) return;
    restart = false;
    if (r.log) log.append(r.log);
    if (r.sketch_error) { mark(r.sketch_error); post({ type: "error", text: r.sketch_error.message }); return; }
    if (r.frame) post({ type: "frame", svg: r.frame.svg, clears: r.frame.clears || r.frame.index === 0 });
    await new Promise((res) => setTimeout(res, Math.max(1, 1000 / fps - (Date.now() - t0))));
  }
}

function soon() { clearTimeout(timer); timer = setTimeout(run, config("delay")); }

function preview(context) {
  const editor = vscode.window.activeTextEditor;
  if (editor && editor.document.languageId === "python") use(editor.document);
  if (!doc) { vscode.window.showInformationMessage("Zuerst eine Skizze (.py) öffnen."); return; }
  if (panel) { panel.reveal(undefined, true); run(); return; }
  const media = vscode.Uri.joinPath(context.extensionUri, "media");
  panel = vscode.window.createWebviewPanel("plotart", "plotart", { viewColumn: vscode.ViewColumn.Beside, preserveFocus: true },
    { enableScripts: true, retainContextWhenHidden: true, localResourceRoots: [media] });
  const script = panel.webview.asWebviewUri(vscode.Uri.joinPath(media, "preview.js"));
  const style = panel.webview.asWebviewUri(vscode.Uri.joinPath(media, "preview.css"));
  panel.webview.html = `<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src blob: data:; style-src ${panel.webview.cspSource}; script-src ${panel.webview.cspSource}">
<link rel="stylesheet" href="${style}"></head><body>
<div id="stage"><canvas id="canvas" role="img" aria-label="Vorschau der Skizze"></canvas></div>
<p id="error" role="alert" hidden></p>
<div id="bar"><button id="random">Neuer Zufall</button><label>Seed <input id="seed" type="number" min="1" step="1"></label><button id="export">Speichern</button></div>
<div id="params"></div><script src="${script}"></script></body></html>`;
  panel.webview.onDidReceiveMessage((m) => {
    if (m.type === "ready") run();
    else if (m.type === "param") { params[m.name] = m.value; if (known.length) run(); }
    else if (m.type === "seed") { seed = m.value; run(); }
    else if (m.type === "random") randomSeed();
    else if (m.type === "export") exportPicture();
  });
  panel.onDidDispose(() => { panel = null; gen++; problems.clear(); });
}

function use(d) {
  if (doc && doc.uri.toString() === d.uri.toString()) { doc = d; return; }
  doc = d; params = {}; seed = 1; known = [];
}
function randomSeed() { seed = 1 + Math.floor(Math.random() * 999999); run(); }

async function exportPicture() {
  if (!doc) return;
  const base = doc.isUntitled ? "skizze" : doc.fileName.replace(/\.py$/, "");
  const target = await vscode.window.showSaveDialog({ defaultUri: vscode.Uri.file(base + ".svg"), filters: { SVG: ["svg"], PNG: ["png"] } });
  if (!target) return;
  try {
    await ensureServer();
    const png = /\.png$/i.test(target.path);
    const r = await call(png ? "sketch_png" : "sketch_run", { ...request(), scale: 2 });
    if (r.sketch_error) throw new Error(r.sketch_error.message);
    await vscode.workspace.fs.writeFile(target, png ? Buffer.from(r.png_base64, "base64") : Buffer.from(r.svg, "utf8"));
    vscode.window.showInformationMessage("Gespeichert: " + path.basename(target.fsPath));
  } catch (e) { vscode.window.showErrorMessage("plotart: " + e.message); }
}

async function example(context) {
  try {
    await ensureServer();
    const { examples } = await call("sketch_examples");
    const pick = await vscode.window.showQuickPick(examples.map((e) => ({ label: e.name, description: e.title, e })), { matchOnDescription: true, placeHolder: "Beispiel suchen" });
    if (!pick) return;
    await vscode.window.showTextDocument(await vscode.workspace.openTextDocument({ language: "python", content: pick.e.source }));
    preview(context);
  } catch (e) { vscode.window.showErrorMessage("plotart: " + e.message); }
}

/** Alle Funktionen von plotart, für Vorschläge beim Tippen und Erklärungen beim Zeigen. */
async function reference() {
  if (!words) {
    const { reference: groups } = await call("sketch_reference", {}, 3000);
    words = new Map(groups.flatMap((g) => g.entries.map((e) => [e.name, { ...e, category: g.category }])));
  }
  return words;
}

function activate(context) {
  problems = vscode.languages.createDiagnosticCollection("plotart");
  log = vscode.window.createOutputChannel("plotart");
  const add = (...x) => context.subscriptions.push(...x);
  add(problems, log,
    vscode.commands.registerCommand("plotart.preview", () => preview(context)),
    vscode.commands.registerCommand("plotart.random", randomSeed),
    vscode.commands.registerCommand("plotart.export", exportPicture),
    vscode.commands.registerCommand("plotart.example", () => example(context)),
    vscode.workspace.onDidChangeTextDocument((e) => { if (panel && doc && e.document === doc) soon(); }),
    vscode.window.onDidChangeActiveTextEditor((e) => {
      if (panel && e && e.document !== doc && isSketch(e.document)) { use(e.document); run(); }
    }),
    vscode.languages.registerCompletionItemProvider("python", {
      async provideCompletionItems(d) {
        if (!isSketch(d)) return;
        try {
          return [...(await reference()).values()].map((e) => {
            const item = new vscode.CompletionItem({ label: e.name, description: "plotart" }, vscode.CompletionItemKind.Function);
            item.detail = e.name + e.sig; item.documentation = e.doc;
            item.insertText = new vscode.SnippetString(e.name + "($0)");
            return item;
          });
        } catch (e) { return undefined; }            // plotart läuft noch nicht
      },
    }),
    vscode.languages.registerHoverProvider("python", {
      async provideHover(d, pos) {
        const range = d.getWordRangeAtPosition(pos);
        if (!range || !isSketch(d)) return;
        try {
          const e = (await reference()).get(d.getText(range));
          return e && new vscode.Hover(new vscode.MarkdownString().appendCodeblock(e.name + e.sig, "python").appendText(e.doc));
        } catch (err) { return undefined; }
      },
    }));
}

function deactivate() { if (server) server.kill(); }
module.exports = { activate, deactivate };
