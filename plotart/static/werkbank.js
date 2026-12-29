// Werkbank des Studios: Zwischenspeicher und automatische Sicherungen, Projektdatei, Zahlen im Code ziehen, im Bild arbeiten,
// Ebenen, Vergleich mit Schieber, Warteschlange der Exporte, eigene Kürzel, Codebausteine und Arbeitsbereiche.
// Wird vor dem Skript in studio.html geladen und benutzt daraus (erst zur Laufzeit): state, backend, DESKTOP, cm, run, runSoon,
// persist, getCode, live, anim, canvas, deliver, confirmDiscard, KEYS, MOD … Aussehen: werkbank.css
"use strict";
window.Werkbank = (() => {
  const { $, esc, icon, toast, ask } = UI;
  const store = (key, value) => Extras.store(key, value);
  const copy = (x) => JSON.parse(JSON.stringify(x ?? null));
  const el = (html) => { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstChild; };
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  const python = () => state.lang === "python";
  let ready = false;

  // mehrere Rechnungen gleichzeitig (am Computer gibt es Hilfsprozesse), Reihenfolge des Beginns bleibt
  async function parallel(items, work) {
    const queue = [...items];
    const line = async () => { while (queue.length) await work(queue.shift()); };
    await Promise.all(Array.from({ length: DESKTOP ? 3 : 1 }, line));
  }

  // ================================================================== Zwischenspeicher: ein schon gerechnetes Bild ist sofort da
  // Nur für Skizzen, deren Bild allein von Code, Seed und Reglern abhängt.
  const VOLATILE = /\b(time|datetime|os|urllib|requests|secrets|uuid|open|subprocess|socket|webcam\w*|sensor|osc|midi|load_\w+|draw_svg|text_font|text_paths|text_points|text_shape|\w*gpu\w*|draw_fractal_cloud|millis)\b/i;
  const cache = new Map(); let cacheSize = 0;
  function forget() { cache.clear(); cacheSize = 0; films.clear(); }
  // verbundene Programme (cables, TouchDesigner) bekommen jeden Stand vom Server: dann immer rechnen lassen
  const keyOf = (payload) => VOLATILE.test(payload.source) || $("connectCount").textContent ? null : JSON.stringify(Extras.context(payload));
  // fertig gerechnete Animationen, die zuletzt benutzten zuerst weiterverwenden (höchstens 200 MB)
  const films = new Map();
  function keepFrames(payload, film) {
    const key = keyOf(payload);
    if (!key || film.bytes > 150e6) return;
    films.delete(key); films.set(key, { frames: film.frames, bytes: film.bytes });
    let sum = 0;
    for (const [k, f] of [...films].reverse()) { sum += f.bytes; if (sum > 200e6) films.delete(k); }
  }
  function framesOf(payload) {
    const key = keyOf(payload), film = key && films.get(key);
    if (film) { films.delete(key); films.set(key, film); }
    return film ? film.frames : null;
  }
  async function compute(payload) {
    if (editor.on) payload = { ...payload, inspect: true };
    const key = keyOf(payload);
    const hit = key && cache.get(key);
    if (hit) { cache.delete(key); cache.set(key, hit); return hit; }
    const res = await backend.call("sketch_run", payload);
    const size = (res.svg || "").length;
    if (key && !res.sketch_error && size < 12e6) {
      cache.set(key, res); cacheSize += size;
      for (const [k, r] of cache) { if (cache.size <= 40 && cacheSize < 40e6) break; cache.delete(k); cacheSize -= r.svg.length; }
    }
    return res;
  }

  // Sehr viele Formen zeigt der Browser als ein Bild an: Verschieben, Zoomen und Regler bleiben dadurch flüssig
  let stillUrl = null;
  function showStill(res) {
    const view = $("svgView"), svg = res.svg.replace(/^<\?xml[^>]*>\s*/, "");
    if (stillUrl) { URL.revokeObjectURL(stillUrl); stillUrl = null; }
    if (editor.on || res.items <= 4000) { view.innerHTML = svg; return; }
    stillUrl = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" }));
    const img = new Image(); img.alt = ""; img.src = stillUrl;
    img.decode().catch(() => {}).then(() => { if (img.src === stillUrl) view.replaceChildren(img); });
  }
  function preview(res) {                                   // Zwischenstand beim Ziehen, die Leinwand ist dieselbe
    if (res.animated && !editor.on || state.animated || res.width !== state.width || res.height !== state.height) return;
    showStill(res); $("sheet").classList.remove("stale");
    if (editor.on) { editor.res = res; lockLayers(); if (!editor.drag) drawEditor(); }
  }

  // ================================================================== automatische Sicherungen (plotart/backups.py)
  const WEB_BACKUPS = "plotart-sicherung", MAX_WEB = 25;
  const saver = { timer: null, last: "", session: "" };
  try {
    saver.session = sessionStorage.getItem("plotart-sitzung") || Math.random().toString(36).slice(2, 10);
    sessionStorage.setItem("plotart-sitzung", saver.session);
  } catch (e) { saver.session = Math.random().toString(36).slice(2, 10); }
  const titleOf = (src) => ((/^\s*(?:"""|'''|\/\/|#)\s*(.+?)\s*(?:"""|''')?\s*$/m.exec(src.split("\n", 1)[0]) || [])[1] || "Unbenannte Skizze").slice(0, 100);
  function noteState() {                                    // aus persist(): nach jeder Änderung
    if (!ready) return;
    clearTimeout(saver.timer); saver.timer = setTimeout(backupNow, 2500);
  }
  async function backupNow() {
    clearTimeout(saver.timer); saver.timer = null;
    const source = getCode(), body = { source, seed: state.seed, params: state.params, keys: state.keys, lang: state.lang, file: state.file, title: titleOf(source) };
    const now = JSON.stringify(body);
    if (now !== saver.last && source.trim() && !(allExamples().some(e => e.source === source) && !Object.keys(state.params).length)) {
      saver.last = now;
      try {
        if (DESKTOP) await backend.call("backup_put", { ...JSON.parse(now), session: saver.session });
        else webBackup(JSON.parse(now));
      } catch (e) { saver.last = ""; }                      // beim nächsten Mal wieder versuchen
    }
    if (store("plotart-autosave") === true && DESKTOP && python() && state.file && isDirty()) await saveQuietly();
  }
  function webBackup(body) {
    const list = store(WEB_BACKUPS) || [], now = Date.now() / 1000, top = list[0];
    const same = top && top.session === saver.session && top.title === body.title && top.file === body.file && now - top.start < 300;
    const entry = { ...body, time: now, session: saver.session, start: same ? top.start : now, id: same ? top.id : now.toString(36) };
    if (same) list[0] = entry; else list.unshift(entry);
    list.length = Math.min(list.length, MAX_WEB);
    for (;;) {
      try { localStorage.setItem(WEB_BACKUPS, JSON.stringify(list)); return; }
      catch (e) { if (list.length < 2) throw e; list.pop(); }   // Speicher voll: die älteste weicht
    }
  }
  async function saveQuietly() {
    const name = state.file, source = getCode();
    try {
      const r = await backend.call("sketch_file_save", { name, source, overwrite: true, auto: true });
      if (state.file !== name) return;
      state.fileMtime = r.mtime; state.savedSource = source; updateFileLabel(); refreshHistory();
    } catch (e) { toast("Automatisch speichern ging nicht: " + e.message); }
  }
  const backupList = async () => DESKTOP ? (await backend.call("backup_list", {})).items
    : (store(WEB_BACKUPS) || []).map(b => ({ ...b, lines: b.source.split("\n").length }));
  function when(sec) {
    const d = new Date(sec * 1000), mins = Math.round((Date.now() - d) / 60000), time = d.toLocaleTimeString("de-AT", { hour: "2-digit", minute: "2-digit" });
    if (mins < 1) return "gerade eben";
    if (mins < 60) return `vor ${mins} min`;
    return d.toDateString() === new Date().toDateString() ? time : d.toLocaleDateString("de-AT", { day: "numeric", month: "numeric" }) + ", " + time;
  }
  async function backupMenu() {
    let items = [];
    await backupNow();
    try { items = await backupList(); } catch (e) { toast(e.message); return; }
    UI.menu($("fileBtn"), [{ head: "Automatische Sicherungen" },
      ...(items.length ? items.slice(0, 40).map(b => ({ label: b.file || b.title || "Skizze", icon: "history", info: when(b.time), fn: () => restoreBackup(b) }))
        : [{ label: "Noch keine", disabled: true }])]);
  }
  async function restoreBackup(b) {
    try {
      await backupNow();                                    // der jetzige Stand bleibt ebenfalls erhalten
      const r = DESKTOP ? await backend.call("backup_load", { id: b.id }) : b;
      await Extras.openDoc(r, false);
      if (DESKTOP && r.file) {                              // gehört zu einer Datei: Speichern schreibt wieder dorthin
        try {
          const f = await backend.call("sketch_file_load", { name: r.file });
          Object.assign(state, { file: f.name, fileMtime: f.mtime, savedSource: f.source });
          updateFileLabel(); persist(); loadFavorites(); refreshHistory();
        } catch (e) { /* die Datei gibt es nicht mehr */ }
      }
      toast(`Stand von ${new Date(r.time * 1000).toLocaleString("de-AT", { dateStyle: "short", timeStyle: "short" })} geholt`);
    } catch (e) { toast(e.message); }
  }
  async function offerBackup(saved) {                       // nach dem Start: gibt es etwas Neueres als das, was hier offen ist?
    let top;
    try { top = (await backupList())[0]; } catch (e) { return; }
    if (!top) return;
    const lost = !(saved.source || "").trim(), newer = saved.time && top.time > saved.time / 1000 + 5;
    if (!lost && !newer) return;
    const r = DESKTOP ? await backend.call("backup_load", { id: top.id }).catch(() => null) : top;
    if (!r || r.source === getCode()) return;
    toast(`Es gibt eine Sicherung von „${top.file || top.title}“ (${when(top.time)})`, 20000, { label: "Zurückholen", fn: () => restoreBackup(top) });
  }

  // ================================================================== Projekt als eine Datei (plotart/project.py)
  const base64 = (blob) => new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(String(r.result).split(",")[1] || ""); r.onerror = no; r.readAsDataURL(blob); });
  const isProject = (f) => /\.plotart$/i.test(f.name);
  async function saveProject() {
    try {
      const recipe = Extras.recipe(), thumb = await currentThumb(480), c = document.createElement("canvas");
      let picture = null;
      if (thumb) {
        const img = new Image(); img.src = thumb; await img.decode();
        c.width = img.width; c.height = img.height; c.getContext("2d").drawImage(img, 0, 0);
        picture = c.toDataURL("image/png").split(",")[1];
      }
      const r = await backend.call("project_pack", { ...recipe, used_palettes: recipe.palettes || {}, title: titleOf(recipe.source), preview: picture,
        favorites: state.favorites, track: state.inputTrack?.length ? { events: state.inputTrack } : null });
      const bytes = Uint8Array.from(atob(r.zip_base64), ch => ch.charCodeAt(0));
      await deliver(new Blob([bytes], { type: "application/zip" }), fileStem() + ".plotart");
      const n = r.files.length, parts = ["Skizze, Regler" + (state.favorites.length ? ", Favoriten" : "") + (n ? ` und ${n} ${n === 1 ? "Datei" : "Dateien"}` : "")];
      toast(r.missing.length ? `Projekt gespeichert, aber nicht gefunden: ${r.missing.slice(0, 3).join(", ")}` : `Projekt gespeichert: ${parts}, ${fmtBytes(r.bytes)}`, 6000);
    } catch (e) { toast("Projekt nicht gespeichert: " + e.message, 5000); }
  }
  async function openProject(file) {
    try {
      if (file.size > 200 * 1024 * 1024) throw new Error("Die Datei ist größer als 200 MB");
      const data = await base64(file), info = await backend.call("project_read", { data }), n = info.files.length;
      if (!await ask({ title: `„${info.title || file.name}“ öffnen?`,
        text: (n ? `${n} ${n === 1 ? "Datei kommt" : "Dateien kommen"} in den Ordner daten/, vorhandene bleiben unverändert. ` : "") +
          "Der Code läuft dann auf deinem Gerät: Öffne nur Projekte, denen du vertraust.", ok: "Projekt öffnen" })) return;
      if (!await confirmDiscard()) return;
      const r = n ? await backend.call("project_install", { data }) : info;
      Extras.takePalettes(r.recipe.palettes);
      state.inputTrack = Array.isArray(r.track?.events) ? r.track.events : null;
      await Extras.openDoc(r.recipe, false);
      await loadFavorites();
      const known = new Set(state.favorites.map(f => JSON.stringify([f.seed, f.params])));
      const fresh = r.favorites.filter(f => !known.has(JSON.stringify([f.seed, f.params])));
      if (fresh.length) { state.favorites.push(...fresh); await storeFavorites(); renderFavorites(); }
      if (DESKTOP) refreshAssets();
      const renamed = Object.entries(r.renamed || {});
      toast(renamed.length ? `Projekt geöffnet. „${renamed[0][0]}“ gab es schon und heißt jetzt „${renamed[0][1]}“.` : "Projekt geöffnet", 4500);
    } catch (e) { toast("Projekt nicht geöffnet: " + e.message, 5000); }
  }
  function fileItems() {
    const auto = store("plotart-autosave") === true;
    return [
      ...(DESKTOP && python() ? [{ label: "Laufend in die Datei speichern", icon: auto ? "check" : "save", info: auto ? "an" : "aus", fn: () => {
        store("plotart-autosave", !auto); if (!auto) backupNow();
        toast(auto ? "Gespeichert wird wieder nur mit Strg + S" : state.file ? `Änderungen landen ab jetzt von selbst in ${state.file}` : "Gilt, sobald die Skizze einmal gespeichert ist", 4000);
      } }] : []),
      { label: "Automatische Sicherungen …", icon: "history", fn: () => setTimeout(backupMenu, 0) }, "-",
      { label: "Als Projekt speichern", icon: "package", info: "mit Bildern", fn: saveProject },
    ];
  }

  // ================================================================== Zahlen und Farben im Code ziehen
  const NUMBER = /(?<![\w.#])(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?(?![\w.])/gi, COLOR = /#(?:[0-9a-f]{6}|[0-9a-f]{3})(?![\w])/gi;
  const scrub = { on: false, bubble: null, spot: null };
  const decimals = (t) => (/\.(\d*)/.exec(t) || ["", ""])[1].length;
  function spotAt(x, y) {                                   // Zahl oder Farbe unter der Maus: { line, from, to, text, color }
    const pos = cm.coordsChar({ left: x, top: y }, "window"), text = cm.getLine(pos.line) || "";
    const inside = (from, to) => {
      const a = cm.charCoords({ line: pos.line, ch: from }, "window"), b = cm.charCoords({ line: pos.line, ch: to }, "window");
      return x >= a.left - 1 && x <= b.left + 1 && y >= a.top && y <= a.bottom;
    };
    const kind = (ch) => cm.getTokenTypeAt({ line: pos.line, ch: ch + 1 }) || "";
    for (const m of text.matchAll(COLOR)) if (inside(m.index, m.index + m[0].length) && !kind(m.index).includes("comment"))
      return { line: pos.line, from: m.index, to: m.index + m[0].length, text: m[0], color: true };
    for (const m of text.matchAll(NUMBER)) {
      let from = m.index; const to = from + m[0].length;
      if (!inside(from, to) || /comment|string/.test(kind(from))) continue;
      // ein Minus davor gehört zur Zahl, wenn es kein Rechenzeichen ist
      if (text[from - 1] === "-" && /(^|[(,=[{:*/%<>+]|return)\s*$/.test(text.slice(0, from - 1))) from--;
      return { line: pos.line, from, to, text: text.slice(from, to), color: false };
    }
    return null;
  }
  function writeSpot(s, text) {                             // alle Werte eines Zugs sind im Editor ein einziger Schritt
    if (text === s.text || cm.getLine(s.line)?.slice(s.from, s.to) !== s.text) return;
    scrub.on = true;
    cm.replaceRange(text, { line: s.line, ch: s.from }, { line: s.line, ch: s.to }, "*zahl");
    scrub.on = false;
    s.text = text; s.to = s.from + text.length;
  }
  function valueText(v, digits) { const t = v.toFixed(digits); return /^-0(\.0*)?$/.test(t) ? t.slice(1) : t; }
  function dragNumber(e, s) {                               // Alt + ziehen direkt auf der Zahl
    e.preventDefault(); e.stopPropagation(); closeBubble(); cm.changeGeneration(true);
    const start = parseFloat(s.text), dec = decimals(s.text), x0 = e.clientX, size = Math.abs(start);
    const unit = dec ? 10 ** -dec : size >= 2000 ? 10 : 1, px = dec || size >= 40 ? 2 : 8;
    document.body.classList.add("scrub");
    const move = (m) => {
      const fine = m.ctrlKey || m.metaKey, digits = fine ? Math.min(6, dec + 1) : dec;
      const step = unit * (m.shiftKey ? 10 : fine ? .1 : 1);
      writeSpot(s, valueText(start + Math.round((m.clientX - x0) / px) * step, digits));
    };
    const end = () => { document.body.classList.remove("scrub"); removeEventListener("pointermove", move, true); removeEventListener("pointerup", end, true);
      cm.changeGeneration(true); if (!live.on) run(0); };
    addEventListener("pointermove", move, true); addEventListener("pointerup", end, true);
  }
  function closeBubble() { scrub.bubble?.remove(); scrub.bubble = scrub.spot = null; }
  function openBubble(s) {
    closeBubble(); cm.changeGeneration(true); scrub.spot = s;
    const box = scrub.bubble = el(`<div class="numbox" role="group" aria-label="Wert ändern"></div>`);
    if (s.color) {
      const long = s.text.length === 4 ? "#" + [...s.text.slice(1)].map(c => c + c).join("") : s.text;
      box.innerHTML = `<input type="color" aria-label="Farbe" value="${long.toLowerCase()}">`;
      const pick = box.firstChild; pick.oninput = () => writeSpot(s, pick.value); pick.onchange = () => cm.changeGeneration(true);
    } else {
      const dec = decimals(s.text), step = dec ? 10 ** -dec : 1;
      box.innerHTML = '<button class="btn small icon" title="Kleiner">−</button><input type="range" aria-label="Wert"><button class="btn small icon" title="Größer">+</button>' +
        (python() ? `<button class="btn small icon" title="Regler daraus machen">${icon("sliders-horizontal")}</button>` : "");
      const [less, more, make] = box.querySelectorAll("button"), range = box.querySelector("input");
      const frame = () => {                                 // der Schieber reicht von 0 bis zum Doppelten
        const v = parseFloat(s.text), far = Math.max(2 * Math.abs(v), 10 * step);
        range.min = v < 0 ? -far : 0; range.max = v < 0 ? 0 : far; range.step = step; range.value = v; UI.fillRange(range);
      };
      frame();
      range.oninput = () => writeSpot(s, valueText(parseFloat(range.value), dec));
      range.onchange = () => { cm.changeGeneration(true); frame(); };
      less.onclick = () => { writeSpot(s, valueText(parseFloat(s.text) - step, dec)); frame(); };
      more.onclick = () => { writeSpot(s, valueText(parseFloat(s.text) + step, dec)); frame(); };
      if (make) make.onclick = () => makeParam(s);
    }
    document.body.appendChild(box);
    const a = cm.charCoords({ line: s.line, ch: s.from }, "window"), r = box.getBoundingClientRect();
    box.style.left = clamp(a.left - 12, 8, innerWidth - r.width - 8) + "px";
    box.style.top = (a.top - r.height - 6 > 50 ? a.top - r.height - 6 : a.bottom + 6) + "px";
  }
  async function makeParam(s) {
    const spot = { ...s }; closeBubble();
    const name = await ask({ title: "Regler daraus machen", text: `Statt ${s.text} steht dann ein Regler im Code.`, ok: "Anlegen", input: "Größe" });
    if (!name || cm.getLine(spot.line)?.slice(spot.from, spot.to) !== spot.text) return;
    const v = parseFloat(spot.text), far = valueText(2 * Math.abs(v) || 10, decimals(spot.text));
    const known = state.specs.some(p => p.name === name);
    if (known) { toast(`Einen Regler „${name}“ gibt es schon`); return; }
    cm.replaceRange(`param(${JSON.stringify(name)}, ${spot.text}, ${v < 0 ? "-" + far : 0}, ${v < 0 ? 0 : far})`, { line: spot.line, ch: spot.from }, { line: spot.line, ch: spot.to });
    UI.panel("params"); run(0);
  }
  function initScrub() {
    if (!cm) return;
    const wrap = cm.getWrapperElement();
    let down = null;
    wrap.addEventListener("pointerdown", (e) => {
      down = { x: e.clientX, y: e.clientY };
      if (!e.altKey || e.button) return;
      const s = e.target.closest(".CodeMirror-lines") && spotAt(e.clientX, e.clientY);
      if (s && !s.color) dragNumber(e, s);
    }, true);
    wrap.addEventListener("mousedown", (e) => { if (e.altKey && document.body.classList.contains("scrub")) { e.preventDefault(); e.stopPropagation(); } }, true);
    wrap.addEventListener("click", (e) => {
      const still = down && Math.hypot(e.clientX - down.x, e.clientY - down.y) < 4;
      if (e.altKey || !still || cm.somethingSelected() || !e.target.closest(".CodeMirror-lines")) return;
      const s = spotAt(e.clientX, e.clientY);
      if (s) openBubble(s); else closeBubble();
    });
    cm.on("beforeChange", (c, ch) => { if (ch.origin !== "*zahl") closeBubble(); });
    cm.on("scroll", closeBubble);
    document.addEventListener("pointerdown", (e) => { if (scrub.bubble && !scrub.bubble.contains(e.target) && !wrap.contains(e.target)) closeBubble(); }, true);
    const alt = (e) => wrap.classList.toggle("alt", e.altKey);
    addEventListener("keydown", alt); addEventListener("keyup", alt); addEventListener("blur", () => wrap.classList.remove("alt"));
  }

  // ================================================================== im Bild arbeiten
  // Griffe: Punkte aus handle() und handles(), ihr Ort steht bei den Reglern. Formen: Aufrufe wie circle(…), hier ändert sich der Code.
  const editor = { on: false, res: null, sel: null, drag: null, steps: [], busy: Promise.resolve() };
  const sheetRect = () => $("sheet").getBoundingClientRect();
  const perUnit = () => sheetRect().width / state.width;
  const grid = () => Math.max(state.width, state.height) >= 300 ? 1 : .1;      // Pixel ganz, Millimeter auf Zehntel
  const snap = (v) => +(Math.round(v / grid()) * grid()).toFixed(2);
  const apply2 = (m, x, y) => m ? [m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]] : [x, y];
  const invert = (m, x, y) => {
    if (!m) return [x, y];
    const d = m[0] * m[3] - m[1] * m[2] || 1e-9, a = x - m[4], b = y - m[5];
    return [(m[3] * a - m[2] * b) / d, (m[0] * b - m[1] * a) / d];
  };
  const shapesOf = (id) => [...$("svgView").querySelectorAll(`[data-c="${id}"]`)];
  const selCall = () => editor.sel?.call !== undefined && editor.res?.calls?.find(c => c.id === editor.sel.call);
  const selHandle = () => editor.sel?.handle !== undefined && editor.res?.handles?.find(h => h.name === editor.sel.handle);

  function toggleEdit(on = !editor.on) {
    if (on === editor.on) return;
    if (on && !python()) { toast("Im Bild arbeiten geht mit Python-Skizzen"); return; }
    if (on) { closeAB(); if (live.on) stopLive(true); }
    Object.assign(editor, { on, sel: null, drag: null });
    if (on) editor.steps = [];
    document.body.classList.toggle("editing", on);
    $("editBtn").classList.toggle("on", on); $("editBtn").setAttribute("aria-pressed", on);
    $("editLayer").hidden = $("editBar").hidden = !on;
    run(0);
    drawEditor();
  }
  function ran(res) {                                       // aus runNow(): Ergebnis ist da, das Bild noch nicht
    editor.res = res; editor.stale = false;
    $("editBtn").classList.toggle("dot", !!res.handles?.length);
    drawLayers(res.layers || []);
  }
  function shown() { if (editor.on) { lockLayers(); drawEditor(); } if (ab.on) labelAB(); }
  const pos = (x, y) => `left:${100 * x / state.width}%;top:${100 * y / state.height}%`;

  function drawEditor() {
    const box = $("editLayer");
    if (!editor.on || editor.drag) return;
    box.innerHTML = ""; drawEditBar();
    if (!editor.res) return;
    for (const h of editor.res.handles || []) {
      if (h.many && h.points.length > 1) {
        const line = el(`<svg viewBox="0 0 ${state.width} ${state.height}" preserveAspectRatio="none"><polyline/><polyline class="hit"/></svg>`);
        const pts = h.points.map(p => apply2(h.matrix, ...p).join()).join(" ");
        for (const p of line.children) p.setAttribute("points", pts);
        line.lastChild.addEventListener("dblclick", (e) => { e.stopPropagation(); addPoint(h, e); });
        box.appendChild(line);
      }
    }
    const call = selCall();
    if (call) drawSelection(call, box);
    for (const h of editor.res.handles || []) h.points.forEach((p, i) => {
      const [x, y] = apply2(h.matrix, ...p), on = editor.sel?.handle === h.name && editor.sel.index === i;
      const d = el(`<button class="grip${on ? " on" : ""}" style="${pos(x, y)}" aria-label="${esc(h.name)}${h.many ? " " + (i + 1) : ""}"><span>${esc(h.name)}${h.many ? " " + (i + 1) : ""}</span></button>`);
      d.onpointerdown = (e) => dragHandle(e, h, i, d);
      box.appendChild(d);
    });
  }
  function drawSelection(call, box) {
    const first = shapesOf(call.id)[0];
    if (!first) { editor.sel = null; drawEditBar(); return; }
    const s = sheetRect(), frame = el(`<svg class="frame" viewBox="0 0 ${s.width} ${s.height}" preserveAspectRatio="none"></svg>`);
    for (const e of shapesOf(call.id).slice(0, 200)) {      // Rahmen je Form, gedreht wie die Form selbst
      const b = e.getBBox(), m = e.getScreenCTM(), points = [[0, 0], [1, 0], [1, 1], [0, 1]].map(([u, v]) => {
        const p = new DOMPoint(b.x + u * b.width, b.y + v * b.height).matrixTransform(m); return `${p.x - s.left},${p.y - s.top}`; }).join(" ");
      for (const c of ["halo", "edge"]) { const q = document.createElementNS("http://www.w3.org/2000/svg", "polygon"); q.setAttribute("class", c); q.setAttribute("points", points); frame.appendChild(q); }
    }
    box.appendChild(frame);
    const m = first.getScreenCTM(), at = (x, y) => { const p = new DOMPoint(x, y).matrixTransform(m); return `left:${100 * (p.x - s.left) / s.width}%;top:${100 * (p.y - s.top) / s.height}%`; };
    if (call.points.length > 1) call.points.forEach(([x, y], i) => {
      const d = el(`<button class="grip small" style="${at(x, y)}" aria-label="Punkt ${i + 1}"></button>`);
      d.onpointerdown = (e) => dragPoint(e, call, i, d, first);
      box.appendChild(d);
    });
    else if (Object.keys(call.size).length && call.fn !== "stroke_text") {
      const b = first.getBBox(), d = el(`<button class="grip square" style="${at(b.x + b.width, b.y + b.height)}" aria-label="Größe ändern"></button>`);
      d.onpointerdown = (e) => dragSize(e, call, d, first, b);
      box.appendChild(d);
    }
  }
  function drawEditBar() {
    const bar = $("editBar"), call = selCall(), h = selHandle(), n = (editor.res?.handles || []).length;
    const b = (id, ic, label, title) => `<button class="btn small" data-do="${id}" title="${esc(title)}">${icon(ic)}${label}</button>`;
    let html;
    if (call) html = `<code>${esc(call.code)}</code><small>Zeile ${call.line}${call.count > 1 ? `, ${call.count} Formen` : ""}</small>` +
      b("line", "code-xml", "Zum Code", "Zur Zeile im Editor springen") + b("copy", "copy", "Duplizieren", "Verdoppeln (Strg/⌘ + D)") + b("del", "trash-2", "Löschen", "Löschen (Entf)");
    else if (h) html = `<b>${esc(h.name)}</b><small>${h.points[editor.sel.index]?.map(v => fmtNum(v)).join(" / ") || ""}</small>` +
      (h.many && h.points.length > 2 ? b("del", "trash-2", "Punkt löschen", "Diesen Punkt entfernen (Entf)") : "") +
      (h.name in state.params ? b("bake", "code-xml", "In den Code", "Die verschobenen Punkte als neue Ausgangswerte eintragen") + b("reset", "rotate-ccw", "Zurücksetzen", "Zurück auf die Werte im Code") : "");
    else html = `<span>${n ? "Punkte oder Formen mit der Maus ziehen" : "Form anklicken und ziehen"}</span>`;
    bar.innerHTML = html + `<button class="btn small primary" data-do="done" title="Fertig (E oder Esc)">Fertig</button>`;
    UI.nameButtons(bar);
  }
  const barActions = { done: () => toggleEdit(false), line: jumpToCode, copy: () => shapeOp("copy", 2 * nudge(), 2 * nudge()), del: removeSelected, bake: bakeHandle, reset: resetHandle };
  const nudge = () => Math.max(state.width, state.height) >= 300 ? 10 : 2;
  function jumpToCode() {
    const c = selCall(); if (!c || !cm) return;
    if (document.body.classList.contains("no-editor")) UI.toggleEditor(true);
    cm.setCursor({ line: c.line - 1, ch: 0 }); cm.scrollIntoView(null, 120); cm.focus();
  }

  // ---- ziehen: gemeinsame Mechanik. move(dx, dy) in Bildschirmpunkten, drop() am Ende, wenn wirklich gezogen wurde
  function track(e, target, { move, drop, click }) {
    e.preventDefault(); e.stopPropagation();
    if (e.button) return;
    let far = false; editor.drag = target;
    target.setPointerCapture?.(e.pointerId);
    const go = (m) => {
      let dx = m.clientX - e.clientX, dy = m.clientY - e.clientY;
      if (!far && Math.hypot(dx, dy) < 3) return;
      far = true;
      if (m.shiftKey) { if (Math.abs(dx) > Math.abs(dy)) dy = 0; else dx = 0; }
      move(dx, dy);
    };
    const end = (m) => {
      removeEventListener("pointermove", go, true); removeEventListener("pointerup", end, true); removeEventListener("pointercancel", end, true);
      editor.drag = null;
      if (far && m.type !== "pointercancel") drop(); else { click?.(); drawEditor(); }
    };
    addEventListener("pointermove", go, true); addEventListener("pointerup", end, true); addEventListener("pointercancel", end, true);
  }
  function dragHandle(e, h, i, dot) {
    const start = apply2(h.matrix, ...h.points[i]), points = copy(h.points), k = perUnit();
    editor.sel = { handle: h.name, index: i };
    for (const g of $("editLayer").querySelectorAll(".grip")) g.classList.toggle("on", g === dot);
    const lines = dot.parentNode.querySelectorAll("polyline"), mine = [...(editor.res.handles || [])].filter(x => x.many && x.points.length > 1).indexOf(h);
    track(e, dot, {
      move: (dx, dy) => {
        const x = start[0] + dx / k, y = start[1] + dy / k;
        points[i] = invert(h.matrix, x, y).map(v => h.matrix ? +v.toFixed(2) : snap(v));
        dot.style.cssText = pos(...apply2(h.matrix, ...points[i]));
        if (h.many && mine >= 0) for (const p of [lines[2 * mine], lines[2 * mine + 1]]) p.setAttribute("points", points.map(q => apply2(h.matrix, ...q).join()).join(" "));
        state.params[h.name] = copy(points); persist(); runSoon();
      },
      drop: () => { editor.steps.push("state"); run(0); },
    });
  }
  function setHandle(h, points) {
    if (points) state.params[h.name] = points; else delete state.params[h.name];
    editor.steps.push("state"); persist(); run(0);
  }
  function addPoint(h, e) {                                 // Doppelklick auf die Linie: neuer Punkt an dieser Stelle
    const s = sheetRect(), x = (e.clientX - s.left) / perUnit(), y = (e.clientY - s.top) / perUnit();
    const at = h.points.map(p => apply2(h.matrix, ...p));
    let best = 0, near = Infinity;
    for (let i = 0; i + 1 < at.length; i++) {
      const [ax, ay] = at[i], [bx, by] = at[i + 1], len = (bx - ax) ** 2 + (by - ay) ** 2 || 1;
      const t = clamp(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / len, 0, 1), d = Math.hypot(ax + t * (bx - ax) - x, ay + t * (by - ay) - y);
      if (d < near) { near = d; best = i; }
    }
    const points = copy(h.points); points.splice(best + 1, 0, invert(h.matrix, x, y).map(v => +v.toFixed(1)));
    editor.sel = { handle: h.name, index: best + 1 }; setHandle(h, points);
  }
  function resetHandle() { const h = selHandle(); if (h) setHandle(h, null); }
  async function bakeHandle() {
    const h = selHandle(); if (!h) return;
    if (await changeCode({ do: "handle", name: h.name, points: h.points })) { delete state.params[h.name]; persist(); run(0); toast("Die Punkte stehen jetzt im Code"); }
  }

  // ---- Formen: beim Ziehen bewegt sich nur die Anzeige, beim Loslassen ändert sich der Code
  function onShape(e) {
    if (!editor.on || e.button) return;
    const shape = e.target.closest?.("#svgView [data-c]");
    if (!shape) { if (editor.sel && !$("stage").classList.contains("pan")) { editor.sel = null; drawEditor(); } return; }
    if (editor.stale || $("sheet").classList.contains("stale")) { e.preventDefault(); e.stopPropagation(); return; }   // Code und Bild passen gerade nicht zusammen
    const id = +shape.dataset.c, call = editor.res.calls?.find(c => c.id === id);
    if (!call) return;
    const again = editor.sel?.call === id;
    if (!again) { editor.sel = { call: id }; drawEditor(); }
    const all = shapesOf(id), before = all.map(s => s.getAttribute("transform") || ""), m = shape.getScreenCTM();
    let d = [0, 0];
    track(e, $("sheet"), {
      move: (dx, dy) => {
        const det = m.a * m.d - m.b * m.c || 1e-9;
        d = [(m.d * dx - m.c * dy) / det, (m.a * dy - m.b * dx) / det].map(snap);
        all.forEach((s, i) => s.setAttribute("transform", `${before[i]} translate(${d[0]} ${d[1]})`));
        $("editLayer").classList.add("moving");
      },
      drop: async () => {
        $("editLayer").classList.remove("moving");
        if (!await shapeOp("move", ...d)) { all.forEach((s, i) => before[i] ? s.setAttribute("transform", before[i]) : s.removeAttribute("transform")); drawEditor(); }
      },
    });
  }
  function dragPoint(e, call, i, dot, shape) {
    const m = shape.getScreenCTM(), s = sheetRect(), det = m.a * m.d - m.b * m.c || 1e-9, [px, py] = call.points[i];
    let d = [0, 0];
    track(e, dot, {
      move: (dx, dy) => {
        d = [(m.d * dx - m.c * dy) / det, (m.a * dy - m.b * dx) / det].map(snap);
        const p = new DOMPoint(px + d[0], py + d[1]).matrixTransform(m);
        dot.style.cssText = `left:${100 * (p.x - s.left) / s.width}%;top:${100 * (p.y - s.top) / s.height}%`;
      },
      drop: () => shapeOp("point", ...d, { index: i }).then(ok => ok || drawEditor()),
    });
  }
  function dragSize(e, call, dot, shape, b) {
    const m = shape.getScreenCTM(), s = sheetRect(), det = m.a * m.d - m.b * m.c || 1e-9, [px, py] = call.points[0] || [b.x, b.y];
    const middle = Math.abs(px - b.x - b.width / 2) < b.width * .1 + 1e-6 && Math.abs(py - b.y - b.height / 2) < b.height * .1 + 1e-6;
    const all = shapesOf(call.id), before = all.map(x => x.getAttribute("transform") || ""), two = "w" in call.size && "h" in call.size;
    const ax = middle ? px : b.x, ay = middle ? py : b.y, W = b.x + b.width - ax || 1, H = b.y + b.height - ay || 1;
    let to = null;
    track(e, dot, {
      move: (dx, dy) => {
        let kx = Math.max(.01, (W + (m.d * dx - m.c * dy) / det) / W), ky = Math.max(.01, (H + (m.a * dy - m.b * dx) / det) / H);
        if (!two || call.fn === "image" || call.fn === "draw_svg") kx = ky = Math.abs(kx - 1) > Math.abs(ky - 1) ? kx : ky;
        to = {};
        for (const [n, v] of Object.entries(call.size)) to[n] = snap(v * (n === "h" ? ky : kx));
        all.forEach((x, i) => x.setAttribute("transform", `${before[i]} translate(${ax} ${ay}) scale(${kx} ${ky}) translate(${-ax} ${-ay})`));
        const p = new DOMPoint(ax + W * kx, ay + H * ky).matrixTransform(m);
        dot.style.cssText = `left:${100 * (p.x - s.left) / s.width}%;top:${100 * (p.y - s.top) / s.height}%`;
      },
      drop: async () => { if (!await shapeOp("size", 0, 0, { size: call.size, to })) { all.forEach((x, i) => x.setAttribute("transform", before[i])); drawEditor(); } },
    });
  }
  async function changeCode(op) {
    const source = getCode();
    try {
      const r = await backend.call("code_edit", { source, op });
      if (r.edit_error) { toast(r.edit_error, 5000); return false; }
      if (!r.edits.length || source !== getCode()) return false;
      if (!cm) { toast("Dafür braucht es den großen Editor"); return false; }
      cm.changeGeneration(true); silent = true;
      cm.operation(() => { for (const e of r.edits) cm.replaceRange(e.text, { line: e.line, ch: e.ch }, { line: e.end_line, ch: e.end_ch }); });
      silent = false; cm.changeGeneration(true);
      editor.steps.push("code"); editor.stale = true;
      onCodeChange(); run(0);
      return true;
    } catch (e) { silent = false; toast(e.message); return false; }
  }
  function shapeOp(what, dx, dy, more = {}) {
    const c = selCall();
    if (!c || editor.stale) return Promise.resolve(false);
    if (what === "delete" && c.count > 1) toast(`Alle ${c.count} Formen dieser Zeile sind weg. Strg + Z holt sie zurück.`);
    return changeCode({ do: what, at: c.at, fn: c.fn, dx, dy, ...more });
  }
  async function removeSelected() {
    const h = selHandle();
    if (h) {
      if (!h.many || h.points.length < 3) { toast("Mindestens zwei Punkte bleiben"); return; }
      const points = copy(h.points); points.splice(editor.sel.index, 1); editor.sel = null; setHandle(h, points);
    } else if (await shapeOp("delete", 0, 0)) editor.sel = null;
  }
  function editKey(e, key) {                                // Tasten im Bearbeiten-Modus; true = erledigt
    const step = { arrowleft: [-1, 0], arrowright: [1, 0], arrowup: [0, -1], arrowdown: [0, 1] }[key.replace("shift+", "")];
    if (step && editor.sel) {
      const k = (key.startsWith("shift+") ? 10 : 1) * grid(), h = selHandle();
      if (h) {
        const points = copy(h.points), i = editor.sel.index, [x, y] = apply2(h.matrix, ...points[i]);
        points[i] = invert(h.matrix, x + step[0] * k, y + step[1] * k).map(v => +v.toFixed(2)); setHandle(h, points);
      } else shapeOp("move", step[0] * k, step[1] * k);
      return true;
    }
    if ((key === "delete" || key === "backspace") && editor.sel) { removeSelected(); return true; }
    if (key === "ctrl+d" && selCall()) { barActions.copy(); return true; }
    if (key === "escape") { if (editor.sel) { editor.sel = null; drawEditor(); } else toggleEdit(false); return true; }
    if (key === "ctrl+z" && editor.steps.length) {          // der letzte Schritt war im Code oder bei den Punkten
      if (editor.steps.pop() === "code") { editor.stale = true; cm.undo(); run(0); } else Extras.back();
      return true;
    }
    return false;
  }
  function initEditor() {
    $("editBtn").onclick = () => toggleEdit();
    $("editBar").onclick = (e) => { const b = e.target.closest("[data-do]"); if (b) barActions[b.dataset.do](); };
    $("sheet").addEventListener("pointerdown", onShape);
    $("sheet").addEventListener("dblclick", (e) => { if (editor.on) e.stopPropagation(); });
  }

  // ================================================================== Ebenen (plotart/sketch/layers.py)
  const LAY = "__layers__", BLENDS = { normal: "Normal", multiply: "Multiplizieren", screen: "Negativ multiplizieren", overlay: "Überlagern", darken: "Abdunkeln",
    lighten: "Aufhellen", "soft-light": "Weiches Licht", "hard-light": "Hartes Licht", difference: "Differenz", "plus-lighter": "Addieren" };
  const locked = new Set(); let layers = [], layerOf = null;
  const layerSet = () => { const s = state.params[LAY] || {}; return { order: [...(s.order || [])], set: copy(s.set || {}) }; };
  function writeLayers(s, soon = false) {
    for (const [n, v] of Object.entries(s.set)) if (!Object.keys(v).length) delete s.set[n];
    if (s.order.length || Object.keys(s.set).length) state.params[LAY] = s; else delete state.params[LAY];
    persist(); if (!live.on) soon ? runSoon() : run(0);
  }
  function patchLayer(name, patch, soon) {
    const s = layerSet(), own = layers.find(l => l.name === name)?.own || {}, v = { ...s.set[name], ...patch };
    if (!v.hidden) delete v.hidden;
    if (v.opacity === own.opacity) delete v.opacity;
    if (v.blend === own.blend) delete v.blend;
    s.set[name] = v; writeLayers(s, soon);
  }
  function drawLayers(list) {
    const doc = state.file || titleOf(getCode());
    if (doc !== layerOf) { locked.clear(); layerOf = doc; }
    const sig = JSON.stringify([list, state.params[LAY], [...locked]]), box = $("layList");
    layers = list;
    if (box.dataset.sig === sig || box.querySelector(".drag, input:active")) return;
    box.dataset.sig = sig;
    $("layEmpty").hidden = list.length > 0; $("layHint").hidden = !list.length; $("layReset").hidden = !state.params[LAY];
    const open = box.querySelector(".layer.open")?.dataset.name; box.innerHTML = "";
    for (const l of [...list].reverse()) {
      const row = el(`<div class="layer${l.visible ? "" : " off"}${l.name === open ? " open" : ""}" role="listitem"><div class="lrow">
        <button class="lgrip" title="Ziehen oder mit den Pfeiltasten umordnen" aria-label="${esc(l.name)} umordnen">${icon("grip-vertical")}</button>
        <button class="btn ghost small icon" title="${l.visible ? "Ausblenden" : "Einblenden"}">${icon(l.visible ? "eye" : "eye-off")}</button>
        <button class="lname" aria-expanded="${l.name === open}"><span>${esc(l.name)}</span><small>${[l.opacity < 1 ? Math.round(l.opacity * 100) + " %" : "", l.blend !== "normal" ? BLENDS[l.blend] || l.blend : ""].filter(Boolean).join(", ")}</small></button>
        <button class="btn ghost small icon${locked.has(l.name) ? " on" : ""}" title="${locked.has(l.name) ? "Entsperren" : "Sperren: im Bild nicht anfassbar"}">${icon(locked.has(l.name) ? "lock" : "lock-open")}</button></div>
        <div class="lmore"><div class="field"><label><span>Deckkraft</span><span class="v">${Math.round(l.opacity * 100)} %</span></label><input type="range" min="0" max="100" step="1" value="${Math.round(l.opacity * 100)}" aria-label="Deckkraft von ${esc(l.name)}"></div>
        <div class="field"><label><span>Mischen mit dem, was darunter liegt</span></label><select aria-label="Mischmodus von ${esc(l.name)}">${Object.entries(BLENDS).map(([k, t]) => `<option value="${k}"${k === l.blend ? " selected" : ""}>${t}</option>`).join("")}</select></div></div></div>`);
      row.dataset.name = l.name;
      const [grip, eye, name, lock] = row.querySelectorAll("button"), range = row.querySelector("input");
      eye.onclick = () => patchLayer(l.name, { hidden: l.visible });
      // im Code ausgeblendet (visible=False): das lässt sich nur dort ändern
      if (!l.visible && l.own?.visible === false) eye.onclick = () => toast(`„${l.name}“ ist im Code ausgeblendet (visible=False)`, 4000);
      name.onclick = () => { const on = row.classList.toggle("open"); name.setAttribute("aria-expanded", on); };
      lock.onclick = () => { locked.has(l.name) ? locked.delete(l.name) : locked.add(l.name); if (editor.on) { lockLayers(); editor.sel = null; drawEditor(); } drawLayers(layers); };
      UI.fillRange(range);
      range.oninput = () => { row.querySelector(".v").textContent = range.value + " %"; patchLayer(l.name, { opacity: range.value / 100 }, true); };
      row.querySelector("select").onchange = (e) => patchLayer(l.name, { blend: e.target.value });
      grip.onpointerdown = (e) => dragLayer(e, row, grip);
      grip.onkeydown = (e) => {
        const d = { ArrowUp: -1, ArrowDown: 1 }[e.key], other = d && (d < 0 ? row.previousElementSibling : row.nextElementSibling);
        if (!other) return;
        e.preventDefault(); e.stopPropagation(); d < 0 ? other.before(row) : other.after(row); keepOrder(); grip.focus();
      };
      box.appendChild(row);
    }
    UI.nameButtons(box);
  }
  function keepOrder() {
    const s = layerSet(); s.order = [...$("layList").children].map(r => r.dataset.name).reverse();
    writeLayers(s);
  }
  function dragLayer(e, row, grip) {
    e.preventDefault(); grip.setPointerCapture(e.pointerId); row.classList.add("drag");
    const before = [...$("layList").children];
    grip.onpointermove = (m) => {
      const other = [...$("layList").children].find(r => { const b = r.getBoundingClientRect(); return r !== row && m.clientY > b.top && m.clientY < b.bottom; });
      if (!other) return;
      const b = other.getBoundingClientRect(), down = row.compareDocumentPosition(other) & 4;
      if (down ? m.clientY > b.top + b.height / 2 : m.clientY < b.top + b.height / 2) down ? other.after(row) : other.before(row);
    };
    grip.onpointerup = grip.onpointercancel = () => {
      grip.onpointermove = grip.onpointerup = grip.onpointercancel = null; row.classList.remove("drag");
      if ([...$("layList").children].some((r, i) => r !== before[i])) keepOrder();
    };
  }
  function lockLayers() {
    for (const g of $("svgView").querySelectorAll('g[id^="ebene-"]'))
      g.style.pointerEvents = locked.has(g.getAttribute("inkscape:label")) ? "none" : "";
  }
  function newLayer() {
    if (!cm) return;
    const names = new Set(layers.map(l => l.name)); let n = 1; while (names.has("Ebene " + n)) n++;
    insertCode(`with layer("Ebene ${n}"):\n    circle(width / 2, height / 2, 200)$0\n`);
  }
  const keptParams = () => Object.fromEntries(Object.entries(state.params).filter(([k]) => k === LAY || (editor.res?.handles || []).some(h => h.name === k)));

  // ================================================================== zwei Bilder vergleichen: A festhalten, B ist das aktuelle
  const ab = { on: false, a: null, x: 50 };
  const labelOf = (e) => "Seed " + e.seed;
  async function grab() {                                   // das Bild, das gerade zu sehen ist, samt allem, was es ausmacht
    const e = { code: getCode(), seed: state.seed, params: copy(state.params), keys: copy(state.keys), file: state.file, w: state.width, h: state.height };
    if (state.animated && anim.cur >= 0) e.url = await new Promise(ok => canvas.toBlob(b => ok(b && URL.createObjectURL(b))));
    else if (state.svg) e.url = URL.createObjectURL(new Blob([state.svg], { type: "image/svg+xml" }));
    return e.url ? e : null;
  }
  async function openAB(entry = null) {
    if (!$("p5View").hidden) { toast("Vergleichen geht mit Bildern, die plotart selbst zeichnet, nicht mit p5.js und Hydra", 4000); return; }
    const a = entry || await grab();
    if (!a) { toast("Es gibt noch kein Bild zum Festhalten"); return; }
    if (editor.on) toggleEdit(false);
    if (ab.a?.url && ab.a.url !== a.url) URL.revokeObjectURL(ab.a.url);
    ab.a = a; ab.on = true;
    $("abPic").src = a.url; $("abLayer").hidden = $("abBar").hidden = false; $("abBtn").classList.add("on");
    slideAB(entry ? 50 : 100); labelAB();
    if (!entry) toast("Bild A festgehalten. Ändere jetzt Regler, Seed oder Code und zieh dann die Trennlinie.", 5000);
  }
  function closeAB() {
    if (!ab.on) return;
    ab.on = false; $("abLayer").hidden = $("abBar").hidden = true; $("abBtn").classList.remove("on");
    URL.revokeObjectURL(ab.a.url); ab.a = null; $("abPic").removeAttribute("src");
  }
  function slideAB(x) {
    ab.x = clamp(x, 0, 100); $("abLayer").style.setProperty("--x", ab.x + "%"); $("abLine").setAttribute("aria-valuenow", Math.round(ab.x));
  }
  function labelAB() {
    const same = ab.a.code === getCode() && ab.a.seed === state.seed && JSON.stringify([ab.a.params, ab.a.keys]) === JSON.stringify([state.params, state.keys]);
    if (!same && ab.x >= 100) slideAB(50);                  // sobald sich etwas geändert hat, steht die Linie in der Mitte
    $("abBar").innerHTML = `<b>A</b><small>${esc(labelOf(ab.a))}</small><b>B</b><small>${same ? "noch gleich" : esc(labelOf(state))}</small>` +
      `<button class="btn small" data-do="take"${same ? " disabled" : ""} title="Regler, Seed und Code von A zurückholen">A übernehmen</button>` +
      `<button class="btn small" data-do="pin"${same ? " disabled" : ""} title="Das jetzige Bild wird zu A">B festhalten</button>` +
      `<button class="btn small icon" data-do="close" title="Vergleich beenden (A oder Esc)" aria-label="Vergleich beenden">${icon("x")}</button>`;
  }
  async function favouriteAB(f) {
    try {
      const body = { source: getCode(), params: paramsWithKeys(f.params), seed: f.seed };
      const r = await backend.call("sketch_view", body);
      if (r.sketch_error) { toast(r.sketch_error.message); return; }
      openAB({ code: body.source, seed: f.seed, params: copy(f.params), keys: copy(f.keys || {}), file: state.file, w: r.width, h: r.height,
               url: URL.createObjectURL(new Blob([r.svg], { type: "image/svg+xml" })) });
    } catch (e) { toast(e.message); }
  }
  function initAB() {
    $("abBtn").onclick = () => ab.on ? closeAB() : openAB();
    $("abBar").onclick = async (e) => {
      const what = e.target.closest("[data-do]")?.dataset.do;
      if (what === "close") closeAB();
      else if (what === "pin") openAB();
      else if (what === "take") { const a = ab.a, b = await grab(); await Extras.restore(a); if (b) openAB(b); }
    };
    const line = $("abLine");
    line.onpointerdown = (e) => {
      e.preventDefault(); e.stopPropagation(); line.setPointerCapture(e.pointerId); line.focus({ preventScroll: true });
      const r = sheetRect();
      line.onpointermove = (m) => slideAB(100 * (m.clientX - r.left) / r.width);
      line.onpointerup = line.onpointercancel = () => { line.onpointermove = null; };
    };
    line.onkeydown = (e) => { const d = { ArrowLeft: -2, ArrowRight: 2 }[e.key]; if (d) { e.preventDefault(); e.stopPropagation(); slideAB(ab.x + d); } };
    line.ondblclick = (e) => { e.stopPropagation(); slideAB(50); };
  }
  function favourites(box) {                                // aus renderFavorites(): zusätzlicher Knopf je Favorit
    $("favAll").hidden = !DESKTOP || state.favorites.length < 2;
    for (const d of box.children) {
      const b = el(`<button class="btn small icon" title="Mit dem aktuellen Bild vergleichen" aria-label="Mit dem aktuellen Bild vergleichen">${icon("columns-2")}</button>`);
      b.onclick = () => favouriteAB(d._fav); d.querySelector(".tools").prepend(b);
    }
  }

  // ================================================================== Warteschlange der Exporte (am Computer)
  const jobs = { timer: null, list: [], seen: new Map() };
  const KIND = { mp4: "Video", webm: "Video", gif: "GIF", png: "Einzelbilder", blend: "Blender-Szene", series: "Serie", tiles: "Großformat", pdf: "Druck-PDF", print: "Kunstdruck", bild: "PNG" };
  async function pollJobs(forgetDone = null) {
    clearTimeout(jobs.timer); jobs.timer = null;
    try { jobs.list = (await backend.call("export_list", forgetDone ? { forget: forgetDone } : {})).jobs; } catch (e) { return; }
    drawJobs();
    if (jobs.list.some(j => j.state === "running")) jobs.timer = setTimeout(pollJobs, 700);
  }
  function drawJobs() {
    const open = jobs.list.filter(j => j.state === "running"), box = $("jobList");
    $("jobCount").textContent = open.length || ""; $("jobBox").hidden = !jobs.list.length; $("jobClear").hidden = open.length === jobs.list.length;
    for (const j of jobs.list) {                            // was im Hintergrund fertig wird, meldet sich
      if (jobs.seen.get(j.id) === "running" && j.state === "done" && j.format === "bild" && !open.length) toast(`${j.file} ist fertig (Bereich Export)`, 5000);
      if (jobs.seen.get(j.id) === "running" && j.state === "error") toast(`${j.file}: ${j.error}`, 6000);
      jobs.seen.set(j.id, j.state);
    }
    if (box.matches(":active")) return;
    box.innerHTML = "";
    for (const j of [...jobs.list].reverse()) {
      const run = j.state === "running", pct = j.total ? Math.round(100 * j.progress / j.total) : 0;
      const info = { done: `${fmtBytes(j.bytes || 0)}, ${fmtNum(j.seconds)} s`, error: esc(j.error || "Fehlgeschlagen"), cancelled: "abgebrochen" }[j.state] ||
        (j.waiting ? "wartet" : j.total > 1 ? `${j.progress} von ${j.total}` : `rechnet, ${fmtNum(j.seconds, 0)} s`);
      const d = el(`<div class="job ${j.state}"><div><b>${j.state === "done" ? fileLink(j) : esc(j.file)}</b><small>${KIND[j.format] || esc(j.format)}, ${info}</small></div>
        <button class="btn ghost small icon" title="${run ? "Abbrechen" : "Aus der Liste nehmen"}">${icon("x")}</button>${run && !j.waiting ? `<div class="progress"><i style="width:${pct}%"></i></div>` : ""}</div>`);
      d.querySelector("button").onclick = async () => { if (run) { await backend.call("export_cancel", { id: j.id }).catch(() => {}); pollJobs(); } else pollJobs(j.id); };
      box.appendChild(d);
    }
    UI.nameButtons(box);
  }
  function pictureJob(seed, params, keys) {
    const p = { ...params }, k = Object.fromEntries(Object.entries(keys || {}).filter(([, v]) => v.length));
    if (Object.keys(k).length) p.__keys__ = k;
    const recipe = Extras.recipeOn() ? { ...Extras.recipe(), seed, params: copy(params), keys: k } : null;
    return backend.call("export_start", { source: getCode(), seed, params: p, format: "bild", scale: parseFloat($("pngScale").value) || 1, name: fileStem(), recipe });
  }
  function initJobs() {
    if (!DESKTOP) return;
    const call = backend.call;
    backend.call = (cmd, body) => {
      const p = call.call(backend, cmd, body);
      if (cmd === "export_start") p.then(() => pollJobs(), () => {});
      return p;
    };
    $("jobClear").onclick = () => pollJobs(true);
    $("expBack").onclick = async () => {
      try { await pictureJob(state.seed, state.params, state.keys); toast("Das PNG wird im Hintergrund gerechnet"); } catch (e) { toast(e.message); }
    };
    $("favAll").onclick = async () => {
      const list = [...state.favorites];
      try { for (const f of list) await pictureJob(f.seed, f.params, f.keys); } catch (e) { toast(e.message); return; }
      openExport("exImage"); $("jobBox").scrollIntoView({ block: "nearest" });
      toast(`${list.length} Bilder sind in der Warteschlange. Sie landen im Ordner output/.`, 5000);
    };
    pollJobs();
  }

  // ================================================================== eigene Kürzel, Codebausteine, Arbeitsbereiche
  const own = { shortcuts: {}, snippets: [], workspaces: {} };
  async function loadSettings() {
    let s = {};
    try { s = (DESKTOP ? (await backend.call("settings_load", {})).settings : store("plotart-einstellungen")) || {}; } catch (e) {}
    own.shortcuts = Object.fromEntries(Object.entries(s.shortcuts || {}).filter(([k, v]) => ACTIONS.some(a => a.id === k) && typeof v === "string"));
    own.snippets = (s.snippets || []).filter(x => x && typeof x.name === "string" && typeof x.code === "string");
    own.workspaces = Object.fromEntries(Object.entries(s.workspaces || {}).filter(([, v]) => v && typeof v === "object"));
    drawKeyList();
  }
  function saveSettings() {
    drawKeyList();
    if (!DESKTOP) { store("plotart-einstellungen", own); return; }
    backend.call("settings_save", { settings: copy(own) }).catch(e => toast("Einstellungen nicht gespeichert: " + e.message));
  }

  // ---- Kürzel. „own“: gab es vorher nicht, die übrigen behandelt studio.html, solange sie nicht geändert sind
  const click = (id) => () => $(id).click();
  const SPACES = {
    "Alles": { editor: true, side: true, panel: "params", console: false },
    "Nur Bild": { editor: false, side: false, panel: "params", console: false },
    "Bild und Regler": { editor: false, side: true, panel: "params", console: false },
    "Programmieren": { editor: true, side: false, panel: "params", console: true, sizes: { "--w-edit": 820 } },
  };
  const spaceNames = () => [...Object.keys(SPACES), ...Object.keys(own.workspaces)];
  const openSpace = (name) => { UI.applyLayout(own.workspaces[name] || SPACES[name]); if (cm) cm.refresh(); toast("Arbeitsbereich: " + name, 1400); };
  const ACTIONS = [
    { id: "run", label: "Ausführen", def: "ctrl+enter", row: "Strg/⌘ + Enter", fn: click("run") },
    { id: "seed", label: "Neuer Seed", def: "ctrl+shift+enter", row: "Strg/⌘ + ⇧ + Enter", fn: click("dice") },
    { id: "prev", label: "Vorheriger Seed", def: "alt+arrowleft", fn: click("seedPrev") },
    { id: "next", label: "Nächster Seed", def: "alt+arrowright", fn: click("seedNext") },
    { id: "search", label: "Suchen", def: "ctrl+k", row: "Strg/⌘ + K", fn: click("palBtn") },
    { id: "save", label: "Speichern", def: "ctrl+s", row: "Strg/⌘ + S", fn: () => save(false) },
    { id: "saveas", label: "Speichern unter", def: "ctrl+shift+s", fn: () => save(true) },
    { id: "file", label: "Datei-Menü", def: "ctrl+o", row: "Strg/⌘ + O", fn: () => fileMenu() },
    { id: "variants", label: "Varianten", def: "v", row: "V", py: true, fn: click("variants") },
    { id: "compare", label: "Regler vergleichen", def: "r", row: "R", py: true, fn: click("compareBtn") },
    { id: "ab", label: "Bild festhalten und vergleichen", def: "a", row: "A", own: true, fn: click("abBtn") },
    { id: "edit", label: "Im Bild arbeiten", def: "e", row: "E", own: true, py: true, fn: click("editBtn") },
    { id: "favourite", label: "Als Favorit merken", def: "f", row: "F", py: true, fn: click("favBtn") },
    { id: "shelf", label: "Meine Skizzen", def: "m", row: "M", fn: () => Extras.openShelf() },
    { id: "gallery", label: "Beispiele", def: "b", row: "B", fn: click("galleryBtn") },
    { id: "live", label: "Interaktiv-Modus", def: "i", row: "I", py: true, fn: click("tlLive") },
    { id: "play", label: "Abspielen oder anhalten", def: "space", row: "Leertaste", fn: () => { if (state.animated) setPlaying(!anim.playing); } },
    { id: "fit", label: "Ganzes Bild zeigen", def: "0", row: "0", fn: () => zoomFit() },
    { id: "editor", label: "Editor aus- und einblenden", def: "ctrl+b", row: "Strg/⌘ + B", fn: () => UI.toggleEditor() },
    { id: "snippet", label: "Codebaustein einfügen", def: "ctrl+j", row: "Strg/⌘ + J", own: true, py: true, fn: () => openSnippets() },
    { id: "help", label: "Hilfe", def: "f1", row: "F1", fn: click("help") },
    ...[1, 2, 3, 4].map(n => ({ id: "space" + n, label: () => `Arbeitsbereich „${spaceNames()[n - 1]}“`, def: "alt+" + n, own: true, fn: () => openSpace(spaceNames()[n - 1]) })),
    { id: "png", label: "PNG speichern", def: "", own: true, fn: click("expPng") },
    { id: "svg", label: "SVG speichern", def: "", own: true, py: true, fn: click("expSvg") },
    { id: "project", label: "Als Projekt speichern", def: "", own: true, fn: saveProject },
    { id: "shuffle", label: "Alle Regler würfeln", def: "", own: true, fn: click("shuffleParams") },
    { id: "reset", label: "Regler zurücksetzen", def: "", own: true, fn: click("resetParams") },
    { id: "solo", label: "Nur das Bild zeigen", def: "", own: true, fn: () => UI.soloImage() },
    { id: "output", label: "Ausgabefenster öffnen", def: "", own: true, fn: click("tlOut") },
  ];
  const FIXED = ["escape", "tab", "ctrl+z", "ctrl+y", "ctrl+shift+z", "ctrl+c", "ctrl+v", "ctrl+x", "ctrl+a", "ctrl+w", "ctrl+t", "ctrl+n", "ctrl+r", "f5", "ctrl+space"];
  const labelFor = (a) => typeof a.label === "function" ? a.label() : a.label;
  const keyOf = (a) => own.shortcuts[a.id] ?? a.def;
  function combo(e) {
    let k = e.key.toLowerCase();
    if (["control", "shift", "alt", "meta", "altgraph", "dead", "unidentified"].includes(k) || e.getModifierState?.("AltGraph")) return null;
    if (k === " ") k = "space";
    if (e.altKey && /^Digit\d$/.test(e.code)) k = e.code.slice(5);
    return (e.ctrlKey || e.metaKey ? "ctrl+" : "") + (e.altKey ? "alt+" : "") + (e.shiftKey && (k.length > 1 || /[\p{L}\d]/u.test(k)) ? "shift+" : "") + k;
  }
  const NAMES = { arrowleft: "←", arrowright: "→", arrowup: "↑", arrowdown: "↓", space: "Leertaste", enter: "Enter", delete: "Entf", home: "Pos1", end: "Ende", pageup: "Bild ↑", pagedown: "Bild ↓", backspace: "Rück" };
  function shortcutText(c) {
    if (!c) return "";
    const parts = c.split("+").filter(Boolean), k = c.endsWith("+") ? "+" : parts.pop();
    return (parts.includes("shift") ? "⇧ " : "") + (parts.includes("ctrl") ? MOD : "") + (parts.includes("alt") ? "Alt " : "") + (NAMES[k] || (k.length === 1 || /^f\d+$/.test(k) ? k.toUpperCase() : k));
  }
  function onKey(e) {
    if (tune.catching) { catchKey(e); return; }
    if (e.key === "Escape" && $("tune").classList.contains("on") && !document.querySelector("dialog[open]")) { closeTune(); e.stopImmediatePropagation(); return; }
    if (e.key === "Escape" && scrub.bubble) { closeBubble(); e.stopImmediatePropagation(); return; }
    if (document.querySelector(".overlay.on, dialog[open], .menu") || (live.on && document.activeElement === canvas && !e.ctrlKey && !e.metaKey)) return;
    const key = combo(e), typing = Extras.isTyping() || document.activeElement.tagName === "SELECT";
    if (!key || document.activeElement.closest?.("#nodeWrap") && !/ctrl|alt/.test(key)) return;
    const done = () => { e.preventDefault(); e.stopImmediatePropagation(); };
    if (editor.on && !typing && editKey(e, key)) { done(); return; }
    if (key === "escape") { if (ab.on && !typing) { closeAB(); done(); } return; }
    if (typing && !/^(ctrl|alt)\+|^f\d+$/.test(key)) return;           // einfache Tasten gehören beim Tippen dem Text
    if (key === "space" && /BUTTON|SUMMARY/.test(document.activeElement.tagName)) return;
    const hit = ACTIONS.find(a => keyOf(a) === key && (!a.py || python()));
    if (hit && (hit.own || hit.id in own.shortcuts)) { done(); hit.fn(); return; }
    // die Taste hat eine andere Aufgabe bekommen oder gar keine mehr
    if (!hit && ACTIONS.some(a => a.def === key && a.id in own.shortcuts)) done();
  }
  function drawKeyList() {
    $("keyList").querySelector("dl").innerHTML = KEYS.map(([k, t]) => {
      const a = ACTIONS.find(x => x.row === k), shown = a && a.id in own.shortcuts ? shortcutText(keyOf(a)) || "ohne" : k;
      return `<dt><kbd>${esc(shown)}</kbd></dt><dd>${esc(t)}</dd>`;
    }).join("");
  }
  const withKeys = (cmds) => cmds.map(c => {
    const a = c.kbd && ACTIONS.find(x => shortcutText(x.def) === c.kbd);
    return a ? { ...c, kbd: shortcutText(keyOf(a)) || undefined } : c;
  });

  // ---- Codebausteine: $0 ist die Stelle für die Schreibmarke
  const SNIPPETS = [
    ["Aufbau", "Animation", 'animation(frames=120, fps=30)\n\ndef draw():\n    background("#f4f1ea")\n    circle(width / 2 + 200 * cos(TAU * t), height / 2 + 200 * sin(TAU * t), 80)$0\n'],
    ["Aufbau", "Regler", 'anzahl = param("Anzahl", 40, 1, 200)$0\n'],
    ["Aufbau", "Farbe als Regler", 'farbe = param("Farbe", "#1f5fbf")$0\n'],
    ["Aufbau", "Ebene", 'with layer("Himmel"):\n    circle(width / 2, height / 2, 200)$0\n'],
    ["Aufbau", "Punkt zum Ziehen", 'p = handle("Sonne", width / 2, height / 3)\ncircle(p.x, p.y, 120)$0\n'],
    ["Aufbau", "Linie aus ziehbaren Punkten", 'punkte = handles("Weg", [(100, 600), (300, 200), (500, 500), (700, 150)])\nno_fill()\ncurve(punkte)$0\n'],
    ["Wiederholen", "Raster", 'n = 10\ns = width / n\nfor y in range(n):\n    for x in range(n):\n        circle((x + 0.5) * s, (y + 0.5) * s, s * 0.8)$0\n'],
    ["Wiederholen", "Im Kreis anordnen", 'for i in range(24):\n    with push():\n        translate(width / 2, height / 2)\n        rotate(TAU * i / 24)\n        rect(200, -10, 120, 20)$0\n'],
    ["Wiederholen", "Zufällig verstreut", 'for i in range(300):\n    circle(random(width), random(height), random(4, 30))$0\n'],
    ["Wiederholen", "Wellenlinien", 'no_fill()\nfor y in range(60, int(height) - 40, 14):\n    polyline([(x, y + 40 * noise(x * 0.01, y * 0.02)) for x in range(40, int(width) - 40, 6)])$0\n'],
    ["Farbe", "Palette", 'farben = palette("sunset")\nfill(random_choice(farben))$0\n'],
    ["Farbe", "Farbverlauf", 'fill(linear_gradient(0, 0, 0, height, ["#0b1f3a", "#f2a65a"]))\nrect(0, 0, width, height)$0\n'],
    ["Material", "Bild laden", 'bild = load_image("beispiel:kugeln")\nimage(bild, 0, 0, width, height)$0\n'],
    ["Material", "Text in der Mitte", 'text_align(CENTER, CENTER)\ntext_size(80)\ntext("plotart", width / 2, height / 2)$0\n'],
  ];
  function insertCode(code) {
    if (!cm) { toast("Dafür braucht es den großen Editor"); return; }
    if (NodeEditor.isActive()) NodeEditor.toggle();
    if (document.body.classList.contains("no-editor")) UI.toggleEditor(true);
    const cur = cm.getCursor("from"), line = cm.getLine(cur.line), indent = /^\s*/.exec(line)[0];
    const several = code.trimEnd().includes("\n");
    if (several && !cm.somethingSelected() && line.trim()) { cm.setCursor({ line: cur.line, ch: line.length }); code = "\n" + code.replace(/\n$/, ""); }
    else if (several && !line.trim()) cm.setSelection({ line: cur.line, ch: 0 }, { line: cur.line, ch: line.length });
    const pad = several && line.trim() && /:\s*$/.test(line) ? indent + "    " : indent;
    let text = several ? code.split("\n").map(l => l ? pad + l : l).join("\n") : code.replace(/\n$/, "");
    const mark = text.indexOf("$0"); text = text.replace("$0", "");
    const from = cm.getCursor("from"), start = cm.indexFromPos(from);
    cm.changeGeneration(true); cm.replaceSelection(text);
    if (mark >= 0) cm.setCursor(cm.posFromIndex(start + mark));
    cm.focus();
  }
  function openSnippets() {
    const groups = [...new Set(SNIPPETS.map(s => s[0]))].map(g => ({ head: g, items: SNIPPETS.filter(s => s[0] === g).map(([, label, code]) => ({ label, icon: "braces", words: code, fn: () => insertCode(code) })) }));
    const mine = own.snippets.map(s => ({ label: s.name, icon: "braces", words: s.code, fn: () => insertCode(s.code) }));
    const selected = cm && cm.getSelection().trim();
    UI.palette([...(mine.length ? [{ head: "Eigene", items: mine }] : []), ...groups,
      { head: "Verwalten", items: [...(selected ? [{ label: "Markierten Code als Baustein sichern", icon: "plus", fn: addSnippet }] : []),
        { label: "Eigene Bausteine bearbeiten", icon: "settings-2", fn: () => openTune("snips") }] }]);
  }
  async function addSnippet() {
    const code = cm ? cm.getSelection() : "";
    if (!code.trim()) { toast("Markiere zuerst den Code, der zum Baustein werden soll", 4000); return; }
    const name = await ask({ title: "Baustein sichern", ok: "Sichern", input: "", placeholder: "Name, zum Beispiel Sternenhimmel" });
    if (!name) return;
    const lines = code.split("\n"), cut = Math.min(...lines.filter(l => l.trim()).map(l => /^\s*/.exec(l)[0].length));
    own.snippets = [...own.snippets.filter(s => s.name !== name), { name, code: lines.map((l, i) => i || /^\s/.test(l) ? l.slice(Math.min(cut, /^\s*/.exec(l)[0].length)) : l).join("\n") }];
    saveSettings(); toast(`Baustein „${name}“ gesichert. Einfügen mit ${shortcutText(keyOf(ACTIONS.find(a => a.id === "snippet")))}.`, 4000);
    if ($("tune").classList.contains("on")) drawTune();
  }
  async function addSpace() {
    const name = await ask({ title: "Arbeitsbereich sichern", text: "Merkt sich, was offen ist und wie breit die Bereiche sind.", ok: "Sichern", input: "", placeholder: "Name, zum Beispiel Plotten" });
    if (!name) return;
    if (SPACES[name]) { toast("So heißt schon ein eingebauter Arbeitsbereich"); return; }
    own.workspaces[name] = UI.layout(); saveSettings(); toast(`Arbeitsbereich „${name}“ gesichert`);
    if ($("tune").classList.contains("on")) drawTune();
  }

  // ---- Fenster „Anpassen“
  const tune = { tab: "keys", catching: null };
  function openTune(tab = tune.tab) { tune.tab = tab; $("tune").classList.add("on"); drawTune(); $("tuneClose").focus({ preventScroll: true }); }
  function closeTune() { tune.catching = null; $("tune").classList.remove("on"); }
  function catchKey(e) {
    e.preventDefault(); e.stopImmediatePropagation();
    if (e.type !== "keydown") return;
    const a = tune.catching, key = combo(e);
    if (e.key === "Escape") { tune.catching = null; drawTune(); return; }
    if (!key) return;
    const plain = key === "backspace" || key === "delete";
    if (!plain && FIXED.includes(key)) { toast(`${shortcutText(key)} ist fest vergeben`); return; }
    tune.catching = null;
    const other = !plain && ACTIONS.find(x => x !== a && keyOf(x) === key);
    if (other) { own.shortcuts[other.id] = ""; toast(`Vorher: ${labelFor(other)}. Dort ist jetzt kein Kürzel mehr.`, 4000); }
    own.shortcuts[a.id] = plain ? "" : key;
    if (own.shortcuts[a.id] === a.def) delete own.shortcuts[a.id];
    saveSettings(); drawTune();
  }
  function drawTune() {
    const box = $("tuneBody"); box.innerHTML = "";
    for (const b of $("tuneTabs").children) b.setAttribute("aria-pressed", b.dataset.tab === tune.tab);
    const add = (html) => box.appendChild(el(html));
    if (tune.tab === "keys") {
      add('<p class="empty">Klick auf ein Kürzel und drück die neue Taste. Rücktaste entfernt es, Esc bricht ab. Kürzel ohne Strg oder Alt gelten nur, wenn du gerade nicht tippst.</p>');
      const list = add('<div class="tunelist"></div>');
      for (const a of ACTIONS) {
        const row = el(`<div class="tunerow"><span>${esc(labelFor(a))}</span>${a.id in own.shortcuts ? '<button class="btn ghost small">Standard</button>' : ""}<button class="btn small key">${tune.catching === a ? "Taste drücken …" : esc(shortcutText(keyOf(a)) || "ohne")}</button></div>`);
        const key = row.querySelector(".key"), std = row.querySelector(".ghost");
        key.classList.toggle("on", tune.catching === a); key.setAttribute("aria-label", `Kürzel für ${labelFor(a)}: ${shortcutText(keyOf(a)) || "ohne"}`);
        key.onclick = () => { tune.catching = tune.catching === a ? null : a; drawTune(); };
        if (std) std.onclick = () => {
          const other = ACTIONS.find(x => x !== a && a.def && keyOf(x) === a.def); if (other) own.shortcuts[other.id] = "";
          delete own.shortcuts[a.id]; saveSettings(); drawTune();
        };
        list.appendChild(row);
      }
      if (Object.keys(own.shortcuts).length) add('<button class="btn small">Alle auf Standard</button>').onclick = () => { own.shortcuts = {}; saveSettings(); drawTune(); };
    } else if (tune.tab === "snips") {
      add(`<p class="empty">Eigene Bausteine stehen in der Liste ganz oben. Mit <code>$0</code> legst du fest, wo danach die Schreibmarke steht.</p>`);
      const list = add('<div class="tunelist"></div>');
      own.snippets.forEach((s, i) => {
        const row = el(`<div class="tunerow snip2"><input type="text" value="${esc(s.name)}" aria-label="Name" maxlength="60"><button class="btn ghost small icon" title="Löschen">${icon("trash-2")}</button><textarea spellcheck="false" aria-label="Code" rows="${clamp(s.code.split("\n").length, 2, 12)}"></textarea></div>`);
        const name = row.querySelector("input"), code = row.querySelector("textarea"); code.value = s.code;
        name.onchange = () => { s.name = name.value.trim() || s.name; name.value = s.name; saveSettings(); };
        code.onchange = () => { s.code = code.value; saveSettings(); };
        row.querySelector("button").onclick = () => {
          own.snippets.splice(i, 1); saveSettings(); drawTune();
          toast(`„${s.name}“ gelöscht`, 6000, { label: "Rückgängig", fn: () => { own.snippets.splice(i, 0, s); saveSettings(); drawTune(); } });
        };
        list.appendChild(row);
      });
      const acts = add('<div class="acts"><button class="btn small">Leeren Baustein anlegen</button><button class="btn small">Aus dem markierten Code</button></div>');
      acts.children[0].onclick = () => { own.snippets.push({ name: "Neuer Baustein", code: "circle(width / 2, height / 2, 100)$0\n" }); saveSettings(); drawTune(); box.querySelector(".tunerow:last-child input").select(); };
      acts.children[1].onclick = addSnippet;
    } else {
      add('<p class="empty">Ein Arbeitsbereich merkt sich, was offen ist und wie breit es ist. Die ersten vier erreichst du mit Alt + 1 bis 4.</p>');
      const list = add('<div class="tunelist"></div>');
      for (const name of spaceNames()) {
        const mine = name in own.workspaces;
        const row = el(`<div class="tunerow"><span>${esc(name)}</span>${mine ? `<button class="btn ghost small">Neu sichern</button><button class="btn ghost small icon" title="Löschen">${icon("trash-2")}</button>` : ""}<button class="btn small use">Verwenden</button></div>`);
        row.querySelector(".use").onclick = () => { closeTune(); openSpace(name); };
        if (mine) {
          const [again, del] = row.querySelectorAll("button"), old = own.workspaces[name];
          again.onclick = () => { own.workspaces[name] = UI.layout(); saveSettings(); toast(`„${name}“ hat jetzt die aktuelle Aufteilung`); };
          del.onclick = () => { delete own.workspaces[name]; saveSettings(); drawTune(); toast(`„${name}“ gelöscht`, 6000, { label: "Rückgängig", fn: () => { own.workspaces[name] = old; saveSettings(); drawTune(); } }); };
        }
        list.appendChild(row);
      }
      add('<button class="btn small">Aktuelle Aufteilung sichern</button>').onclick = addSpace;
    }
    UI.nameButtons(box);
  }
  const tuneItems = () => ["-", { head: "Arbeitsbereich" }, ...spaceNames().map((n, i) => ({ label: n, icon: "panel-left", kbd: i < 4 ? shortcutText(keyOf(ACTIONS.find(a => a.id === "space" + (i + 1)))) : undefined, fn: () => openSpace(n) })),
    { label: "Aktuelle Aufteilung sichern …", icon: "plus", fn: addSpace }, "-", { label: "Kürzel und Bausteine anpassen …", icon: "settings-2", fn: () => openTune("keys") }];

  // ================================================================== Einhängen ins Studio
  function init() {                                         // aus Extras.init(), vor dem ersten Lauf
    initScrub(); initEditor(); initAB(); initJobs(); drawLayers([]);
    $("layReset").onclick = () => { delete state.params[LAY]; persist(); run(0); };
    $("layNew").onclick = newLayer; $("snipBtn").onclick = openSnippets;
    $("tuneClose").onclick = closeTune; $("tuneTabs").onclick = (e) => { const b = e.target.closest("[data-tab]"); if (b) { tune.catching = null; tune.tab = b.dataset.tab; drawTune(); } };
    document.addEventListener("keydown", onKey, true); addEventListener("keyup", (e) => { if (tune.catching) catchKey(e); }, true);
    document.addEventListener("visibilitychange", () => { if (document.hidden && saver.timer) backupNow(); });
    drawKeyList(); loadSettings();
  }
  function started(saved) { ready = true; offerBackup(saved); }
  const commands = () => [
    python() && { label: editor.on ? "Bearbeiten im Bild beenden" : "Im Bild arbeiten", icon: "mouse-pointer-2", kbd: "E", fn: () => toggleEdit(), words: "formen punkte griffe verschieben maus bearbeiten" },
    { label: "Bild festhalten und vergleichen", icon: "columns-2", kbd: "A", fn: () => openAB(), words: "varianten schieber nebeneinander a b" },
    python() && { label: "Ebenen", icon: "layers", fn: () => UI.panel("layers"), words: "ausblenden sperren mischen deckkraft" },
    python() && { label: "Codebaustein einfügen", icon: "braces", kbd: shortcutText("ctrl+j"), fn: () => setTimeout(openSnippets, 0), words: "snippet vorlage" },
    { label: "Als Projekt speichern", icon: "package", fn: saveProject, words: "zip bilder schriften weitergeben plotart datei" },
    { label: "Automatische Sicherungen", icon: "history", fn: () => setTimeout(backupMenu, 0), words: "backup absturz wiederherstellen" },
    DESKTOP && { label: "Warteschlange der Exporte", icon: "download", fn: () => { UI.panel("export"); if (!jobs.list.length) toast("Gerade wartet nichts"); }, words: "hintergrund video" },
    ...spaceNames().map(n => ({ label: "Arbeitsbereich: " + n, icon: "panel-left", fn: () => openSpace(n), words: "layout aufteilung" })),
    { label: "Tastenkürzel und Bausteine anpassen", icon: "settings-2", fn: () => openTune("keys"), words: "shortcuts einstellungen snippets" },
  ];
  return { init, started, noteState, backupNow, compute, keepFrames, framesOf, forget, preview, showStill, ran, shown, parallel, commands, withKeys, fileItems, tuneItems, favourites, isProject, openProject, keptParams,
           scrubbing: () => scrub.on, editing: () => editor.on };
})();
