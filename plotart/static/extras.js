// Alltagsfunktionen des Studios: Rückgängig und Verlauf, Rezept im Bild, eigene Farbpaletten, Skizzen-Übersicht, Regler-Vergleich.
// Wird vor dem Skript in studio.html geladen und benutzt daraus (erst zur Laufzeit): state, backend, DESKTOP, cm, getCode, setCode,
// setLang, run, persist, buildParams, currentThumb, deliver, confirmDiscard, openFile, live, anim, canvas …
"use strict";
window.Extras = (() => {
  const { $, esc, icon, toast, ask } = UI;
  const store = (key, value) => {
    try {
      if (value === undefined) return JSON.parse(localStorage.getItem(key));
      localStorage.setItem(key, JSON.stringify(value));
    } catch (e) { return null; }
  };
  const copy = (x) => JSON.parse(JSON.stringify(x ?? {}));
  const isTyping = () => {
    const el = document.activeElement;
    return (cm && cm.hasFocus()) || el.tagName === "TEXTAREA" || el.isContentEditable ||
      (el.tagName === "INPUT" && !["range", "checkbox", "color", "button"].includes(el.type));
  };

  // ================================================================== Rückgängig für Regler, Seed und Keyframes
  // Der Code hat sein eigenes Rückgängig im Editor. Hier zählt jede Änderung an Seed, Reglern und Keyframes.
  const undo = { past: [], future: [], cur: null, fresh: false, time: 0, name: null };
  const snapshot = () => JSON.stringify({ seed: state.seed, params: state.params, keys: state.keys });
  function changedName(a, b) {                              // genau ein Regler anders? → sein Name
    const x = JSON.parse(a), y = JSON.parse(b);
    if (x.seed !== y.seed || JSON.stringify(x.keys) !== JSON.stringify(y.keys)) return null;
    const names = [...new Set([...Object.keys(x.params), ...Object.keys(y.params)])]
      .filter(n => JSON.stringify(x.params[n]) !== JSON.stringify(y.params[n]));
    return names.length === 1 ? names[0] : null;
  }
  function noteState() {                                    // aus persist(): nach jeder Änderung
    const now = snapshot(), t = performance.now();
    if (undo.cur === null || undo.fresh) { undo.cur = now; return; }
    if (now === undo.cur) return;
    const name = changedName(undo.cur, now);
    // Ziehen an einem Regler ist ein einziger Schritt
    if (!(name && name === undo.name && t - undo.time < 900 && undo.past.length)) undo.past.push(undo.cur);
    if (undo.past.length > 200) undo.past.shift();
    Object.assign(undo, { cur: now, name, time: t, future: [] });
    showUndo();
  }
  function resetUndo() {                                    // aus setCode(): andere Skizze
    Object.assign(undo, { past: [], future: [], cur: null, name: null, fresh: true });
    setTimeout(() => { undo.fresh = false; }, 0);           // Regler, die im selben Zug gesetzt werden, zählen zum Anfang
    window.Course?.left(); showUndo();
  }
  function showUndo() {
    $("undoBtn").disabled = !undo.past.length; $("redoBtn").disabled = !undo.future.length;
  }
  function apply(snap) {                                    // Regler, Seed und Keyframes setzen, Bild neu
    const s = typeof snap === "string" ? JSON.parse(snap) : snap;
    state.seed = s.seed; state.params = copy(s.params); state.keys = copy(s.keys);
    $("seed").value = state.seed;
    const specs = state.specs; state.specSig = null; buildParams(specs);
    persist();
    if (!live.on) run(0);
  }
  function step(from, to) {
    if (!from.length) return false;
    to.push(undo.cur); undo.cur = from.pop(); undo.name = null;
    apply(undo.cur); showUndo();
    return true;
  }
  const back = () => step(undo.past, undo.future) || toast("Es gibt nichts rückgängig zu machen");
  const forward = () => step(undo.future, undo.past) || toast("Es gibt nichts zu wiederholen");

  // ================================================================== Verlauf der letzten Bilder (diese Sitzung)
  const trail = []; let trailTimer = null;
  function pictured() {                                     // aus runNow(): ein Bild ist fertig
    clearTimeout(trailTimer);
    trailTimer = setTimeout(async () => {
      if (live.on || state.lang !== "python" || $("sheet").classList.contains("stale")) return;
      window.Course?.pictured();
      const e = { code: getCode(), seed: state.seed, params: copy(state.params), keys: copy(state.keys), file: state.file, time: Date.now() };
      const same = (x) => x.code === e.code && x.seed === e.seed && JSON.stringify([x.params, x.keys]) === JSON.stringify([e.params, e.keys]);
      if (trail[0] && same(trail[0])) return;
      e.thumb = await currentThumb(180);
      if (!e.thumb || e.code !== getCode()) return;
      const i = trail.findIndex(same); if (i >= 0) trail.splice(i, 1);
      trail.unshift(e); trail.length = Math.min(trail.length, 40);
      drawTrail();
    }, 1100);
  }
  function drawTrail() {
    const box = $("trail"); box.innerHTML = ""; $("trailEmpty").hidden = trail.length > 0;
    for (const e of trail) {
      const d = document.createElement("div"); d.className = "fav";
      const time = new Date(e.time).toLocaleTimeString("de-AT", { hour: "2-digit", minute: "2-digit" });
      d.innerHTML = `<button title="${esc(`${time} Uhr, Seed ${e.seed}`)}: Bild zurückholen"><img src="${esc(e.thumb)}" alt=""><span>Seed ${e.seed}</span></button>`;
      d.firstChild.onclick = () => restoreTrail(e);
      box.appendChild(d);
    }
  }
  async function restoreTrail(e) {
    if (e.code !== getCode()) {
      if (e.file !== state.file) {                          // gehört zu einer anderen Skizze
        if (!await openDoc({ lang: "python", source: e.code, ...e })) return;
      } else {                                              // frühere Fassung derselben Skizze: Strg+Z im Editor führt zurück
        silent = true; if (cm) cm.setValue(e.code); else $("code").value = e.code; silent = false;
        NodeEditor.codeLoaded(e.code); updateFileLabel();
        apply(e);
      }
    } else apply(e);
    toast("Bild zurückgeholt");
  }

  // ================================================================== ein Dokument öffnen (Rezept, Verlauf, Kurs)
  async function openDoc(r, ask = true) {
    if (ask && !await confirmDiscard()) return false;
    state.file = null; state.savedSource = null; view.scale = null;
    state.params = copy(r.params); state.keys = copy(r.keys); state.seed = r.seed || 1; state.specSig = null;
    if (r.lang !== state.lang) setLang(r.lang, r.source); else setCode(r.source);
    updateFileLabel(); persist(); run(0); loadFavorites(); refreshHistory();
    return true;
  }

  // ================================================================== Rezept im Bild (Format: plotart/sketch/recipe.py)
  const KEY = "plotart", LANGS = { python: 1, p5: 1, processing: 1, r: 1, kotlin: 1 };
  const SIGN = [137, 80, 78, 71, 13, 10, 26, 10];
  const recipeOn = () => store("plotart-recipe") !== false;
  let crcTable = null;
  function crc32(bytes) {
    crcTable ||= Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ (n >>> 1) : n >>> 1; return n; });
    let c = 0xFFFFFFFF;
    for (const b of bytes) c = crcTable[(c ^ b) & 255] ^ (c >>> 8);
    return (c ^ 0xFFFFFFFF) >>> 0;
  }
  const isPng = (u) => SIGN.every((b, i) => u[i] === b);
  function* chunks(u) {
    const dv = new DataView(u.buffer, u.byteOffset, u.byteLength);
    for (let p = 8; p + 12 <= u.length;) {
      const size = dv.getUint32(p), end = p + 12 + size;
      if (end > u.length) return;
      yield { tag: String.fromCharCode(...u.subarray(p + 4, p + 8)), data: u.subarray(p + 8, end - 4), start: p, end };
      p = end;
    }
  }
  const head = new TextEncoder().encode(KEY + "\0\0\0\0\0");
  const isRecipe = (c) => c.tag === "iTXt" && head.every((b, i) => c.data[i] === b);
  function recipe() {
    const r = { plotart: 1, lang: state.lang, source: getCode(), seed: state.seed, params: copy(state.params) };
    if (Object.values(state.keys).some(v => v.length)) r.keys = copy(state.keys);
    const own = usedPalettes(r.source, r.params);
    if (Object.keys(own).length) r.palettes = own;
    return r;
  }
  function intoPng(u, r) {
    const body = new TextEncoder().encode(JSON.stringify(r)), tag = new TextEncoder().encode("iTXt");
    const block = new Uint8Array(12 + head.length + body.length), dv = new DataView(block.buffer);
    dv.setUint32(0, head.length + body.length); block.set(tag, 4); block.set(head, 8); block.set(body, 8 + head.length);
    dv.setUint32(block.length - 4, crc32(block.subarray(4, block.length - 4)));
    const parts = [u.subarray(0, 8)];
    for (const c of chunks(u)) {
      if (isRecipe(c)) continue;
      parts.push(u.subarray(c.start, c.end));
      if (c.tag === "IHDR") parts.push(block);
    }
    return parts;
  }
  async function sign(blob) {                               // vor dem Speichern: Code, Seed und Regler ins Bild
    if (!recipeOn()) return blob;
    try {
      if (blob.type === "image/png") {
        const u = new Uint8Array(await blob.arrayBuffer());
        if (isPng(u)) blob = new Blob(intoPng(u, recipe()), { type: "image/png" });
      } else if (blob.type === "image/svg+xml") {
        const svg = await blob.text(), text = JSON.stringify(recipe()).replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
        const block = `<plotart-rezept>${text}</plotart-rezept>`;
        blob = new Blob([svg.includes("<metadata>") ? svg.replace("<metadata>", () => "<metadata>" + block)
          : svg.replace(/<svg[^>]*>/, (m) => `${m}\n<metadata>${block}</metadata>`)], { type: "image/svg+xml" });
      }
      if (!store("plotart-recipe-told")) {
        store("plotart-recipe-told", true);
        toast("Code, Seed und Regler stecken jetzt im Bild: Zieh es ins Studio, um weiterzuarbeiten. Abschalten im Bereich Export unter „Bild“.", 9000);
      }
    } catch (e) { console.warn("Rezept nicht gespeichert", e); }
    return blob;
  }
  function checked(data) {                                  // nur erwartete Typen; der Code läuft hier noch nicht
    if (!data || typeof data !== "object" || typeof data.source !== "string" || !data.source.trim()) return null;
    const obj = (v) => v && typeof v === "object" && !Array.isArray(v) ? v : {};
    return { lang: LANGS[data.lang] ? data.lang : "python", source: data.source, seed: Math.max(1, parseInt(data.seed) || 1),
             params: obj(data.params), keys: obj(data.keys), palettes: cleanPalettes(data.palettes) };
  }
  async function readPicture(file) {
    try {
      if (/\.svg$/i.test(file.name)) {
        const doc = new DOMParser().parseFromString(await file.text(), "image/svg+xml");
        const el = doc.getElementsByTagName("plotart-rezept")[0];
        return el ? checked(JSON.parse(el.textContent)) : null;
      }
      const u = new Uint8Array(await file.arrayBuffer());
      if (!isPng(u)) return null;
      for (const c of chunks(u)) if (isRecipe(c)) return checked(JSON.parse(new TextDecoder().decode(c.data.subarray(head.length))));
    } catch (e) { /* kein lesbares Rezept */ }
    return null;
  }
  const isPicture = (f) => /\.(png|svg)$/i.test(f.name);
  // Rückgabe: true = erledigt (geöffnet oder abgebrochen), false = als gewöhnliches Bild behandeln
  async function openPicture(file, asImage) {
    const r = isPicture(file) && await readPicture(file);
    if (!r) return false;
    const title = (/^\s*(?:"""|'''|\/\/|#)\s*(.+?)\s*(?:"""|''')?\s*$/m.exec(r.source.split("\n", 1)[0]) || [])[1] || file.name;
    if (!await ask({ title: "Skizze aus dem Bild öffnen?",
      text: `In „${file.name}“ steckt „${title.slice(0, 80)}“ mit Seed ${r.seed}. Der Code läuft dann auf deinem Gerät: Öffne nur Bilder, denen du vertraust.`,
      ok: "Skizze öffnen", cancel: asImage ? "Nur als Bild verwenden" : "Abbrechen" })) return !asImage;
    if (!await confirmDiscard()) return true;
    takePalettes(r.palettes);
    await openDoc(r, false);
    toast("Skizze aus dem Bild geöffnet");
    return true;
  }

  // ================================================================== eigene Farbpaletten
  let own = {}, visiting = {}, builtin = {}, edit = null;    // visiting: Paletten eines geöffneten Bildes, nur für diese Sitzung
  function cleanPalettes(data) {
    const out = {};
    for (const [n, cols] of Object.entries(data && typeof data === "object" ? data : {})) {
      const name = n.replace(/["\\\r\n\t]/g, "").trim().slice(0, 40);
      const list = (Array.isArray(cols) ? cols : []).filter(c => /^#[0-9a-f]{6}$/i.test(c)).map(c => c.toLowerCase()).slice(0, 24);
      if (name && list.length && !(name in builtin)) out[name] = list;
    }
    return out;
  }
  const allOwn = () => ({ ...own, ...visiting });
  function usedPalettes(source, params) {
    const all = allOwn();
    if (/\bpalettes\s*\(/.test(source)) return all;
    const text = source.toLowerCase(), chosen = new Set(Object.values(params).map(v => String(v).toLowerCase()));
    return Object.fromEntries(Object.entries(all).filter(([n]) => text.includes(n.toLowerCase()) || chosen.has(n.toLowerCase())));
  }
  async function loadPalettes() {
    try { own = cleanPalettes(DESKTOP ? (await backend.call("palettes_load", {})).palettes : store("plotart-palettes")); }
    catch (e) { own = {}; }
    drawPalettes();
  }
  async function storePalettes() {
    if (DESKTOP) {
      try { await backend.call("palettes_save", { palettes: own }); } catch (e) { toast("Paletten nicht gespeichert: " + e.message); }
    } else store("plotart-palettes", own);
    drawPalettes();
    if (state.lang === "python" && /\bpalettes?\s*\(/.test(getCode())) { state.specSig = null; run(0); }
  }
  function takePalettes(list) {                              // aus einem Bild: neue übernehmen, gleichnamige nur für diese Sitzung
    visiting = {};
    let fresh = 0;
    for (const [n, cols] of Object.entries(list || {})) {
      if (!own[n]) { own[n] = cols; fresh++; } else if (own[n].join() !== cols.join()) visiting[n] = cols;
    }
    if (fresh) storePalettes();
  }
  const strip = (cols) => `<span class="strip">${cols.map(c => `<i style="background:${esc(c)}"></i>`).join("")}</span>`;
  function drawPalettes() {
    const mine = $("palOwn"), fixed = $("palBuiltin"); mine.innerHTML = fixed.innerHTML = "";
    $("palEmpty").hidden = Object.keys(own).length > 0;
    const row = (box, name, cols, mineToo) => {
      const d = document.createElement("div"); d.className = "palrow";
      d.innerHTML = `<button class="use" title="Für diese Skizze verwenden">${strip(cols)}<span>${esc(name)}</span></button>` +
        (mineToo ? `<button class="btn ghost small icon" title="Ändern">${icon("pencil")}</button><button class="btn ghost small icon" title="Löschen">${icon("trash-2")}</button>`
                 : `<button class="btn ghost small icon" title="Als eigene Palette übernehmen und ändern">${icon("copy")}</button>`);
      const [use, a, b] = d.querySelectorAll("button");
      use.onclick = () => usePalette(name);
      a.onclick = () => editPalette(mineToo ? name : name + " 2", cols, mineToo ? name : null);
      if (b) b.onclick = () => {
        delete own[name]; storePalettes();
        toast(`„${name}“ gelöscht`, 6000, { label: "Rückgängig", fn: () => { own[name] = cols; storePalettes(); } });
      };
      box.appendChild(d);
    };
    for (const [n, c] of Object.entries(own)) row(mine, n, c, true);
    for (const [n, c] of Object.entries(builtin)) row(fixed, n, c, false);
    UI.nameButtons($("panel-colors"));
  }
  function usePalette(name) {                                // Regler mit dieser Auswahl > palette("…") im Code > an der Schreibmarke einfügen
    const spec = state.specs.find(p => p.kind === "choice" && p.choices.some(([v]) => v === name));
    if (spec) { apply({ seed: state.seed, params: { ...state.params, [spec.name]: name }, keys: state.keys }); toast(`${spec.label}: ${name}`); return; }
    if (!cm || NodeEditor.isActive()) { toast(`Im Code: palette("${name}")`); return; }
    const src = getCode(), m = /\bpalette\(\s*(["'])(.*?)\1/.exec(src), known = new Set([...Object.keys(builtin), ...Object.keys(allOwn())]);
    if (m && known.has(m[2])) {
      cm.operation(() => {                                    // alle Stellen, die dieselbe Palette meinen; ein Strg+Z im Editor nimmt es zurück
        const spots = [...src.matchAll(/\bpalette\(\s*(["'])(.*?)\1/g)].filter(x => x[2] === m[2]).reverse();
        for (const x of spots) {
          const at = x.index + x[0].length - 1 - x[2].length;
          cm.replaceRange(name, cm.posFromIndex(at), cm.posFromIndex(at + x[2].length));
        }
      });
      if (!state.live) run(0);
      toast(`Palette „${m[2]}“ durch „${name}“ ersetzt`);
    } else {
      cm.replaceSelection(`palette("${name}")`); cm.focus();
      toast("An der Schreibmarke eingefügt. Beispiel: farben = palette(…), danach fill(random_choice(farben))", 5000);
    }
  }
  function editPalette(name, cols, old = null) {
    edit = { old, cols: [...cols] };
    $("palEdit").hidden = false; $("palName").value = name; drawEdit();
    $("palEdit").scrollIntoView({ block: "nearest" }); $("palName").focus();
  }
  function drawEdit() {
    const box = $("palColors"); box.innerHTML = "";
    edit.cols.forEach((c, i) => {
      const d = document.createElement("div");
      d.innerHTML = `<input type="color" value="${esc(c)}" aria-label="Farbe ${i + 1}"><button title="Farbe entfernen">${icon("x")}</button>`;
      d.firstChild.oninput = (e) => { edit.cols[i] = e.target.value; };
      d.lastChild.onclick = () => { edit.cols.splice(i, 1); drawEdit(); };
      box.appendChild(d);
    });
    const add = document.createElement("button"); add.className = "addcol"; add.title = "Farbe hinzufügen"; add.innerHTML = icon("plus");
    add.disabled = edit.cols.length >= 24;
    add.onclick = () => { edit.cols.push(edit.cols.at(-1) || "#ffcf33"); drawEdit(); };
    box.appendChild(add); UI.nameButtons(box);
  }
  function saveEdit() {
    const name = $("palName").value.replace(/["\\]/g, "").trim();
    if (!name) { toast("Die Palette braucht einen Namen"); $("palName").focus(); return; }
    if (!edit.cols.length) { toast("Die Palette braucht mindestens eine Farbe"); return; }
    if (name in builtin) { toast(`„${name}“ ist schon eingebaut, bitte einen anderen Namen wählen`); $("palName").focus(); return; }
    if (own[name] && name !== edit.old) { toast(`„${name}“ gibt es schon, bitte einen anderen Namen wählen`); $("palName").focus(); return; }
    // Umbenannt oder geändert: der Platz in der Liste bleibt
    own = Object.fromEntries(edit.old ? Object.entries(own).map(([n, c]) => n === edit.old ? [name, edit.cols] : [n, c]) : [...Object.entries(own), [name, edit.cols]]);
    delete visiting[name];
    edit = null; $("palEdit").hidden = true; storePalettes(); toast(`Palette „${name}“ gespeichert`);
  }
  const light = (c) => { const [r, g, b] = [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)); return .299 * r + .587 * g + .114 * b; };
  // Farben eines Bildes: k-means im OKLab-Raum, Start mit den am weitesten auseinanderliegenden Farben (immer gleiches Ergebnis)
  function dominant(source, n) {
    const k = Math.min(1, 96 / Math.max(source.width, source.height)), c = document.createElement("canvas");
    c.width = Math.max(1, Math.round(source.width * k)); c.height = Math.max(1, Math.round(source.height * k));
    const g = c.getContext("2d", { willReadFrequently: true }); g.drawImage(source, 0, 0, c.width, c.height);
    const px = g.getImageData(0, 0, c.width, c.height).data, pts = [];
    const lin = (v) => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4;
    for (let i = 0; i < px.length; i += 4) {
      if (px[i + 3] < 128) continue;
      const [r, gr, b] = [lin(px[i]), lin(px[i + 1]), lin(px[i + 2])];
      const l = Math.cbrt(.4122214708 * r + .5363325363 * gr + .0514459929 * b), m = Math.cbrt(.2119034982 * r + .6806995451 * gr + .1073969566 * b),
        s = Math.cbrt(.0883024619 * r + .2817188376 * gr + .6299787005 * b);
      pts.push([.2104542553 * l + .793617785 * m - .0040720468 * s, 2 * (1.9779984951 * l - 2.428592205 * m + .4505937099 * s),
                2 * (.0259040371 * l + .7827717662 * m - .808675766 * s), px[i], px[i + 1], px[i + 2]]);
    }
    if (!pts.length) return [];
    const d2 = (a, b) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2;
    const mean = (list) => list[0].map((_, j) => list.reduce((t, p) => t + p[j], 0) / list.length);
    let mids = [mean(pts)];
    const far = pts.map(p => d2(p, mids[0]));
    while (mids.length < n) {                                 // nächster Start: weit weg, aber kein einzelner Ausreißer
      const order = far.map((d, i) => [d, i]).sort((a, b) => b[0] - a[0]), pick = order[Math.floor(order.length * .01)];
      if (pick[0] < 1e-4) break;
      mids.push(pts[pick[1]]);
      pts.forEach((p, i) => { far[i] = Math.min(far[i], d2(p, mids.at(-1))); });
    }
    for (let round = 0; round < 14; round++) {
      const groups = mids.map(() => []);
      for (const p of pts) { let best = 0, bd = Infinity; mids.forEach((m, j) => { const d = d2(p, m); if (d < bd) { bd = d; best = j; } }); groups[best].push(p); }
      mids = groups.filter(gr => gr.length).map(mean);
    }
    const hex = mids.map(m => "#" + m.slice(3).map(v => Math.round(v).toString(16).padStart(2, "0")).join(""));
    return [...new Set(hex)].sort((a, b) => light(a) - light(b));
  }
  async function paletteFromPhoto(file) {
    let bmp;
    try { bmp = await createImageBitmap(file); } catch (e) { toast(`${file.name} lässt sich nicht als Bild lesen`); return; }
    editPalette(file.name.replace(/\.\w+$/, "").slice(0, 40), dominant(bmp, parseInt($("palCount").value)));
    toast("Farben gefunden. Du kannst sie noch ändern, dann speichern.");
  }
  async function paletteFromPicture() {
    const thumb = await currentThumb(200);
    if (!thumb) { toast("Es gibt noch kein Bild"); return; }
    const img = new Image(); img.src = thumb; await img.decode();
    editPalette("Aus " + fileStem().slice(0, 30), dominant(img, parseInt($("palCount").value)));
  }
  function initPalettes() {
    $("palNew").onclick = () => editPalette("Meine Palette", ["#1d3557", "#457b9d", "#a8dadc", "#f1faee", "#e63946"]);
    $("palPhoto").onclick = () => $("palIn").click();
    $("palIn").onchange = () => { const f = $("palIn").files[0]; $("palIn").value = ""; if (f) paletteFromPhoto(f); };
    $("palPicture").onclick = paletteFromPicture;
    $("palSave").onclick = saveEdit;
    $("palName").onkeydown = (e) => { if (e.key === "Enter") saveEdit(); };
    $("palCancel").onclick = () => { edit = null; $("palEdit").hidden = true; };
    $("palFlip").onclick = () => { edit.cols.reverse(); drawEdit(); };
    $("palSort").onclick = () => { edit.cols.sort((a, b) => light(a) - light(b)); drawEdit(); };
  }

  // ================================================================== Übersicht der eigenen Skizzen (Desktop)
  const shelf = { files: [], folders: [], folder: null, trash: [], thumbs: {}, dir: "" };      // folder: null = alle, "" = ohne Ordner, "#" = Papierkorb
  const base = (n) => n.split("/").pop(), dirOf = (n) => n.includes("/") ? n.slice(0, n.lastIndexOf("/")) : "";
  async function openShelf() {
    if (!DESKTOP) { toast("Die Skizzen-Übersicht gibt es in der Desktop-Version"); return; }
    UI.closeGallery(); $("shelf").classList.add("on"); $("shelfSearch").value = "";
    await loadShelf(); $("shelfSearch").focus({ preventScroll: true });
  }
  const closeShelf = () => $("shelf").classList.remove("on");
  async function loadShelf() {
    try {
      const [r, t] = await Promise.all([backend.call("sketch_files", {}), backend.call("trash_list", {})]);
      Object.assign(shelf, { files: r.files, folders: r.folders, dir: r.dir, trash: t.items });
      state.files = r.files.map(f => f.name);
      if (shelf.folder && shelf.folder !== "#" && !r.folders.includes(shelf.folder)) shelf.folder = null;
      drawShelf();
      const names = r.files.map(f => f.name); shelf.thumbs = {};
      for (let i = 0; i < names.length; i += 40) Object.assign(shelf.thumbs, (await backend.call("sketch_thumbs", { names: names.slice(i, i + 40) })).thumbs);
      drawShelfTiles();
    } catch (e) { toast(e.message); }
  }
  async function act(cmd, body, done) {                      // ein Befehl an den Server, danach neu zeichnen
    try { const r = await backend.call(cmd, body); if (done) await done(r); await loadShelf(); refreshFiles(); return r; }
    catch (e) { toast(e.message, 4000); return null; }
  }
  function drawShelf() {
    const box = $("shelfCats"); box.innerHTML = "";
    const add = (label, n, key, ic, drop) => {
      const b = document.createElement("button"); b.className = "item"; b.type = "button"; b.setAttribute("aria-pressed", shelf.folder === key);
      b.innerHTML = `${icon(ic)}<span>${esc(label)}</span><small>${n}</small>`;
      b.onclick = () => { shelf.folder = key; drawShelf(); };
      if (drop) {
        b.ondragover = (e) => { if (e.dataTransfer.types.includes("text/x-plotart")) { e.preventDefault(); b.classList.add("over"); } };
        b.ondragleave = () => b.classList.remove("over");
        b.ondrop = (e) => { e.preventDefault(); b.classList.remove("over"); drop(e.dataTransfer.getData("text/x-plotart")); };
      }
      box.appendChild(b);
    };
    const count = (f) => shelf.files.filter(x => dirOf(x.name) === f).length;
    add("Alle Skizzen", shelf.files.length, null, "layout-grid");
    if (shelf.folders.length) add("Ohne Ordner", count(""), "", "file", (n) => moveTo(n, ""));
    for (const f of shelf.folders) add(f, count(f), f, "folder", (n) => moveTo(n, f));
    const h = document.createElement("div"); h.className = "head"; box.appendChild(h);
    add("Papierkorb", shelf.trash.length, "#", "trash-2", trashFile);
    $("shelfPath").textContent = shelf.dir;
    const f = shelf.folder;
    $("shelfDel").hidden = !f || f === "#"; $("shelfEmpty").hidden = f !== "#" || !shelf.trash.length;
    $("shelfNew").hidden = f === "#";
    drawShelfTiles();
  }
  const when = (t) => new Date(t * 1000).toLocaleString("de-AT", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
  function drawShelfTiles() {
    const grid = $("shelfGrid"), q = $("shelfSearch").value.trim().toLowerCase(); grid.innerHTML = "";
    if (shelf.folder === "#") return drawTrash(grid);
    let list = shelf.files.filter(f => (q || shelf.folder === null || dirOf(f.name) === shelf.folder) && (!q || f.name.toLowerCase().includes(q)));
    if ($("shelfSort").value === "name") list = [...list].sort((a, b) => a.name.localeCompare(b.name, "de"));
    const missing = list.filter(f => !shelf.thumbs[f.name]);
    $("shelfThumbs").hidden = !missing.length; $("shelfThumbs").onclick = () => makeThumbs(missing);
    for (const f of list) {
      const d = document.createElement("div"); d.className = "tile"; d.draggable = true;
      const th = shelf.thumbs[f.name];
      d.innerHTML = `<button class="open" title="${esc(f.name)} öffnen"><div class="img">${th ? `<img src="data:image/jpeg;base64,${th}" alt="" draggable="false">` : icon("file")}</div></button>` +
        `<div class="t"><div><b>${esc(base(f.name).replace(/\.py$/, ""))}</b><small>${esc((dirOf(f.name) && shelf.folder === null ? dirOf(f.name) + " · " : "") + when(f.mtime))}</small></div>` +
        `<button class="btn ghost small icon" title="Umbenennen, verschieben, duplizieren, löschen" aria-label="Mehr" aria-haspopup="menu">${icon("ellipsis")}</button></div>`;
      if (f.name === state.file) d.classList.add("cur");
      d.querySelector(".open").onclick = async () => { if (await openFile(f.name)) closeShelf(); };
      const more = d.querySelector(".t button");
      more.onclick = () => fileActions(more, f.name);
      d.oncontextmenu = (e) => { e.preventDefault(); fileActions(more, f.name); };
      d.ondragstart = (e) => { e.dataTransfer.setData("text/x-plotart", f.name); e.dataTransfer.effectAllowed = "move"; };
      grid.appendChild(d);
    }
    if (!list.length) grid.innerHTML = `<p class="none">${q ? `Keine Skizze passt zu „${esc(q)}“.` : shelf.files.length ? "Dieser Ordner ist leer. Zieh Skizzen auf seinen Namen links, um sie hierher zu verschieben."
      : "Noch keine gespeicherten Skizzen. Strg + S speichert die aktuelle."}</p>`;
  }
  function drawTrash(grid) {
    $("shelfThumbs").hidden = true;
    for (const t of shelf.trash) {
      const d = document.createElement("div"); d.className = "tile";
      d.innerHTML = `<div class="img">${icon("trash-2")}</div><div class="t"><div><b>${esc(t.name.replace(/\.py$/, ""))}</b><small>gelöscht am ${esc(t.time)}</small></div></div><button class="btn small">Wiederherstellen</button>`;
      d.lastChild.onclick = () => act("trash_restore", { id: t.id }, (r) => toast(`${r.name} ist wieder da`));
      grid.appendChild(d);
    }
    if (!shelf.trash.length) grid.innerHTML = '<p class="none">Der Papierkorb ist leer.</p>';
  }
  function fileActions(anchor, name) {
    const targets = ["", ...shelf.folders].filter(f => f !== dirOf(name));
    UI.menu(anchor, [
      { label: "Öffnen", icon: "folder-open", fn: async () => { if (await openFile(name)) closeShelf(); } },
      { label: "Umbenennen …", icon: "pencil", fn: () => renameFile(name) },
      { label: "Duplizieren", icon: "copy", fn: () => act("sketch_file_copy", { name }, (r) => toast(`${r.name} angelegt`)) },
      ...(targets.length ? ["-", { head: "Verschieben nach" }, ...targets.map(f => ({ label: f || "Ohne Ordner", icon: f ? "folder" : "file", fn: () => moveTo(name, f) }))] : []),
      "-", { label: "In den Papierkorb", icon: "trash-2", fn: () => trashFile(name) }]);
  }
  function follow(from, r) {                                 // die gerade offene Skizze heißt jetzt anders
    if (state.file !== from) return;
    state.file = r.name; state.fileMtime = r.mtime; updateFileLabel(); persist(); refreshHistory();
  }
  async function renameFile(name) {
    const to = await ask({ title: "Skizze umbenennen", ok: "Umbenennen", input: base(name) });
    if (!to || to === base(name)) return;
    if (/[\\/]/.test(to)) { toast("Zum Verschieben zieh die Skizze auf einen Ordner"); return; }
    await act("sketch_file_move", { name, to: (dirOf(name) ? dirOf(name) + "/" : "") + to }, (r) => follow(name, r));
  }
  async function moveTo(name, folder) {
    if (!name || dirOf(name) === folder) return;
    await act("sketch_file_move", { name, to: (folder ? folder + "/" : "") + base(name) }, (r) => { follow(name, r); toast(folder ? `Verschoben nach „${folder}“` : "Aus dem Ordner genommen"); });
  }
  async function trashFile(name) {
    if (!name) return;
    await act("trash_put", { name }, (r) => {
      const open = state.file === name;
      if (open) { state.file = null; state.savedSource = null; updateFileLabel(); persist(); refreshHistory(); }
      toast(`${base(name)} liegt im Papierkorb` + (open ? ". Der Code bleibt im Editor offen." : ""), 7000,
        { label: "Rückgängig", fn: () => act("trash_restore", { id: r.id }) });
    });
  }
  async function makeThumbs(files) {                         // läuft nur auf Knopfdruck, weil dafür jede Skizze rechnet
    $("shelfThumbs").disabled = true; let bad = 0;
    for (const [i, f] of files.entries()) {
      if (!$("shelf").classList.contains("on")) break;
      $("shelfThumbs").querySelector("span").textContent = `${i + 1} von ${files.length} …`;
      try {
        const { source } = await backend.call("sketch_file_load", { name: f.name });
        const r = await backend.call("sketch_thumb", { source, params: {}, seed: 1, size: 360 });
        if (!r.png_base64) { bad++; continue; }
        const img = new Image(); img.src = "data:image/png;base64," + r.png_base64; await img.decode();
        const c = document.createElement("canvas"); c.width = img.width; c.height = img.height;
        const g = c.getContext("2d"); g.fillStyle = "#fbfaf7"; g.fillRect(0, 0, c.width, c.height); g.drawImage(img, 0, 0);
        const data = c.toDataURL("image/jpeg", .85).split(",")[1];
        await backend.call("sketch_thumb_save", { name: f.name, data }); shelf.thumbs[f.name] = data;
      } catch (e) { bad++; }
    }
    $("shelfThumbs").disabled = false; $("shelfThumbs").querySelector("span").textContent = "Vorschaubilder erzeugen";
    if (bad) toast(`${bad} ${bad === 1 ? "Skizze hat" : "Skizzen haben"} einen Fehler und daher kein Vorschaubild`, 4000);
    drawShelfTiles();
  }
  async function saved(name) {                               // nach dem Speichern: Vorschaubild ablegen
    try {
      const t = $("sheet").classList.contains("stale") ? null : await currentThumb(360);
      if (t) await backend.call("sketch_thumb_save", { name, data: t.split(",")[1] });
    } catch (e) { /* nur die Vorschau fehlt */ }
  }
  function initShelf() {
    $("shelfClose").onclick = closeShelf;
    $("shelfSearch").oninput = () => { if (shelf.folder === "#") { shelf.folder = null; drawShelf(); } else drawShelfTiles(); };
    $("shelfSort").onchange = drawShelfTiles;
    $("shelfNew").onclick = async () => {
      const f = await ask({ title: "Neuer Ordner", text: shelf.folder ? `Im Ordner „${shelf.folder}“` : "", ok: "Anlegen", input: "", placeholder: "z. B. Serie Wellen" });
      if (f) act("sketch_folder_new", { folder: (shelf.folder ? shelf.folder + "/" : "") + f }, (r) => { shelf.folder = r.folder; });
    };
    $("shelfDel").onclick = () => act("sketch_folder_remove", { folder: shelf.folder }, () => { shelf.folder = null; });
    $("shelfEmpty").onclick = async () => {
      const n = shelf.trash.length;
      if (await ask({ title: "Papierkorb endgültig leeren?", text: `${n} ${n === 1 ? "Skizze wird" : "Skizzen werden"} samt früheren Fassungen und Favoriten gelöscht. Das lässt sich nicht rückgängig machen.`, ok: "Endgültig löschen" }))
        act("trash_empty", {});
    };
  }

  // ================================================================== Regler-Vergleich: zwei Regler als Raster
  let cmpGen = 0;
  const SEED = "\0seed";
  const range = (p) => p.kind === "int" || p.kind === "float";
  const axes = () => [...state.specs.filter(p => range(p) || p.kind === "choice" || p.kind === "bool"), { name: SEED, label: "Seed", kind: "seed" }];
  const axis = (id) => axes().find(p => p.name === $(id).value);
  function openCompare() {
    if (state.lang !== "python") return;
    const opts = axes();
    if (opts.length < 2) { toast("Der Vergleich braucht mindestens einen Regler. Eine Zeile wie n = param(\"Anzahl\", 40, 1, 200) erzeugt einen.", 5000); return; }
    const keep = [$("cmpX").value, $("cmpY").value];
    for (const [i, id] of ["cmpX", "cmpY"].entries()) {
      $(id).innerHTML = ""; for (const p of opts) $(id).add(new Option(p.label, p.name));
      $(id).value = opts.some(p => p.name === keep[i]) && keep[0] !== keep[1] ? keep[i] : opts[i].name;
      fillRangeFields(id);
    }
    $("compare").classList.add("on"); drawCompare();
  }
  function fillRangeFields(id) {                             // „von“ und „bis“ nur bei Zahlen
    const p = axis(id), lo = $(id + "From"), hi = $(id + "To"), on = p && range(p);
    lo.hidden = hi.hidden = !on;
    if (on) { lo.value = p.min; hi.value = p.max; lo.step = hi.step = p.kind === "int" ? 1 : "any"; }
  }
  function steps(id, n) {
    const p = axis(id);
    if (p.kind === "choice") return p.choices.map(([v, l]) => [v, l]).slice(0, 12);
    if (p.kind === "bool") return [[true, "an"], [false, "aus"]];
    if (p.kind === "seed") return Array.from({ length: n }, (_, i) => [state.seed + i, String(state.seed + i)]);
    const lo = parseFloat($(id + "From").value), hi = parseFloat($(id + "To").value), out = [];
    for (let i = 0; i < n; i++) {
      let v = (Number.isFinite(lo) ? lo : p.min) + ((Number.isFinite(hi) ? hi : p.max) - (Number.isFinite(lo) ? lo : p.min)) * i / (n - 1);
      const s = p.step || (p.kind === "int" ? 1 : 0); if (s) v = p.min + Math.round((v - p.min) / s) * s;
      v = +Math.max(p.min, Math.min(p.max, v)).toFixed(6);
      if (!out.some(([x]) => x === v)) out.push([v, fmtVal(p, v)]);
    }
    return out;
  }
  async function drawCompare() {
    const gen = ++cmpGen, grid = $("cmpGrid"), X = axis("cmpX"), Y = axis("cmpY");
    if (X.name === Y.name) { grid.innerHTML = '<p class="none">Wähle zwei verschiedene Regler.</p>'; return; }
    const n = parseInt($("cmpN").value), xs = steps("cmpX", n), ys = steps("cmpY", n), source = getCode(), jobs = [];
    grid.style.setProperty("--n", xs.length);
    grid.innerHTML = `<div class="corner"><span>${esc(X.label)} →</span><span>${esc(Y.label)} ↓</span></div>` + xs.map(([, l]) => `<div class="cx">${esc(l)}</div>`).join("");
    for (const [yv, yl] of ys) {
      grid.insertAdjacentHTML("beforeend", `<div class="cy">${esc(yl)}</div>`);
      for (const [xv, xl] of xs) {
        const params = { ...state.params }; let seed = state.seed;
        for (const [p, v] of [[X, xv], [Y, yv]]) if (p.name === SEED) seed = v; else params[p.name] = v;
        const b = document.createElement("button"); b.className = "tile"; b.title = `${X.label}: ${xl}, ${Y.label}: ${yl} – übernehmen`;
        b.innerHTML = '<div class="img"></div>';
        b.onclick = () => { closeCompare(); apply({ seed, params, keys: state.keys }); toast("Übernommen. Strg + Z holt die alten Werte zurück."); };
        grid.appendChild(b); jobs.push([b, params, seed]);
      }
    }
    await Werkbank.parallel(jobs, async ([b, params, seed]) => {   // am Computer mehrere gleichzeitig
      if (gen !== cmpGen) return;
      const box = b.querySelector(".img");
      try {
        const r = await backend.call("sketch_thumb", { source, params: paramsWithKeys(params), seed, size: 300 });
        if (gen !== cmpGen) return;
        if (r.sketch_error) { b.classList.add("err"); box.textContent = r.sketch_error.message; } else box.innerHTML = thumbHtml(r);
      } catch (e) { if (gen !== cmpGen) return; b.classList.add("err"); box.textContent = e.message; }
    });
  }
  const closeCompare = () => { cmpGen++; $("compare").classList.remove("on"); };
  async function saveCompare() {                             // das Raster als ein Bild, mit Beschriftung
    const cells = [...$("cmpGrid").children], cols = parseInt($("cmpGrid").style.getPropertyValue("--n")) + 1;
    const imgs = await Promise.all(cells.map(async (c) => {
      const el = c.querySelector(".img > *"); if (!el) return null;
      const img = new Image(); img.src = el.tagName === "IMG" ? el.src : "data:image/svg+xml;charset=utf-8," + encodeURIComponent(new XMLSerializer().serializeToString(el));
      try { await img.decode(); return img; } catch (e) { return null; }
    }));
    if (!imgs.some(Boolean)) { toast("Die Bilder werden noch gerechnet"); return; }
    const S = 300, G = 14, L = 110, T = 54, rows = Math.ceil(cells.length / cols), c = document.createElement("canvas");
    c.width = L + (cols - 1) * (S + G) + G; c.height = T + (rows - 1) * (S + G) + G;
    const g = c.getContext("2d"); g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height); g.fillStyle = "#1f2226"; g.textBaseline = "middle";
    cells.forEach((el, i) => {
      const cx = i % cols, cy = Math.floor(i / cols), x = L + (cx - 1) * (S + G), y = T + (cy - 1) * (S + G);
      g.font = '500 17px "Instrument Sans", sans-serif';
      if (i === 0) { g.font = '600 14px "Instrument Sans", sans-serif'; g.textAlign = "left"; [...el.children].forEach((s, j) => g.fillText(s.textContent, 10, 17 + 20 * j, L - 14)); }
      else if (cy === 0) { g.textAlign = "center"; g.fillText(el.textContent, x + S / 2, T / 2, S); }
      else if (cx === 0) { g.textAlign = "right"; g.fillText(el.textContent, L - 14, y + S / 2, L - 20); }
      else if (imgs[i]) { const k = S / Math.max(imgs[i].width, imgs[i].height), w = imgs[i].width * k, h = imgs[i].height * k; g.drawImage(imgs[i], x + (S - w) / 2, y + (S - h) / 2, w, h); }
    });
    c.toBlob(b => b && deliver(b, fileStem() + "_vergleich.png"), "image/png");
  }
  function initCompare() {
    $("compareBtn").onclick = openCompare; $("cmpClose").onclick = closeCompare; $("cmpSave").onclick = saveCompare;
    for (const id of ["cmpX", "cmpY"]) $(id).onchange = () => { fillRangeFields(id); drawCompare(); };
    for (const id of ["cmpXFrom", "cmpXTo", "cmpYFrom", "cmpYTo", "cmpN"]) $(id).onchange = drawCompare;
  }

  // ================================================================== Druck-PDF (plotart/sketch/printpdf.py)
  const pdfSize = () => {                                    // Endformat in mm; ohne Angabe 1:1 bei Skizzen in mm
    const w = parseFloat($("pdfWidth").value) || (state.unit === "mm" ? state.width : 0);
    return w && [w, w * state.height / state.width];
  };
  function pdfInfo() {
    const s = pdfSize(), b = parseFloat($("pdfBleed").value) || 0, dpi = parseInt($("pdfDpi").value);
    if (document.activeElement !== $("pdfHeight")) $("pdfHeight").value = parseFloat($("pdfWidth").value) ? +s[1].toFixed(1) : "";
    $("pdfInfo").textContent = s ? `Endformat ${fmtNum(s[0])} × ${fmtNum(s[1])} mm, mit Beschnitt ${fmtNum(s[0] + 2 * b)} × ${fmtNum(s[1] + 2 * b)} mm, ` +
      `${Math.round((s[0] + 2 * b) / 25.4 * dpi)} × ${Math.round((s[1] + 2 * b) / 25.4 * dpi)} Pixel. Farben in sRGB; in CMYK wandelt die Druckerei um.` +
      (state.animated ? " Bei Animationen das erste Bild." : "") : "Skizze in Pixeln: bitte Breite oder Höhe in mm angeben";
  }
  async function makePdf() {
    const s = pdfSize(), out = $("pdfResult");
    if (!s) { toast("Bitte die Breite in mm angeben"); $("pdfWidth").focus(); return; }
    out.className = "vidmsg"; out.textContent = "rechnet …"; $("pdfStart").disabled = true;
    let st;
    try {
      const job = st = await backend.call("export_start", { source: getCode(), params: paramsWithKeys(), seed: state.seed, format: "pdf", name: fileStem(),
        print_width: s[0], bleed: parseFloat($("pdfBleed").value) || 0, marks: $("pdfMarks").checked, dpi: parseInt($("pdfDpi").value), edge: $("pdfEdge").value });
      while (st.state === "running") { await new Promise(r => setTimeout(r, 350)); st = await backend.call("export_status", { id: job.id }); }
    } catch (e) { st = { state: "error", error: e.message }; }
    $("pdfStart").disabled = false;
    if (st.state === "done") { out.innerHTML = `✓ PDF in ${fmtNum(st.seconds)} s · ${fileLink(st)} (auch im Ordner output/)`; out.querySelector("a").click(); }
    else { out.className = "vidmsg err"; out.textContent = st.error || "Fehlgeschlagen"; }
  }
  function initExport() {
    $("expRecipe").checked = recipeOn(); $("expRecipe").onchange = () => store("plotart-recipe", $("expRecipe").checked);
    $("pdfStart").onclick = makePdf;
    $("pdfHeight").oninput = () => { const h = parseFloat($("pdfHeight").value); $("pdfWidth").value = h ? +(h * state.width / state.height).toFixed(1) : ""; pdfInfo(); };
    for (const id of ["pdfWidth", "pdfBleed", "pdfDpi"]) $(id).addEventListener("input", pdfInfo);
  }

  // ================================================================== Einhängen ins Studio
  // Eigene Paletten, Kamera und Sensoren gehen mit jedem Befehl mit, der eine Skizze ausführt oder verpackt
  function context(body) {
    const add = {};
    if (Object.keys(allOwn()).length || /\bpalettes?\s*\(/.test(body.source)) add.palettes = allOwn();
    return { ...body, ...add, ...(window.Inputs ? Inputs.payload(body.source) : {}) };
  }
  function init() {                                          // aus init() in studio.html, vor dem ersten Lauf
    const call = backend.call;
    backend.call = (cmd, body) => call.call(backend, cmd, body && typeof body.source === "string" && cmd !== "sketch_file_save" ? context(body) : body);
    $("undoBtn").onclick = back; $("redoBtn").onclick = forward; showUndo(); drawTrail();
    initPalettes(); initShelf(); initCompare(); initExport(); drawPalettes();
    document.addEventListener("keydown", (e) => {
      const mod = e.ctrlKey || e.metaKey, k = e.key.toLowerCase();
      if (e.key === "Escape") { if (!document.querySelector("dialog[open]")) { closeShelf(); closeCompare(); } return; }
      if (document.querySelector(".overlay.on, dialog[open]")) return;
      if (mod && !e.altKey && (k === "z" || k === "y") && !isTyping() && !NodeEditor.isActive()) {
        e.preventDefault(); (k === "y" || e.shiftKey ? forward : back)();
      } else if (!mod && !e.altKey && k === "m" && !isTyping() && !(live.on && document.activeElement === canvas)) { e.preventDefault(); openShelf(); }
      else if (!mod && !e.altKey && k === "r" && !isTyping() && state.lang === "python" && !(live.on && document.activeElement === canvas)) { e.preventDefault(); openCompare(); }
    });
    window.Inputs?.init(); window.Course?.init(); Werkbank.init();
    return loadPalettes();
  }
  const setBuiltin = (p) => { builtin = p || {}; drawPalettes(); };
  const commands = () => [
    { label: "Regler oder Seed rückgängig", icon: "undo-2", fn: back, words: "zurück undo" },
    { label: "Regler oder Seed wiederholen", icon: "redo-2", fn: forward, words: "vor redo" },
    DESKTOP && { label: "Meine Skizzen ansehen", icon: "folder-open", kbd: "M", fn: openShelf, words: "ordner dateien umbenennen papierkorb duplizieren" },
    state.lang === "python" && { label: "Regler vergleichen", icon: "grid-3x3", kbd: "R", fn: openCompare, words: "raster matrix parameter" },
    state.lang === "python" && { label: "Farbpaletten", icon: "palette", fn: () => UI.panel("colors"), words: "farben foto" },
    state.lang === "python" && { label: "Letzte Bilder ansehen", icon: "history", fn: () => { UI.panel("favs"); $("trailHead").scrollIntoView({ block: "start" }); }, words: "verlauf" },
    ...(window.Inputs ? Inputs.commands() : []), ...(window.Course ? Course.commands() : []),
  ];
  return { init, noteState, resetUndo, pictured, sign, openPicture, isPicture, openDoc, openShelf, saved, setBuiltin, commands, recipeOn,
           pdfInfo, store, context, recipe, takePalettes, apply, restore: restoreTrail, back, forward, isTyping };
})();
