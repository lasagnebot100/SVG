/* plotart Studio – der Code läuft mit: Wer rechts einen Regler, eine Farbe, einen Griff oder eine Ebene verändert, sieht
   links dieselbe Stelle im Code sich ändern, kurz hervorgehoben.
   state.params bleibt die Quelle für das Bild, der Text im Code spiegelt sie. Zu jeder Stelle merkt sich base den Text, wie er
   beim Öffnen oder nach der letzten Änderung von Hand war: darauf führen „Zurücksetzen“ und Rückgängig zurück.
   Geändert werden nur feste Werte (param("Anzahl", 40, …)). Rechnungen wie param("Größe", breite / 2) bleiben unberührt.
   Oben stehen reine Funktionen (scan, literal, write …), sie werden mit Node geprüft: tests/test_codesync.py */
"use strict";
const CodeSync = (() => {
  // ================================================================== Code lesen
  const STRING = /^(?:"""[^]*?"""|'''[^]*?'''|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')/;
  const HASH = new Set(["python", "r"]);                    // Kommentare mit #, sonst mit // und /* */
  const VALUE = /^(?:[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?[lf]?|true|false|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')$/i;
  const NUM = "[-+]?(?:\\d+\\.?\\d*|\\.\\d+)(?:e[-+]?\\d+)?", PAIR = `[\\[(]\\s*${NUM}\\s*,\\s*${NUM}\\s*[\\])]`;
  const POINT = new RegExp(`^${NUM}\\s*,\\s*${NUM}$`, "i"), POINTS = new RegExp(`^\\[\\s*${PAIR}(?:\\s*,\\s*${PAIR})*\\s*,?\\s*\\]$`, "i");

  /** Länge von Text oder Kommentar ab i, sonst 0 */
  function skip(src, i, lang) {
    const c = src[i];
    if (c === '"' || c === "'") return (STRING.exec(src.slice(i, i + 20000)) || [c])[0].length;
    if (c === "`" && lang !== "python") { const e = src.indexOf("`", i + 1); return e < 0 ? src.length - i : e + 1 - i; }
    if (HASH.has(lang) ? c === "#" : c === "/" && src[i + 1] === "/") { const e = src.indexOf("\n", i); return (e < 0 ? src.length : e) - i; }
    if (!HASH.has(lang) && c === "/" && src[i + 1] === "*") { const e = src.indexOf("*/", i + 2); return (e < 0 ? src.length : e + 2) - i; }
    return 0;
  }
  /** Argumente ab der öffnenden Klammer: { args: [{ from, to, key }], end } oder null */
  function argsAt(src, open, lang) {
    const args = []; let depth = 0, from = open + 1;
    const push = (to) => {
      let a = from, b = to;
      while (a < b && /\s/.test(src[a])) a++;
      while (b > a && /\s/.test(src[b - 1])) b--;
      if (a >= b) return;
      const name = /^([A-Za-z_]\w*)\s*=(?!=)\s*/.exec(src.slice(a, b));
      args.push(name ? { from: a + name[0].length, to: b, key: name[1], start: a } : { from: a, to: b, key: null, start: a });
    };
    for (let i = open; i < src.length; i++) {
      const n = skip(src, i, lang);
      if (n) { i += n - 1; continue; }
      const c = src[i];
      if ("([{".includes(c)) depth++;
      else if (")]}".includes(c)) { if (--depth === 0) { push(i); return { args, end: i }; } }
      else if (c === "," && depth === 1) { push(i); from = i + 1; }
    }
    return null;
  }
  const unquote = (t) => t.slice(1, -1).replace(/\\(.)/g, "$1");
  const isText = (t) => /^(["'])(?!\1\1)[^]*\1$/.test(t);

  /** Alle Stellen, die ein Bedienelement rechts beschreibt: { id, kind, name, from, to, text, open } */
  function scan(src, lang) {
    if (lang === "openscad") return scanScad(src);
    const out = [], count = {}, CALL = /^(?:plotart_)?(param|handles?|layer|layer_order)\s*\(/;
    for (let i = 0; i < src.length; i++) {
      const n = skip(src, i, lang);
      if (n) { i += n - 1; continue; }
      if (!/[phl]/.test(src[i]) || i && /[\w.$]/.test(src[i - 1]) && !/\bplotart\.$/.test(src.slice(Math.max(0, i - 9), i)) || /\b(def|function|fun)\s+$/.test(src.slice(Math.max(0, i - 12), i))) continue;
      const m = CALL.exec(src.slice(i, i + 40));
      if (!m) continue;
      const call = argsAt(src, i + m[0].length - 1, lang);
      if (!call) continue;
      const { args, end } = call, kind = m[1], text = (a) => src.slice(a.from, a.to);
      const by = (key, k) => args.find(a => a.key === key) || (args[k] && !args[k].key ? args[k] : undefined);
      const add = (name, from, to, more = {}) => {
        const id = kind + ":" + name, nr = count[id] = (count[id] || 0) + 1;
        if (nr > 1 && kind !== "layer") return;             // ein zweiter Aufruf mit demselben Namen liest denselben Regler
        out.push({ id: nr > 1 ? id + "#" + nr : id, kind, name, from, to, text: src.slice(from, to), call: i, ...more });
      };
      if (kind === "layer_order") { add("", args[0]?.start ?? end, end); continue; }
      const first = by("name", 0);
      if (!first || !isText(text(first))) continue;
      const name = unquote(text(first));
      if (kind === "param") {
        const v = by("default", 1);
        if (v && VALUE.test(text(v))) add(name, v.from, v.to, { open: lang === "python" && !by("max", 3) && !args.some(a => a.key === "options") });
      } else if (kind === "handle") {
        if (args.length === 3 && !args.some(a => a.key) && POINT.test(src.slice(args[1].from, args[2].to))) add(name, args[1].from, args[2].to);
      } else if (kind === "handles") {
        if (args.length === 2 && POINTS.test(text(args[1]))) add(name, args[1].from, args[1].to);
      } else if (args.slice(1).every(a => VALUE.test(text(a)))) add(name, first.to, end);
    }
    return out;
  }
  function scanScad(src) {                                  // breite = 20; // [5:50]
    const out = [], LINE = /^([ \t]*(\$?[A-Za-z_]\w*)[ \t]*=[ \t]*)([^;\n]+?)[ \t]*;/gm;
    let depth = 0, at = 0;
    for (let m; (m = LINE.exec(src)); ) {
      for (; at < m.index; at++) { const n = skip(src, at, "openscad"); if (n) at += n - 1; else if (src[at] === "{") depth++; else if (src[at] === "}") depth--; }
      const from = m.index + m[1].length;
      if (!depth && at === m.index && VALUE.test(m[3]) && !out.some(s => s.name === m[2])) out.push({ id: "param:" + m[2], kind: "param", name: m[2], from, to: from + m[3].length, text: m[3], call: m.index });
    }
    return out;
  }

  // ================================================================== Werte schreiben
  const number = (v) => String(+Number(v).toFixed(6)).replace("-0", (t, i, s) => s === "-0" ? "0" : t);
  /** Wert so geschrieben, wie er dort stand: 40 → 55, 0.5 → 1.0, 60L → 80L, 'rot' → 'blau', TRUE → FALSE */
  function literal(value, was) {
    if (/^(true|false)$/i.test(was)) {
      const t = value ? "true" : "false";
      return was === was.toUpperCase() ? t.toUpperCase() : /^[TF]/.test(was) ? t[0].toUpperCase() + t.slice(1) : t;
    }
    if (isText(was)) { const q = was[0]; return q + String(value).replace(/[\\"']/g, (c) => c === "\\" || c === q ? "\\" + c : c) + q; }
    if (!Number.isFinite(Number(value))) return was;
    const suffix = (/[lf]$/i.exec(was) || [""])[0], text = number(value);
    return (/[.e]/i.test(was) && !/[.e]/i.test(text) ? text + ".0" : text) + suffix;
  }
  function parse(text) {
    if (/^(true|false)$/i.test(text)) return /^t/i.test(text);
    return isText(text) ? unquote(text) : parseFloat(text);
  }
  const pair = (p) => p.map(v => number(Math.round(v * 100) / 100)).join(", ");
  const LAYER = { opacity: { at: 1, std: 1 }, blend: { at: 2, std: "normal" }, visible: { at: 3, std: true } };
  /** Was hinter dem Namen einer Ebene steht: ', opacity=0.5' → { opacity: 0.5, blend: "normal", visible: true } */
  function layerValues(text) {
    const own = Object.fromEntries(Object.entries(LAYER).map(([k, d]) => [k, d.std]));
    const src = "(0" + text + ")", { args } = argsAt(src, 0, "python");
    args.forEach((a, i) => { const k = a.key || Object.keys(LAYER)[i - 1]; if (i && k in own) own[k] = parse(src.slice(a.from, a.to)); });
    return own;
  }
  function layerText(was, set) {
    const wish = {}, own = layerValues(was);
    if (set.opacity != null) wish.opacity = set.opacity;
    if (set.blend != null) wish.blend = set.blend;
    if (set.hidden != null) wish.visible = !set.hidden;
    let text = was;
    for (const [k, v] of Object.entries(wish)) {
      if (own[k] === v) continue;
      const src = "(0" + text + ")", { args } = argsAt(src, 0, "python");
      const a = args.find((x, i) => x.key === k || !x.key && i === LAYER[k].at);
      const lit = k === "opacity" ? number(v) : k === "blend" ? JSON.stringify(v) : v ? "True" : "False";
      text = a ? text.slice(0, a.from - 2) + lit + text.slice(a.to - 2) : `${text.trimEnd()}, ${k}=${lit}`;
    }
    return text;
  }
  /** Was an dieser Stelle stehen soll. base: der ursprüngliche Text */
  function wanted(site, base, params) {
    const layers = params.__layers__ || {};
    if (site.kind === "layer") return layerText(base, layers.set?.[site.name] || {});
    if (site.kind === "layer_order") return layers.order?.length ? layers.order.map(n => JSON.stringify(n)).join(", ") : base;
    const v = params[site.name];
    if (v === undefined || v === null) return base;
    if (site.kind === "param") return typeof v === "object" ? base : same(v, base) ? base : literal(v, base);
    if (!Array.isArray(v) || !v.length) return base;
    return site.kind === "handle" ? pair(v[0]) : `[${v.map(p => `(${pair(p)})`).join(", ")}]`;
  }
  const same = (v, text) => { const p = parse(text); return typeof p === "number" ? p === Number(v) : p === v; };

  // ================================================================== im Studio
  let base = {}, last = {}, writing = false;
  const marks = new Map();
  const params = () => state.params;
  const off = () => !cm || NodeEditor.isActive() || state.lang === "python" && Werke.hasNodes();
  const sites = () => scan(getCode(), state.lang);

  /** Anderer Code ist offen: Was jetzt dasteht, ist der Ausgangspunkt. saved: gemerkte Ausgangswerte (Neustart) */
  function reset(saved) { base = { ...saved }; last = {}; for (const m of marks.values()) m.clear(); marks.clear(); }

  /** Aus persist(): schreibt jede Änderung von rechts an ihre Stelle im Code */
  function mirror() {
    if (writing || off()) return;
    let list = sites();
    const order = params().__layers__?.order || [], first = list.find(s => s.kind === "layer");
    if (state.lang === "python" && first && !list.some(s => s.kind === "layer_order") && order.length) { addOrder(first); list = sites(); }
    const todo = [];
    for (const s of list) {
      const from = base[s.id] ?? s.text, want = wanted(s, from, params());
      if (!(s.id in base) || last[s.id] !== undefined && last[s.id] !== s.text && want !== s.text) base[s.id] = s.text;
      last[s.id] = s.text;
      const text = wanted(s, base[s.id], params());
      if (text !== s.text) todo.push([s, text]);
    }
    if (!todo.length) return;
    write(() => { for (const [s, text] of todo.reverse()) put(s, text); });
  }
  function write(work) {
    writing = true;
    try { cm.operation(work); } finally { writing = false; }
    updateFileLabel();
  }
  function put(s, text) {
    if (s.kind === "layer_order" && base[s.id] === "" && !text) {        // die Zeile war nicht da, also weg damit
      const line = cm.posFromIndex(s.from).line;
      cm.replaceRange("", { line, ch: 0 }, { line: line + 1, ch: 0 }, "*regler:" + s.id); delete base[s.id]; delete last[s.id];
      return;
    }
    const from = cm.posFromIndex(s.from);
    cm.replaceRange(text, from, cm.posFromIndex(s.to), "*regler:" + s.id);     // ein Zug am Regler ist ein einziger Schritt
    last[s.id] = text;
    flash(s.id, from, cm.posFromIndex(s.from + text.length));
  }
  function addOrder(layer) {                                // Reihenfolge: eigene Zeile vor der ersten Ebene
    const line = cm.posFromIndex(layer.call).line, indent = /^\s*/.exec(cm.getLine(line))[0];
    write(() => cm.replaceRange(indent + "layer_order()\n", { line, ch: 0 }, undefined, "*regler:layer_order:"));
    base["layer_order:"] = last["layer_order:"] = "";
  }

  /** Aus onCodeChange(): Der Wert im Code wurde von Hand geändert, dann gilt er und nicht mehr der Regler */
  function edited(change) {
    if (writing) return true;
    if (off()) return false;
    const back = /^(undo|redo)/.test(change?.origin || "");
    let hit = false;
    for (const s of sites()) {
      const was = last[s.id];
      last[s.id] = s.text;
      if (was === undefined) { base[s.id] ??= s.text; continue; }
      if (was === s.text) continue;
      hit = true;
      const p = params(), lay = p.__layers__;
      if (back && base[s.id] !== undefined && s.kind === "param" && s.text !== base[s.id]) { p[s.name] = parse(s.text); continue; }
      if (s.kind === "layer") { if (lay?.set) delete lay.set[s.name]; }
      else if (s.kind === "layer_order") { if (lay) lay.order = []; }
      else delete p[s.name];
      if (!back || s.kind !== "param") base[s.id] = s.text;
    }
    if (hit) state.specSig = null;                          // die Regler rechts zeigen den neuen Wert
    return false;
  }

  /** Der Code ohne die Änderungen von rechts: Beispiele bleiben erkennbar, übersetzte Sprachen müssen nicht neu übersetzen */
  function plain(src = getCode()) {
    for (const s of scan(src, state.lang).reverse()) {
      if (!(s.id in base) || s.text === base[s.id] || s.text !== last[s.id]) continue;
      if (s.kind === "layer_order" && base[s.id] === "") { const a = src.lastIndexOf("\n", s.from) + 1, b = src.indexOf("\n", s.to) + 1; src = src.slice(0, a) + src.slice(b || src.length); }
      else src = src.slice(0, s.from) + base[s.id] + src.slice(s.to);
    }
    return src;
  }
  /** Aus buildParams(): Vorgabe und Bereich eines Reglers bleiben stehen, während er selbst den Code verändert */
  function settle(specs, old) {
    if (off() || !Array.isArray(specs)) return specs;
    const found = new Map(sites().filter(s => s.kind === "param").map(s => [s.name, s]));
    return specs.map(p => {
      const s = found.get(p.name), from = s && base[s.id];
      if (!from || from === s.text) return p;
      const o = s.open && old.find(x => x.name === p.name && x.kind === p.kind), v = params()[p.name], first = parse(from);
      const range = o && (p.kind === "int" || p.kind === "float") && v >= o.min && v <= o.max ? { min: o.min, max: o.max, step: o.step } : {};
      return { ...p, default: p.kind === "choice" ? String(first) : first, ...range };
    });
  }
  const layerOwn = (name) => { const t = base["layer:" + name]; return t === undefined ? null : layerValues(t); };

  // ---------------------------------------------------------------- hervorheben
  function flash(id, from, to, cls = "cm-sync") {
    marks.get(id)?.clear();
    const m = cm.markText(from, to, { className: cls }), timers = [];
    marks.set(id, { clear() { timers.forEach(clearTimeout); m.clear(); } });
    timers.push(setTimeout(() => { const r = m.find(); if (r) { m.clear(); const f = cm.markText(r.from, r.to, { className: cls + " fade" });
      timers.push(setTimeout(() => { f.clear(); marks.delete(id); }, 700)); } }, 1300));
    if (!cm.hasFocus()) cm.scrollIntoView({ from, to }, 60);
  }
  /** Die Stelle zeigen, ohne etwas zu ändern (Maus über einem Regler) */
  function point(kind, name, on = true) {
    marks.get("zeigen")?.clear(); marks.delete("zeigen");
    if (!on || off()) return;
    const s = sites().find(x => x.kind === kind && x.name === name);
    if (!s) return;
    const m = cm.markText(cm.posFromIndex(s.from), cm.posFromIndex(s.to), { className: "cm-sync-at" });
    marks.set("zeigen", m);
  }
  const has = (kind, name) => !off() && sites().some(s => s.kind === kind && s.name === name);

  return { scan, literal, parse, wanted, layerValues, layerText, reset, mirror, edited, plain, settle, layerOwn, flash, point, has, bases: () => base };
})();
if (typeof module !== "undefined") module.exports = CodeSync;
