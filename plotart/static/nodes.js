// Baustein-Editor: Bild aus verbundenen Bausteinen statt aus Code.
// Der Graph wird im Python-Teil (plotart/nodes) in eine normale Skizze übersetzt und landet im Code-Editor;
// Ausführen, Seed, Regler, Speichern und Exporte bleiben damit unverändert Sache des Studios.
// Benutzt aus studio.html: $, state, backend, esc, toast, cm, getCode, setCode, onCodeChange, run, persist …
window.NodeEditor = (() => {
  "use strict";
  const MARK = "# plotart-bausteine ";
  const COLORS = { zahl: "#7b818c", farbe: "#d9822b", punkte: "#2a9d5c", linien: "#1f5fbf", ebene: "#8b4fbf",
                   bild: "#c0397b", ton: "#0f8b8d", koerper: "#b5532a" };
  const CAT_COLORS = { Ausgabe: "var(--ink)", Zeichnen: "#8b4fbf", Ebenen: "#b48ad6", Punkte: "#2a9d5c",
                       "Linien & Formen": "#1f5fbf", Werte: "#7b818c", Mathe: "#a9aeb7", Farbe: "#d9822b",
                       Bilder: "#c0397b", "Ton & Eingabe": "#0f8b8d", "3D": "#b5532a", Simulation: "#6a8f1f", Shader: "#4a4ad0" };
  const FILES = { bild: /\.(png|jpe?g|gif|webp|bmp|tiff?)$/i, ton: /\.(wav|mp3|ogg|flac|m4a)$/i, svg: /\.svg$/i };
  const STARTER = "130_bausteine_punktfeld";
  const WIDTH = 214, WIDE = 400;                                     // breit: Bausteine mit Code-Feld

  let cat = null, defs = {}, casts = new Set();
  let g = { title: "", nodes: [], links: [] };
  let view = { x: 0, y: 0, k: 1 };
  let sel = new Set(), undo = [], redo = [], lastKey = null, lastTime = 0;
  let active = false, applying = false, req = 0, timer = null, lineMap = {}, failed = null, hinted = false, assets = [];
  let root, world, svg, msgBox, menu = null, drag = null;
  const pointers = new Map();

  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const copy = (o) => JSON.parse(JSON.stringify(o));
  const nodeById = (id) => g.nodes.find(n => n.id === id);
  const linkTo = (id, port) => g.links.find(l => l.to[0] === id && l.to[1] === port);
  const fits = (a, b) => a === b || casts.has(a + ">" + b);
  const outType = (id, key) => defs[nodeById(id).type].outputs.find(o => o.key === key).type;

  // ---------------------------------------------------------------- Aufbau
  async function ready() {
    if (cat) return;
    cat = await backend.call("node_catalog", {});
    for (const d of cat.nodes) defs[d.key] = d;
    casts = new Set(cat.casts.map(c => c.join(">")));
    await loadAssets();
    root = $("nodeWrap");
    root.innerHTML = "";
    world = el("div", "nw-world");
    svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("class", "nw-links");
    world.appendChild(svg);
    root.append(world, buildBar());
    msgBox = el("div", "nw-msg"); msgBox.hidden = true; msgBox.setAttribute("role", "status");
    root.appendChild(msgBox);
    root.addEventListener("pointerdown", onDown);
    root.addEventListener("pointermove", onMove);
    root.addEventListener("pointerup", onUp);
    root.addEventListener("pointercancel", onUp);
    root.addEventListener("wheel", onWheel, { passive: false });
    root.addEventListener("dblclick", (e) => { if (isBackground(e.target)) openMenu(local(e)); });
    root.addEventListener("contextmenu", (e) => { if (isBackground(e.target)) { e.preventDefault(); openMenu(local(e)); } });
    root.addEventListener("keydown", onKey);
  }

  async function loadAssets() {                      // Dateien aus daten/ (nur in der Desktop-Version)
    try { assets = DESKTOP ? (await backend.call("asset_list", {})).files.map(f => f.name) : []; } catch (e) { assets = []; }
  }
  const isWide = (d) => !!d && d.settings.some(s => s.kind === "code");
  const widthOf = (n) => isWide(defs[n.type]) ? WIDE : WIDTH;

  function buildBar() {
    const bar = el("div", "nw-bar");
    const btn = (label, title, fn, cls = "") => {
      const b = el("button", "btn " + cls), [sym, text] = label; b.innerHTML = UI.icon(sym) + (text || "");
      if (!text) { b.classList.add("icon"); b.setAttribute("aria-label", title); }
      b.title = title; b.onclick = fn; bar.appendChild(b); return b;
    };
    btn(["plus", "Baustein"], "Baustein hinzufügen (Doppelklick auf die Fläche oder Tabulator)", () => openMenu({ x: 10, y: 50 }), "primary");
    btn(["undo-2"], "Rückgängig (Strg/⌘ + Z)", () => step(undo, redo)).id = "nwUndo";
    btn(["redo-2"], "Wiederholen (Strg/⌘ + Y)", () => step(redo, undo)).id = "nwRedo";
    btn(["maximize"], "Alles zeigen", fit);
    btn(["layout-grid", "Ordnen"], "Bausteine übersichtlich anordnen", arrange);
    const t = el("input"); t.type = "text"; t.id = "nwTitle"; t.placeholder = "Titel"; t.setAttribute("aria-label", "Titel der Skizze");
    t.oninput = () => { remember("title"); g.title = t.value; compileSoon(400); };
    bar.appendChild(t);
    return bar;
  }

  // ---------------------------------------------------------------- Änderungen und Verlauf
  function remember(key = null) {                    // Zustand vor der Änderung merken; Tippen im selben Feld zählt einmal
    const now = performance.now();
    if (key && key === lastKey && now - lastTime < 1200) { lastTime = now; return; }
    lastKey = key; lastTime = now;
    undo.push(copy(g)); if (undo.length > 100) undo.shift();
    redo = [];
    updateButtons();
  }
  function step(from, to) {
    if (!from.length) return;
    to.push(copy(g)); g = from.pop(); lastKey = null;
    sel = new Set([...sel].filter(nodeById));
    render(); compileSoon(0);
  }
  function updateButtons() { $("nwUndo").disabled = !undo.length; $("nwRedo").disabled = !redo.length; }

  function compileSoon(delay = 80) { clearTimeout(timer); timer = setTimeout(compileNow, delay); }
  async function compileNow() {
    clearTimeout(timer); timer = null;
    const id = ++req;
    let r;
    try { r = await backend.call("node_compile", { graph: g }); }
    catch (e) { r = { graph_error: e.message, node: null }; }
    if (id !== req || !active) return;               // inzwischen gibt es Neueres
    if (r.graph_error) { setError(r.graph_error, r.node); return; }
    lineMap = r.lines;
    if (failed || !msgBox.classList.contains("hint")) setError(null);
    if (r.warnings.length) showMessage(r.warnings[0], true);
    else if (undo.length) showMessage(null);
    const old = getCode();
    if (r.source === old) return;
    const moved = r.source.split(MARK)[0] === old.split(MARK)[0];    // nur Lage der Bausteine geändert: Bild bleibt
    applying = true;
    try { setCode(r.source); } finally { applying = false; }
    if (moved) { persist(); updateFileLabel(); return; }
    onCodeChange();
    if (state.live) { clearTimeout(codeTimer); run(60); }
  }
  function showMessage(text, hint = false) {
    msgBox.hidden = !text; msgBox.textContent = text || ""; msgBox.classList.toggle("hint", hint);
  }
  function setError(text, node = null) {
    failed = node;
    showMessage(text);
    for (const n of world.querySelectorAll(".nw-node")) n.classList.toggle("err", n.dataset.id === node);
  }

  // ---------------------------------------------------------------- Zeichnen der Oberfläche
  function setView() {
    world.style.transform = `translate(${view.x}px, ${view.y}px) scale(${view.k})`;
    root.style.backgroundPosition = `${view.x}px ${view.y}px`;
    root.style.backgroundSize = `${22 * view.k}px ${22 * view.k}px`;
  }
  function inputKeys(n) {                            // Eingänge samt der Nummern bei „Ebene 1, 2, 3 …“
    const rows = [];
    for (const p of defs[n.type].inputs) {
      if (!p.multi) { rows.push([p.key, p]); continue; }
      const used = multiLinks(n.id, p.key).length;
      for (let k = 1; k <= used + 1; k++) rows.push([p.key + k, { ...p, label: `${p.label} ${k}`, nr: k, used }]);
    }
    return rows;
  }
  function multiLinks(id, key) {
    const num = (l) => l.to[0] === id && l.to[1].startsWith(key) ? +l.to[1].slice(key.length) : 0;
    return g.links.filter(l => num(l) > 0).sort((a, b) => num(a) - num(b));
  }
  function renumber() {                              // Lücken bei mehrfachen Anschlüssen schließen
    for (const n of g.nodes) for (const p of (defs[n.type] || { inputs: [] }).inputs) {
      if (p.multi) multiLinks(n.id, p.key).forEach((l, k) => { l.to = [n.id, p.key + (k + 1)]; });
    }
  }

  function render() {
    world.querySelectorAll(".nw-node").forEach(e => e.remove());
    for (const n of g.nodes) world.appendChild(renderNode(n));
    if (document.activeElement !== $("nwTitle")) $("nwTitle").value = g.title || "";
    setView(); drawLinks(); updateButtons();
  }

  function renderNode(n) {
    const d = defs[n.type] || { title: "Unbekannt: " + n.type, category: "", doc: "", inputs: [], outputs: [], settings: [] };
    const box = el("div", "nw-node" + (isWide(d) ? " wide" : "") + (sel.has(n.id) ? " sel" : "") + (failed === n.id ? " err" : ""));
    box.dataset.id = n.id;
    box.style.left = n.x + "px"; box.style.top = n.y + "px";
    const head = el("div", "nw-head"); head.title = d.doc;
    const dot = el("i"); dot.style.background = CAT_COLORS[d.category] || "#999";
    const x = el("button", "", "✕"); x.title = "Baustein löschen (Entf)"; x.setAttribute("aria-label", d.title + " löschen");
    x.onclick = () => { sel = new Set([n.id]); removeSelected(); };
    head.append(dot, el("span", "", d.title), x);
    const body = el("div", "nw-body");
    for (const o of d.outputs) {
      const row = el("div", "nw-row out");
      row.append(el("span", "nw-lab", o.label), portDot(n, o.key, o.type, "out", g.links.some(l => l.from[0] === n.id && l.from[1] === o.key)));
      body.appendChild(row);
    }
    for (const s of d.settings) body.appendChild(settingRow(n, s));
    for (const [key, p] of inputKeys(n)) body.appendChild(inputRow(n, key, p));
    box.append(head, body);
    return box;
  }
  function portDot(n, key, type, side, on) {
    const p = el("div", "nw-port" + (on ? " on" : ""));
    p.style.setProperty("--c", COLORS[type]);
    p.title = cat.types[type];
    Object.assign(p.dataset, { node: n.id, port: key, type, side });
    return p;
  }
  function labelled(row, text, input) {
    const lab = el("label", "", text); lab.title = text;
    input.id = "nw-" + (labelled.n = (labelled.n || 0) + 1); lab.htmlFor = input.id;
    row.append(lab, input);
  }
  function change(n, key, value, delay) {
    remember(n.id + "." + key);
    if (n.type === "regler") delete state.params[regName(n)];    // neuer Vorgabewert schlägt den Schieberegler
    if (value === null) delete n.values[key]; else n.values[key] = value;
    if (n.type === "regler") delete state.params[regName(n)];
    compileSoon(delay);
  }
  const regName = (n) => String(n.values.name ?? "Regler").trim().split(/\s+/).join(" ");

  function settingRow(n, s) {
    const row = el("div", "nw-row"), v = n.values[s.key] ?? s.default;
    let i;
    if (s.kind === "choice") {
      i = el("select");
      for (const [val, lab] of s.choices) i.add(new Option(lab, val));
      i.value = v; i.onchange = () => change(n, s.key, i.value);
    } else if (FILES[s.kind]) {
      i = fileSelect(n, s, v);
    } else if (s.kind === "code") {
      i = el("textarea"); i.value = v; i.rows = 14; i.spellcheck = false; i.wrap = "off";
      i.oninput = () => change(n, s.key, i.value, 700);
      row.classList.add("code");
    } else if (s.kind === "bool") {
      i = el("input"); i.type = "checkbox"; i.checked = !!v; i.onchange = () => change(n, s.key, i.checked);
    } else {
      i = el("input"); i.type = s.kind === "number" ? "number" : "text"; i.value = v;
      if (s.kind === "number") i.step = "any";
      i.oninput = () => { if (s.kind !== "number") change(n, s.key, i.value); else if (i.value !== "") change(n, s.key, +i.value); };
    }
    labelled(row, s.label, i);
    return row;
  }
  function fileSelect(n, s, v) {                     // eingebaute Beispiele, eigene Dateien und Hochladen
    const i = el("select"), own = assets.filter(a => FILES[s.kind].test(a));
    if (!v) i.add(new Option("wählen …", ""));
    for (const [val, lab] of s.choices) i.add(new Option(lab, val));
    for (const a of own) i.add(new Option(a, a));
    if (v && ![...i.options].some(o => o.value === v)) i.add(new Option(v, v));
    if (DESKTOP) i.add(new Option("＋ Datei hochladen …", "+"));
    i.value = v;
    i.onchange = () => {
      if (i.value !== "+") return change(n, s.key, i.value, 0);
      i.value = v;
      const f = el("input"); f.type = "file"; f.accept = { bild: "image/*", ton: "audio/*", svg: ".svg" }[s.kind];
      f.onchange = async () => {
        const file = f.files[0];
        if (!file) return;
        await uploadAssets([file]);
        await loadAssets();
        if (assets.includes(file.name) && nodeById(n.id)) { change(nodeById(n.id), s.key, file.name, 0); render(); }
      };
      f.click();
    };
    return i;
  }
  function inputRow(n, key, p) {
    const row = el("div", "nw-row in"), link = linkTo(n.id, key);
    row.appendChild(portDot(n, key, p.type, "in", !!link));
    if (link || !["zahl", "farbe"].includes(p.type)) {
      row.appendChild(el("span", "nw-lab", p.label));
      if (p.nr > 1 && p.nr <= p.used) {
        const up = el("button", "", "↑"); up.title = "Weiter nach unten im Bild (früher zeichnen)";
        up.onclick = () => {
          remember();
          const [a, b] = [linkTo(n.id, key), linkTo(n.id, key.replace(/\d+$/, p.nr - 1))];
          [a.to, b.to] = [b.to, a.to];
          render(); compileSoon(0);
        };
        row.appendChild(up);
      }
      return row;
    }
    const i = el("input"), v = n.values[key] ?? p.default;
    if (p.type === "farbe") {
      i.type = "color"; i.value = v || "#000000"; i.oninput = () => change(n, key, i.value);
    } else {
      i.type = "number"; i.step = p.step || "any"; i.value = v ?? "";
      if (p.min != null) i.min = p.min;
      if (p.max != null) i.max = p.max;
      if (p.auto_label) i.placeholder = p.auto_label;
      i.oninput = () => { if (i.validity.badInput) return; change(n, key, i.value === "" ? null : +i.value); };
    }
    labelled(row, p.label, i);
    if (p.fixed) row.title = p.label + ": gilt beim Start, eine Änderung beginnt von vorne";
    return row;
  }

  function portPos(id, key, side) {
    const p = world.querySelector(`.nw-port[data-node="${CSS.escape(id)}"][data-port="${CSS.escape(key)}"][data-side="${side}"]`);
    if (!p) return null;
    const a = p.getBoundingClientRect(), b = root.getBoundingClientRect();
    return toWorld({ x: a.left + a.width / 2 - b.left, y: a.top + a.height / 2 - b.top });
  }
  function curve(a, b) {
    const d = Math.max(40, Math.abs(b.x - a.x) * 0.45);
    return `M${a.x},${a.y} C${a.x + d},${a.y} ${b.x - d},${b.y} ${b.x},${b.y}`;
  }
  function addPath(a, b, type, cls = "") {
    const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
    p.setAttribute("d", curve(a, b)); p.setAttribute("stroke", COLORS[type]); p.setAttribute("class", cls);
    svg.appendChild(p);
  }
  function drawLinks() {
    svg.textContent = "";
    for (const l of g.links) {
      const a = portPos(l.from[0], l.from[1], "out"), b = portPos(l.to[0], l.to[1], "in");
      if (a && b) addPath(a, b, outType(...l.from));
    }
    if (drag && drag.kind === "link") {
      const fixed = portPos(drag.node, drag.port, drag.side);
      if (fixed) drag.side === "out" ? addPath(fixed, drag.at, drag.type, "temp") : addPath(drag.at, fixed, drag.type, "temp");
    }
  }

  // ---------------------------------------------------------------- Maus, Finger, Tasten
  const local = (e) => { const r = root.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
  const toWorld = (p) => ({ x: (p.x - view.x) / view.k, y: (p.y - view.y) / view.k });
  const isBackground = (t) => t === root || t === world || t === svg;
  function zoomAt(p, f) {
    const k = Math.min(2.5, Math.max(0.15, view.k * f));
    view.x = p.x - (p.x - view.x) * k / view.k; view.y = p.y - (p.y - view.y) * k / view.k; view.k = k;
    setView();
  }
  function onWheel(e) {
    if (menu && menu.contains(e.target) || e.target.tagName === "TEXTAREA" && e.target === document.activeElement) return;
    e.preventDefault();
    const mouse = !e.deltaX && Math.abs(e.deltaY) >= 60;            // Mausrad zoomt, Touchpad verschiebt
    if (e.ctrlKey || e.metaKey || mouse || e.deltaMode) zoomAt(local(e), Math.exp(-(e.deltaMode ? e.deltaY * 30 : e.deltaY) * (e.ctrlKey && !mouse ? 0.01 : 0.0016)));
    else { view.x -= e.deltaX; view.y -= e.deltaY; setView(); }
  }

  function onDown(e) {
    if (menu && !menu.contains(e.target)) closeMenu();
    if (e.target.closest(".nw-menu, .nw-bar, .nw-msg")) return;
    if (e.target.closest("input, select, textarea, button, label")) return;
    pointers.set(e.pointerId, local(e));
    if (pointers.size === 2) {                                       // zwei Finger: verschieben und zoomen
      finishDrag(null); drag = { kind: "pinch" }; return;
    }
    if (e.button === 2) return;
    e.preventDefault();                                              // sonst springt der Fokus nicht aus Eingabefeldern
    if (document.activeElement && root.contains(document.activeElement)) document.activeElement.blur();
    root.focus({ preventScroll: true });
    root.setPointerCapture(e.pointerId);
    const p = local(e), port = e.target.closest(".nw-port"), box = e.target.closest(".nw-node");
    if (port && e.button === 0) return startLink(port, p);
    if (box && e.button === 0) {
      const id = box.dataset.id;
      if (e.shiftKey || e.ctrlKey || e.metaKey) sel.has(id) ? sel.delete(id) : sel.add(id);
      else if (!sel.has(id)) sel = new Set([id]);
      markSelection();
      drag = { kind: "move", start: toWorld(p), from: g.nodes.filter(n => sel.has(n.id)).map(n => [n, n.x, n.y]), before: copy(g), moved: false };
      return;
    }
    if (e.shiftKey && e.button === 0) {
      drag = { kind: "box", start: p, box: el("div", "nw-box") };
      root.appendChild(drag.box);
      return;
    }
    drag = { kind: "pan", last: p, moved: false };
    root.classList.add("panning");
  }
  function onMove(e) {
    if (!pointers.has(e.pointerId)) return;
    const p = local(e);
    if (drag && drag.kind === "pinch" && pointers.size === 2) {
      const [a, b] = [...pointers.values()];
      const m0 = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }, d0 = Math.hypot(a.x - b.x, a.y - b.y);
      pointers.set(e.pointerId, p);
      const [c, d] = [...pointers.values()];
      const m1 = { x: (c.x + d.x) / 2, y: (c.y + d.y) / 2 }, d1 = Math.hypot(c.x - d.x, c.y - d.y);
      view.x += m1.x - m0.x; view.y += m1.y - m0.y;
      zoomAt(m1, d0 > 5 ? d1 / d0 : 1);
      return;
    }
    pointers.set(e.pointerId, p);
    if (!drag) return;
    if (drag.kind === "pan") {
      if (Math.hypot(p.x - drag.last.x, p.y - drag.last.y) > 2) drag.moved = true;
      view.x += p.x - drag.last.x; view.y += p.y - drag.last.y; drag.last = p; setView();
    } else if (drag.kind === "move") {
      const w = toWorld(p), dx = w.x - drag.start.x, dy = w.y - drag.start.y;
      if (!drag.moved && Math.hypot(dx, dy) * view.k < 3) return;
      drag.moved = true;
      for (const [n, x, y] of drag.from) {
        n.x = Math.round(x + dx); n.y = Math.round(y + dy);
        const b = boxOf(n.id); b.style.left = n.x + "px"; b.style.top = n.y + "px";
      }
      drawLinks();
    } else if (drag.kind === "box") {
      const a = drag.start, s = drag.box.style;
      s.left = Math.min(a.x, p.x) + "px"; s.top = Math.min(a.y, p.y) + "px";
      s.width = Math.abs(a.x - p.x) + "px"; s.height = Math.abs(a.y - p.y) + "px";
    } else if (drag.kind === "link") { drag.at = toWorld(p); drawLinks(); }
  }
  function onUp(e) {
    if (!pointers.delete(e.pointerId)) return;
    if (drag && drag.kind === "pinch") { if (!pointers.size) drag = null; return; }
    finishDrag(e.type === "pointercancel" ? null : e);
  }
  function finishDrag(e) {
    const d = drag; drag = null;
    root.classList.remove("panning", "linking");
    world.querySelectorAll(".nw-port.ok").forEach(p => p.classList.remove("ok"));
    if (!d) return;
    if (d.kind === "pan" && !d.moved && e && sel.size) { sel.clear(); markSelection(); }
    if (d.kind === "move" && d.moved) {
      if (!e) { g = d.before; render(); return; }
      undo.push(d.before); redo = []; lastKey = null; updateButtons(); compileSoon(0);
    }
    if (d.kind === "box") {
      const r = d.box.getBoundingClientRect(); d.box.remove();
      if (e) {
        for (const n of world.querySelectorAll(".nw-node")) {
          const b = n.getBoundingClientRect();
          if (b.left < r.right && b.right > r.left && b.top < r.bottom && b.bottom > r.top) sel.add(n.dataset.id);
        }
        markSelection();
      }
    }
    if (d.kind === "link") endLink(d, e);
  }
  const boxOf = (id) => world.querySelector(`.nw-node[data-id="${CSS.escape(id)}"]`);
  function markSelection() { for (const n of world.querySelectorAll(".nw-node")) n.classList.toggle("sel", sel.has(n.dataset.id)); }

  function onKey(e) {
    if (e.target.closest(".nw-menu")) return;
    const typing = ["INPUT", "SELECT", "TEXTAREA"].includes(e.target.tagName), mod = e.ctrlKey || e.metaKey, k = e.key.toLowerCase();
    if (typing) return;
    let used = true;
    if ((e.key === "Delete" || e.key === "Backspace") && sel.size) removeSelected();
    else if (mod && k === "z") e.shiftKey ? step(redo, undo) : step(undo, redo);
    else if (mod && k === "y") step(redo, undo);
    else if (mod && k === "d") duplicate();
    else if (mod && k === "a") { sel = new Set(g.nodes.map(n => n.id)); markSelection(); }
    else if (e.key === "Tab" && !e.shiftKey && e.target === root) openMenu({ x: root.clientWidth / 2 - 145, y: 60 });
    else used = false;
    if (used) { e.preventDefault(); e.stopPropagation(); }
  }

  // ---------------------------------------------------------------- Verbinden
  function startLink(port, p) {
    let { node, port: key, type, side } = port.dataset;
    const existing = side === "in" && linkTo(node, key);
    drag = { kind: "link", before: copy(g), at: toWorld(p), detached: false };
    if (existing) {                                                  // bestehende Verbindung abziehen
      g.links = g.links.filter(l => l !== existing);
      [node, key] = existing.from; side = "out"; type = outType(node, key); drag.detached = true;
      port.classList.remove("on");
    }
    Object.assign(drag, { node, port: key, type, side });
    root.classList.add("linking");
    for (const q of world.querySelectorAll(".nw-port")) q.classList.toggle("ok", accepts(drag, q.dataset));
    boxOf(node).querySelector(`.nw-port[data-port="${CSS.escape(key)}"][data-side="${side}"]`).classList.add("ok");
    drawLinks();
  }
  const accepts = (d, q) => q.side !== d.side && q.node !== d.node
    && (d.side === "out" ? fits(d.type, q.type) && !reaches(q.node, d.node) : fits(q.type, d.type) && !reaches(d.node, q.node));
  function reaches(a, b, seen = new Set()) {                         // führt schon ein Weg von a nach b? (Kreis vermeiden)
    if (a === b) return true;
    if (seen.has(a)) return false;
    seen.add(a);
    return g.links.some(l => l.from[0] === a && reaches(l.to[0], b, seen));
  }
  function connect(from, to) {
    g.links = g.links.filter(l => !(l.to[0] === to[0] && l.to[1] === to[1]));
    g.links.push({ from, to });
    renumber();
  }
  function endLink(d, e) {
    const cancel = () => { g = d.before; render(); };
    if (!e) return cancel();
    const hit = document.elementFromPoint(e.clientX, e.clientY);
    let q = hit && hit.closest(".nw-port"); const box = hit && hit.closest(".nw-node");
    if (box && (!q || !accepts(d, q.dataset))) {                     // irgendwo auf den Baustein: erster passender, freier Anschluss
      const all = [...box.querySelectorAll(".nw-port")].filter(x => accepts(d, x.dataset));
      q = all.find(x => x.dataset.type === d.type && !x.classList.contains("on"))
        || all.find(x => !x.classList.contains("on")) || (q ? null : all[0]) || null;
    }
    if (q) {
      const t = [q.dataset.node, q.dataset.port];
      d.side === "out" ? connect([d.node, d.port], t) : connect(t, [d.node, d.port]);
    } else if (box && box.dataset.id !== d.node) { cancel(); toast("Diese beiden Bausteine passen so nicht zusammen."); return; }
    else if (!d.detached) {
      cancel();
      if (box) return;
      openMenu(local(e), d);                                         // ins Leere gezogen: passenden Baustein anbieten
      return;
    }
    renumber();
    undo.push(d.before); redo = []; lastKey = null;
    render(); compileSoon(0);
  }

  // ---------------------------------------------------------------- Bausteine hinzufügen, löschen, verdoppeln
  function newId() { let k = 1; for (const n of g.nodes) k = Math.max(k, (parseInt(n.id.slice(1)) || 0) + 1); return "n" + k; }
  function addNode(type, at, link) {
    remember();
    const n = { id: newId(), type, x: Math.round(at.x), y: Math.round(at.y), values: {} };
    if (type === "regler") {
      const names = new Set(g.nodes.filter(m => m.type === "regler").map(regName));
      let name = "Regler", k = 2;
      while (names.has(name)) name = "Regler " + k++;
      n.values.name = name;
    }
    if (link && link.side === "in") n.x -= WIDTH;
    g.nodes.push(n);
    if (link) {
      const d = defs[type];
      if (link.side === "out") {
        const p = d.inputs.find(i => i.type === link.type) || d.inputs.find(i => fits(link.type, i.type));
        connect([link.node, link.port], [n.id, p.multi ? p.key + 1 : p.key]);
      } else connect([n.id, (d.outputs.find(o => o.type === link.type) || d.outputs.find(o => fits(o.type, link.type))).key], [link.node, link.port]);
    }
    sel = new Set([n.id]);
    render(); compileSoon(0);
  }
  function removeSelected() {
    remember();
    g.nodes = g.nodes.filter(n => !sel.has(n.id));
    g.links = g.links.filter(l => !sel.has(l.from[0]) && !sel.has(l.to[0]));
    sel.clear(); renumber(); render(); compileSoon(0);
    root.focus({ preventScroll: true });
  }
  function duplicate() {
    const src = g.nodes.filter(n => sel.has(n.id) && n.type !== "bild");
    if (!src.length) return;
    remember();
    const ids = {}, names = new Set(g.nodes.filter(m => m.type === "regler").map(regName));
    for (const n of src) {
      const m = copy(n); m.id = ids[n.id] = newId(); m.x += 30; m.y += 30;
      if (m.type === "regler") {
        const base = regName(m); let k = 2;
        while (names.has(`${base} ${k}`)) k++;
        m.values.name = `${base} ${k}`; names.add(m.values.name);
      }
      g.nodes.push(m);
    }
    for (const l of [...g.links]) {                                  // Eingänge behalten ihre Quelle, innere Verbindungen wandern mit
      if (ids[l.to[0]]) g.links.push({ from: [ids[l.from[0]] || l.from[0], l.from[1]], to: [ids[l.to[0]], l.to[1]] });
    }
    sel = new Set(Object.values(ids));
    render(); compileSoon(0);
  }

  // ---------------------------------------------------------------- Auswahlmenü
  function closeMenu() { if (menu) { menu.remove(); menu = null; root.focus({ preventScroll: true }); } }
  function openMenu(p, link = null) {
    closeMenu();
    const at = toWorld(p.y <= 60 ? { x: p.x + 20, y: p.y + 40 } : p);
    menu = el("div", "nw-menu");
    const search = el("input"); search.type = "search"; search.placeholder = "Baustein suchen …"; search.setAttribute("aria-label", "Baustein suchen");
    const list = el("div", "nw-list");
    const chips = el("div", "nw-chips");
    menu.append(search, chips, list);
    const usable = cat.nodes.filter(d => (d.key !== "bild" || !g.nodes.some(n => n.type === "bild")) && (!link
      || (link.side === "out" ? d.inputs.some(i => fits(link.type, i.type)) : d.outputs.some(o => fits(o.type, link.type)))));
    let items = [], cur = 0, only = null;
    for (const name of cat.categories.filter(k => usable.some(d => d.category === k))) {
      const b = el("button", "", name); b.style.setProperty("--c", CAT_COLORS[name]);
      b.onclick = () => {
        only = only === name ? null : name;
        chips.querySelectorAll("button").forEach(x => x.classList.toggle("on", x.textContent === only));
        fill(); list.scrollTop = 0;
      };
      chips.appendChild(b);
    }
    if (chips.children.length < 3) chips.hidden = true;
    const mark = (k) => { cur = Math.max(0, Math.min(items.length - 1, k)); items.forEach((it, j) => it[0].classList.toggle("cur", j === cur)); };
    const pick = (d) => { closeMenu(); addNode(d.key, at, link); };
    const fill = () => {
      const f = search.value.trim().toLowerCase();
      list.innerHTML = ""; items = [];
      const hits = usable.filter(d => !only || d.category === only).filter(d => !f || (d.title + " " + d.doc + " " + d.category).toLowerCase().includes(f));
      if (f) hits.sort((a, b) => b.title.toLowerCase().includes(f) - a.title.toLowerCase().includes(f));
      let last = null;
      for (const d of hits) {
        if (!f && d.category !== last) { list.appendChild(el("h3", "", d.category)); last = d.category; }
        const it = el("div", "nw-item");
        it.append(el("b", "", d.title), el("div", "", d.doc));
        it.onclick = () => pick(d);
        list.appendChild(it); items.push([it, d]);
      }
      if (!hits.length) list.appendChild(el("p", "empty", "Nichts gefunden."));
      mark(0);
    };
    search.oninput = fill;
    menu.onkeydown = (e) => {
      if (e.key === "Escape") closeMenu();
      else if (e.key === "Enter") { if (items[cur]) pick(items[cur][1]); }
      else if (e.key === "ArrowDown" || e.key === "ArrowUp") { mark(cur + (e.key === "ArrowDown" ? 1 : -1)); if (items[cur]) items[cur][0].scrollIntoView({ block: "nearest" }); }
      else return;
      e.preventDefault(); e.stopPropagation();
    };
    fill();
    root.appendChild(menu);
    menu.style.left = Math.max(8, Math.min(p.x, root.clientWidth - menu.offsetWidth - 8)) + "px";
    menu.style.top = Math.max(8, Math.min(p.y, root.clientHeight - menu.offsetHeight - 8)) + "px";
    search.focus({ preventScroll: true });
  }

  // ---------------------------------------------------------------- Ansicht und Anordnung
  function fit() {
    if (!g.nodes.length || !root.clientWidth) return;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const n of g.nodes) {
      const h = boxOf(n.id).offsetHeight;
      x0 = Math.min(x0, n.x); y0 = Math.min(y0, n.y); x1 = Math.max(x1, n.x + widthOf(n)); y1 = Math.max(y1, n.y + h);
    }
    const w = root.clientWidth - 50, h = root.clientHeight - 90;
    view.k = Math.min(1.1, Math.max(0.15, Math.min(w / (x1 - x0), h / (y1 - y0))));
    view.x = 25 + (w - (x1 - x0) * view.k) / 2 - x0 * view.k;
    view.y = 60 + (h - (y1 - y0) * view.k) / 2 - y0 * view.k;
    setView();
  }
  function arrange() {                                               // Spalten nach Abstand zum Bild, darin nach Lage der Ziele
    remember();
    const depth = {};
    const find = (id) => {
      if (id in depth) return depth[id];
      depth[id] = 0;
      return (depth[id] = Math.max(0, ...g.links.filter(l => l.from[0] === id).map(l => find(l.to[0]) + 1)));
    };
    g.nodes.forEach(n => find(n.id));
    const cols = [];
    for (const n of g.nodes) (cols[depth[n.id]] = cols[depth[n.id]] || []).push(n);
    let left = 0;
    cols.forEach((col, c) => {
      if (c) left -= Math.max(...col.map(widthOf)) + 64;
      const want = (n) => {
        const ys = g.links.filter(l => l.from[0] === n.id).map(l => nodeById(l.to[0]).y + (portIndex(l.to) + 1) * 28);
        return ys.length ? ys.reduce((a, b) => a + b, 0) / ys.length : 1e6;
      };
      const order = c ? col.map(n => [want(n), n]).sort((a, b) => a[0] - b[0]).map(x => x[1]) : col;
      const hs = order.map(n => boxOf(n.id).offsetHeight + 26), total = hs.reduce((a, b) => a + b, 0);
      let y = -total / 2;
      order.forEach((n, k) => { n.x = left; n.y = Math.round(y); y += hs[k]; });
    });
    render(); fit(); compileSoon(0);
  }
  const portIndex = ([id, key]) => inputKeys(nodeById(id)).findIndex(([k]) => k === key);

  // ---------------------------------------------------------------- Umschalten und Anbindung ans Studio
  function show(on) {
    active = on;
    $("nodeWrap").hidden = !on;
    $("editorWrap").hidden = on;
    $("nodesBtn").setAttribute("aria-pressed", on); $("codeBtn").setAttribute("aria-pressed", !on);
    document.body.classList.toggle("nodes", on);
    if (!on) { clearTimeout(timer); req++; if (menu) closeMenu(); if (cm) cm.refresh(); }
    window.dispatchEvent(new Event("resize"));                       // Bild an die neue Breite anpassen
  }
  function setGraph(graph) {
    g = graph; sel.clear(); undo = []; redo = []; lastKey = null; failed = null; lineMap = {};
    showMessage(null);
    show(true); render(); fit(); drawLinks();
    if (!hinted) {
      hinted = true;
      showMessage("Punkte an den Seiten verbinden: ziehen. Ins Leere ziehen oder doppelklicken: neuer Baustein. Mausrad: zoomen.", true);
    }
  }
  async function openCode(src, ask) {                                // Bausteine aus dem Code holen
    const id = ++req;
    try {
      await ready();
      const r = await backend.call("node_open", { source: src });
      if (id !== req || src !== getCode()) return;
      if (r.graph_error) toast(r.graph_error, 5000);
      if (!r.graph) { show(false); return; }
      if (r.modified) {
        if (!ask) { show(false); toast("Der Code dieser Baustein-Skizze wurde von Hand geändert, daher die Code-Ansicht.", 5000); return; }
        if (!await UI.ask({ title: "Der Code wurde von Hand geändert", text: "In der Baustein-Ansicht gehen diese Änderungen verloren.", ok: "Trotzdem öffnen" })) return;
      }
      setGraph(r.graph);
      compileSoon(0);                                                // Zeilen den Bausteinen zuordnen, Code auffrischen
    } catch (e) { show(false); toast("Baustein-Ansicht: " + e.message, 5000); }
  }
  function codeLoaded(src) {                                         // setCode() im Studio: anderes Beispiel, andere Datei …
    if (applying) return true;                                       // true = nur ein Baustein geändert, dieselbe Skizze
    req++; clearTimeout(timer);
    if (state.lang === "python" && src.includes("\n" + MARK)) openCode(src, false);
    else if (active) show(false);
  }
  function startNew() {
    const ex = state.examples.find(e => e.name === STARTER);
    state.file = null; state.savedSource = null; state.params = {}; state.specSig = null; state.keys = {};
    setCode(ex.source); updateFileLabel(); persist(); run(0); loadFavorites(); refreshHistory();
  }
  async function toggle() {
    if (active) {                                                    // vor dem Wechsel noch Offenes übersetzen
      if (timer) compileNow().then(() => show(false)); else show(false);
      return;
    }
    const src = getCode();
    if (src.includes("\n" + MARK)) openCode(src, true);              // ohne Bausteine bleibt es beim Code, siehe Werke.nodes()
  }
  function markLine(line) {                                          // Laufzeitfehler beim verursachenden Baustein zeigen
    if (!active || !cat) return;
    const id = line ? lineMap[line] : null;
    if (line && id) {
      failed = id;
      const box = boxOf(id); if (box) box.classList.add("err");
      showMessage(`Fehler im Baustein „${(defs[nodeById(id)?.type] || {}).title || id}“, Einzelheiten stehen in der Konsole.`);
    }
  }
  return { codeLoaded, toggle, startNew, markLine, isActive: () => active };
})();
