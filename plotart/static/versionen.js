/* plotart Studio – automatisches Speichern und Versionen (am Computer: plotart/backups.py, im Browser: localStorage).
   noteState() kommt aus persist(), also nach jeder Änderung. Zweieinhalb Sekunden später sichert backupNow() den Stand als Version
   und schreibt ihn, wenn es schon eine Datei gibt, auch dorthin. Der Bereich „Versionen“ rechts zeigt alles, was es zu diesem
   Werk gibt: ansehen, vergleichen, zurückholen, festhalten. Zurückholen ist nie endgültig, der jetzige Stand wird vorher gesichert. */
"use strict";
window.Versionen = (() => {
  const { $, esc, icon, toast, ask } = UI;
  const store = (key, value) => Extras.store(key, value);
  const copy = (x) => JSON.parse(JSON.stringify(x ?? null));
  const el = (html) => { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstChild; };
  const WEB = "plotart-sicherung", MAX_WEB = 40, SLOT = 60;
  const newId = () => Math.random().toString(36).slice(2, 10);
  const saver = { timer: null, last: "", session: newId(), ok: true, time: 0, error: "", busy: Promise.resolve() };
  try { saver.session = sessionStorage.getItem("plotart-sitzung") || saver.session; sessionStorage.setItem("plotart-sitzung", saver.session); } catch (e) { /* gilt für dieses Fenster */ }
  let ready = false, list = [], open = null, all = false;
  const autosave = () => store("plotart-autosave") !== false;

  // ================================================================== sichern
  function noteState() {
    if (!ready) return;
    clearTimeout(saver.timer); saver.timer = setTimeout(() => backupNow(), 2500);
  }
  /** Ergebnis eines Laufs: Von einem Stand mit Fehler wird nie der letzte funktionierende überschrieben */
  function ran(error) { saver.ok = !error; }
  /** Ein anderes Werk ist offen (setCode) */
  function fresh() { state.work = newId(); open = null; if (visible()) setTimeout(refresh, 0); }
  const now = () => ({ source: getCode(), seed: state.seed, params: copy(state.params), keys: copy(state.keys), lang: state.lang, file: state.file,
    title: Werkbank.titleOf(getCode()), work: state.work });
  const pristine = (s) => untouched(s.source) && !Object.keys(s.params).length;

  /** Den jetzigen Stand sichern. why: "gespeichert" (Strg + S), "festhalten" oder nichts. Liefert die Kennung der Version oder null */
  function backupNow(why = "") {
    clearTimeout(saver.timer); saver.timer = null;
    saver.busy = saver.busy.then(() => put(why)).catch(e => { saver.last = ""; saver.error = e.message; return null; });
    const done = saver.busy;
    done.then(() => { if (visible()) refresh(); });
    return done;
  }
  async function put(why) {
    const saved = why === "gespeichert", force = saved || why === "festhalten";
    const s = now(), sig = JSON.stringify(s);
    if (!s.source.trim() || pristine(s) && !force) return null;
    if (sig !== saver.last || force) {
      const ok = saver.ok;
      // beim Schließen des Fensters bleibt keine Zeit für ein kleines Bild
      const thumb = ok && !document.hidden && !$("sheet").classList.contains("stale") ? await currentThumb(120).catch(() => null) : null;
      const body = { ...s, ok, thumb, saved, session: saver.session };
      saver.id = (DESKTOP ? await backend.call("backup_put", body) : webPut(body)).id;
      Object.assign(saver, { last: sig, time: Date.now(), error: "" });
    }
    if (autosave() && !saved && DESKTOP && s.lang === "python" && state.file === s.file && s.file && isDirty()) await saveFile();
    return saver.id;
  }
  async function saveFile() {
    const name = state.file, source = getCode();
    try {
      const r = await backend.call("sketch_file_save", { name, source, overwrite: true, auto: true, expect: state.fileMtime });
      if (state.file !== name || r.changed) return;         // ein anderes Programm war schneller: das Studio fragt nach
      state.fileMtime = r.mtime; state.savedSource = source; updateFileLabel(); refreshHistory();
    } catch (e) { toast("Automatisch speichern ging nicht: " + e.message); }
  }
  // ---- im Browser: dieselben Regeln in localStorage
  function webWrite(items) {
    for (;;) {
      while (items.length > MAX_WEB && drop(items));
      try { localStorage.setItem(WEB, JSON.stringify(items)); return; }
      catch (e) { if (items.length < 2 || !drop(items)) throw new Error("Der Speicher dieses Browsers ist voll"); }
    }
  }
  function drop(items) {                                    // die älteste ohne Namen weicht
    const i = items.findLastIndex(b => !b.name);
    if (i > 0) items.splice(i, 1);
    return i > 0;
  }
  function webPut({ session, ...body }) {
    const items = store(WEB) || [], t = Date.now() / 1000, top = items.find(b => b.session === session && !b.name);
    const same = top && top.work === body.work && top.file === body.file && t - (top.start ?? top.time) < SLOT && !(top.ok !== false && !body.ok);
    const entry = { ...body, time: t, session, start: same ? top.start : t, id: same ? top.id : t.toString(36).replace(".", "") + newId().slice(0, 3) };
    if (same) items[items.indexOf(top)] = entry; else items.unshift(entry);
    webWrite(items);
    return entry;
  }
  const load = async (b) => typeof b.source === "string" ? b : DESKTOP ? backend.call("backup_load", { id: b.id }) : (store(WEB) || []).find(x => x.id === b.id);
  async function setName(b, name) {
    if (DESKTOP) return backend.call("backup_name", { id: b.id, name });
    const items = store(WEB) || [], hit = items.find(x => x.id === b.id);
    if (hit) { hit.name = name; webWrite(items); }
  }

  // ================================================================== Liste
  const mine = (b) => state.file && b.file === state.file || b.work && b.work === state.work;
  async function fetchList(everything) {
    if (!DESKTOP) return (store(WEB) || []).filter(b => everything || mine(b)).sort((a, b) => b.time - a.time);
    return (await backend.call("backup_list", everything ? {} : { file: state.file, work: state.work })).items;
  }
  const visible = () => $("panel-versions").classList.contains("on") && !document.body.classList.contains("no-side");
  async function refresh() {
    try { list = await fetchList(all); } catch (e) { saver.error = e.message; }
    draw();
  }
  function when(sec) {
    const d = new Date(sec * 1000), mins = Math.round((Date.now() - d) / 60000), time = d.toLocaleTimeString("de-AT", { hour: "2-digit", minute: "2-digit" });
    if (mins < 1) return "gerade eben";
    if (mins < 60) return `vor ${mins} min`;
    return d.toDateString() === new Date().toDateString() ? time + " Uhr" : d.toLocaleDateString("de-AT", { day: "numeric", month: "long" }) + ", " + time + " Uhr";
  }
  /** Zeilen vergleichen: [["-" | "+" | " ", Text, Zeilennummer]] */
  function diff(a, b) {
    const x = a.split("\n"), y = b.split("\n"), out = [];
    let i = 0, n = x.length, m = y.length;
    while (i < n && i < m && x[i] === y[i]) i++;
    while (n > i && m > i && x[n - 1] === y[m - 1]) { n--; m--; }
    const p = x.slice(i, n), q = y.slice(i, m);
    if (p.length * q.length > 250000) return [...p.map((t, k) => ["-", t, i + k + 1]), ...q.map((t, k) => ["+", t, i + k + 1])];
    const len = Array.from({ length: p.length + 1 }, () => new Uint16Array(q.length + 1));
    for (let j = p.length - 1; j >= 0; j--) for (let k = q.length - 1; k >= 0; k--) len[j][k] = p[j] === q[k] ? len[j + 1][k + 1] + 1 : Math.max(len[j + 1][k], len[j][k + 1]);
    for (let j = 0, k = 0; j < p.length || k < q.length;) {
      if (j < p.length && k < q.length && p[j] === q[k]) { out.push([" ", q[k], i + k + 1]); j++; k++; }
      else if (j < p.length && (k >= q.length || len[j + 1][k] >= len[j][k + 1])) out.push(["-", p[j], i + j++ + 1]);
      else out.push(["+", q[k], i + k++ + 1]);
    }
    return out;
  }
  /** Was sich gegenüber der Version davor geändert hat, in einer Zeile */
  function summary(b, before) {
    if (!before) return "Beginn";
    if (b.source === before.source) return b.seed !== before.seed ? `Seed ${b.seed}` : JSON.stringify(b.params) !== JSON.stringify(before.params) ? "Regler verändert" : "Keyframes verändert";
    const d = diff(before.source, b.source), added = d.filter(l => l[0] === "+" && l[1].trim()), gone = d.filter(l => l[0] === "-" && l[1].trim());
    const text = (added[0] || gone[0] || ["", ""])[1].trim(), more = Math.max(added.length, gone.length) - 1;
    return !text ? "Leerzeilen" : (added.length ? "" : "Gelöscht: ") + text + (more > 0 ? ` (und ${more} weitere ${more === 1 ? "Zeile" : "Zeilen"})` : "");
  }
  function draw() {
    const box = $("verList"), file = state.file && state.lang === "python";
    $("verState").innerHTML = saver.error ? `<b class="bad">Sichern ging nicht:</b> ${esc(saver.error)}`
      : `${saver.time ? `Zuletzt gesichert ${when(saver.time / 1000)}` : "Jede Änderung wird von selbst gesichert"}${file && autosave() && DESKTOP ? `, auch in <code>${esc(state.file)}</code>` : ""}.`;
    $("verAll").setAttribute("aria-pressed", all); $("verAll").classList.toggle("on", all);
    $("verEmpty").hidden = list.length > 0;
    if (box.contains(document.activeElement) && document.activeElement.tagName === "INPUT") return;
    box.replaceChildren();
    list.slice(0, 200).forEach((b, i) => {
      const title = b.name || when(b.time), sub = all ? `${b.file || b.title || "Skizze"}` : summary(b, list[i + 1]);
      const tags = (b.ok === false ? '<i class="tag bad">mit Fehler</i>' : "") + (b.saved ? '<i class="tag">gespeichert</i>' : "") + (b.name ? '<i class="tag keep">festgehalten</i>' : "");
      const row = el(`<div class="ver${b.id === open ? " open" : ""}" role="listitem"><button class="verhead" aria-expanded="${b.id === open}" data-hint="${esc(title)}: Klicken zeigt, was seither anders ist, und holt diese Version zurück.">
        ${b.thumb ? `<img src="${esc(b.thumb)}" alt="">` : `<span class="nopic">${icon(b.ok === false ? "triangle-alert" : "code-xml")}</span>`}
        <span><b>${esc(title)}</b>${tags}<small>${b.name ? esc(when(b.time)) + ", " : ""}${esc(sub)}</small></span></button></div>`);
      row.firstChild.onclick = () => { open = open === b.id ? null : b.id; draw(); };
      if (b.id === open) detail(row, b);
      box.appendChild(row);
    });
    UI.nameButtons(box);
  }
  async function detail(row, b) {
    const more = el(`<div class="vermore"><div class="acts"><button class="btn small primary" data-do="back">Zurückholen</button><button class="btn small" data-do="compare">Bilder vergleichen</button>
      <button class="btn small" data-do="name">${b.name ? "Umbenennen" : "Festhalten"}</button></div><div class="verdiff"></div></div>`);
    const act = { back: () => restore(b), compare: () => load(b).then(r => Werkbank.compare({ ...r, params: r.params || {} })), name: () => rename(b) };
    more.querySelector('[data-do="back"]').dataset.hint = "Zurückholen: Holt Code, Regler und Seed dieser Version. Der jetzige Stand bleibt als eigene Version erhalten.";
    more.querySelector('[data-do="compare"]').dataset.hint = "Bilder vergleichen: Legt das Bild dieser Version neben das jetzige, mit einer Trennlinie zum Ziehen.";
    more.querySelector('[data-do="name"]').dataset.hint = "Festhalten: Gibt der Version einen Namen. Festgehaltene Versionen werden nie aufgeräumt.";
    more.querySelector('[data-do="compare"]').hidden = b.lang !== "python" || state.lang !== "python" || b.ok === false;
    more.onclick = (e) => act[e.target.closest("[data-do]")?.dataset.do]?.();
    row.appendChild(more);
    let r;
    try { r = await load(b); } catch (e) { more.lastChild.textContent = e.message; return; }
    const d = r.lang === state.lang ? diff(r.source, getCode()).filter(l => l[0] !== " ") : [];
    more.lastChild.innerHTML = r.lang !== state.lang ? "<p>In einer anderen Sprache geschrieben.</p>" : !d.length
      ? `<p>${r.seed === state.seed && JSON.stringify(r.params) === JSON.stringify(state.params) ? "Entspricht dem jetzigen Stand." : "Gleicher Code, andere Regler oder anderer Seed."}</p>`
      : `<p>Seither geändert:</p><pre>${d.slice(0, 40).map(([t, line, nr]) => `<span class="${t === "+" ? "add" : "del"}">${t} ${esc(line) || " "}</span>`).join("")}</pre>${d.length > 40 ? `<p>und ${d.length - 40} weitere Zeilen</p>` : ""}`;
  }

  // ================================================================== zurückholen und festhalten
  async function restore(b) {
    try {
      const r = await load(b), before = now();
      if (!r) throw new Error("Diese Version gibt es nicht mehr");
      await backupNow();
      await bring(r);
      toast(`Version von ${new Date(r.time * 1000).toLocaleString("de-AT", { dateStyle: "short", timeStyle: "short" })} zurückgeholt`, 8000, { label: "Rückgängig", fn: () => bring(before) });
    } catch (e) { toast(e.message); }
  }
  async function bring(r) {
    const doc = { ...r, params: copy(r.params) || {}, keys: copy(r.keys) || {} };
    if (mine(r) && r.lang === state.lang) {                 // dasselbe Werk: Datei und Rückgängig im Editor bleiben
      silent = true; if (cm) cm.setValue(r.source); else $("code").value = r.source; silent = false;
      NodeEditor.codeLoaded(r.source); Werke.nodes(r.source); updateFileLabel(); Extras.apply(doc);
      if (visible()) refresh();
      return;
    }
    await Extras.openDoc(doc, false);
    state.work = r.work || state.work;
    if (DESKTOP && r.file) {                                // gehört zu einer Datei: Speichern schreibt wieder dorthin
      try {
        const f = await backend.call("sketch_file_load", { name: r.file });
        Object.assign(state, { file: f.name, fileMtime: f.mtime, savedSource: f.source });
        updateFileLabel(); persist(); loadFavorites(); refreshHistory();
      } catch (e) { /* die Datei gibt es nicht mehr */ }
    }
    all = false; if (visible()) refresh();
  }
  async function rename(b) {
    const name = await ask({ title: "Version festhalten", text: "Unter diesem Namen bleibt sie erhalten. Leer lassen gibt sie wieder frei.", ok: "Festhalten", input: b.name || "", placeholder: "Zum Beispiel: Fassung für den Druck" });
    if (name === null || name === undefined || name === false) return;
    try { await setName(b, String(name).trim()); open = null; await refresh(); } catch (e) { toast(e.message); }
  }
  async function keep() {
    const id = await backupNow("festhalten");
    if (!id) { toast(saver.error || "Es gibt noch nichts festzuhalten"); return; }
    await rename({ id });
    saver.last = "";                                        // danach beginnt eine neue Version
  }
  async function offer(saved) {                             // nach dem Start: gibt es etwas Neueres als das, was hier offen ist?
    let top;
    try { top = (await fetchList(true))[0]; } catch (e) { return; }
    if (!top) return;
    const lost = !(saved.source || "").trim(), newer = saved.time && top.time > saved.time / 1000 + 5;
    if (!lost && !newer) return;
    const r = await load(top).catch(() => null);
    if (!r || r.source === getCode()) return;
    toast(`Es gibt eine Version von „${top.file || top.title}“ (${when(top.time)})`, 20000, { label: "Zurückholen", fn: () => restore(top) });
  }

  // ================================================================== Einhängen ins Studio
  function show(everything = false) { all = everything; open = null; if (typeof Areas !== "undefined") Areas.go("arbeiten"); UI.panel("versions"); refresh(); }
  function started(saved) {                                 // nach dem Laden, vor der ersten Änderung
    ready = true; offer(saved);
    $("verKeep").onclick = keep;
    $("verAll").onclick = () => { all = !all; open = null; refresh(); };
    new MutationObserver(() => { if (visible()) refresh(); }).observe($("panel-versions"), { attributeFilter: ["class"] });
    document.addEventListener("visibilitychange", () => { if (document.hidden && saver.timer) backupNow(); });
    setInterval(() => { if (visible() && !document.hidden) draw(); }, 30000);           // „vor 3 min“ bleibt richtig
    if (visible()) refresh();
  }
  function settings(box) {
    if (DESKTOP) box.append(Settings.row("Automatisch in die Datei speichern", "Hat das Werk schon eine Datei, landet jede Änderung nach ein paar Sekunden von selbst darin. Ausgeschaltet speicherst du mit Strg + S.",
      Settings.toggle(autosave(), (v) => { store("plotart-autosave", v); if (v) backupNow(); })));
    box.append(
      Settings.row("Versionen", "Auch ohne Datei wird jede Änderung nach ein paar Sekunden gesichert, höchstens eine Version pro Minute. Ältere werden ausgedünnt, nach 60 Tagen gelöscht. Festgehaltene bleiben.",
        Settings.button("Versionen ansehen", () => show(false))),
      Settings.row("Versionen aller Werke", "Hilft, wenn du ein Werk nie gespeichert hast und es wiederfinden willst.", Settings.button("Alle ansehen", () => show(true))),
      Settings.row("Code im Bild mitspeichern", "Ein gespeichertes PNG oder SVG enthält Code, Seed und Regler. Ziehst du es ins Studio, geht das Werk dort weiter.",
        Settings.toggle($("expRecipe").checked, (v) => { if ($("expRecipe").checked !== v) $("expRecipe").click(); })));
  }
  const commands = () => [
    { label: "Versionen dieses Werks", icon: "history", fn: () => show(false), words: "backup sicherung früher zurück rückgängig absturz wiederherstellen autosave" },
    { label: "Version festhalten", icon: "plus", fn: keep, words: "name merken sichern" },
    { label: "Versionen aller Werke", icon: "history", fn: () => show(true), words: "verloren wiederfinden backup sicherungen" },
  ];
  return { noteState, backupNow, ran, fresh, started, show, keep, settings, commands, diff, summary, get id() { return state.work; } };
})();
