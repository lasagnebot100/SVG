// Vorschau und Regler im Webview. Spricht nur mit extension.js.
"use strict";
const vscode = acquireVsCodeApi();
const $ = (id) => document.getElementById(id);
const canvas = $("canvas"), ctx = canvas.getContext("2d");
let shown = "", queue = Promise.resolve();
const nice = (v) => (+v).toLocaleString("de-AT", { maximumFractionDigits: 3 });

async function draw(svg, clears) {
  const url = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" }));
  const img = new Image();
  try {
    img.src = url;
    await img.decode();
    if (clears) ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
  } catch (e) { /* ein kaputtes Bild überspringen */ }
  URL.revokeObjectURL(url);
}

function build(params, values) {
  const key = JSON.stringify(params.map((p) => [p.name, p.min, p.max, p.step, p.choices]));
  if (key === shown) return;                       // sonst verliert ein Regler beim Ziehen den Halt
  shown = key;
  $("params").replaceChildren(...params.map((p) => {
    const label = document.createElement("label"), text = document.createElement("span"), out = document.createElement("output");
    text.textContent = p.label || p.name; label.title = p.help || "";
    const value = p.name in values ? values[p.name] : p.default;
    const send = (v) => vscode.postMessage({ type: "param", name: p.name, value: v });
    let field;
    if (p.choices && p.choices.length) {
      field = document.createElement("select");
      for (const [v, t] of p.choices) field.add(new Option(t, v, false, String(v) === String(value)));
      field.onchange = () => send(field.value);
    } else {
      field = document.createElement("input");
      if (typeof value === "boolean") { field.type = "checkbox"; field.checked = value; field.onchange = () => send(field.checked); }
      else if (typeof value === "number" && p.min != null && p.max != null) {
        field.type = "range"; field.min = p.min; field.max = p.max; field.step = p.step || "any"; field.value = value; out.value = nice(value);
        field.oninput = () => { out.value = nice(field.value); send(+field.value); };
      } else { field.value = value; field.onchange = () => send(field.value); }
    }
    field.dataset.param = p.name;
    label.append(text, out, field);
    return label;
  }));
}

addEventListener("message", ({ data: m }) => {
  if (m.type === "error") { $("error").textContent = m.text; $("error").hidden = false; return; }
  $("error").hidden = true;
  if (m.type === "sketch") {
    const k = Math.min(3, 1600 / Math.max(m.width, m.height)), w = Math.round(m.width * k), h = Math.round(m.height * k);
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    $("seed").value = m.seed;
    build(m.params, m.values);
  } else if (m.type === "frame") queue = queue.then(() => draw(m.svg, m.clears));
});
$("random").onclick = () => vscode.postMessage({ type: "random" });
$("export").onclick = () => vscode.postMessage({ type: "export" });
$("seed").onchange = () => vscode.postMessage({ type: "seed", value: Math.max(1, Math.round(+$("seed").value) || 1) });
vscode.postMessage({ type: "ready" });
