/* Einrichtung und Python-Pakete (plotart/setup_check.py): was für welche Funktion gebraucht wird, was da ist, was fehlt.
   Beides sind Abschnitte der Einstellungen. Von überall: Setup.open("einrichtung", "java"), Setup.open("pakete", "scipy"). */
const Setup = window.Setup = (() => {
  const SEEN = "plotart-einrichtung-gesehen";
  const framed = () => typeof Settings !== "undefined";
  const wait = (ms) => new Promise(r => setTimeout(r, ms));
  const STATES = { ok: ["check", "bereit"], teil: ["triangle-alert", "unvollständig"], alt: ["triangle-alert", "zu alt"], fehlt: ["plus", "nicht da"], prüft: ["ellipsis", "wird geprüft"] };
  let data = null, cards = null, wanted = null, marked = null, setupBox = null, packBox = null, busy = false;

  const link = (url, text) => `<a class="btn small ghost" href="${esc(url)}" target="_blank" rel="noopener">${esc(text)}</a>`;
  const hint = (name, text) => ` data-hint="${esc(name)}: ${esc(text)}"`;

  // ================================================================== Einrichtung
  async function load() {
    data = await backend.call("setup_status", {});
    return data;
  }
  function row(r, buttons = "") {
    const [ic, word] = STATES[r.state] || STATES.fehlt;
    return `<li class="su-row ${r.state}"${r.key ? ` id="su-${r.key}"` : ""}${hint(r.name, r.use)}><span class="su-state" title="${word}">${icon(ic)}</span>` +
      `<div><b>${esc(r.name)}</b> <span class="su-word">${r.found ? esc(r.found.replace(r.name + " ", "")) : word}</span><p>${esc(r.use)}</p>${r.note ? `<p class="su-note">${esc(r.note)}</p>` : ""}</div>` +
      `<div class="su-acts">${buttons}</div></li>`;
  }
  function programRow(p) {
    let b = "";
    if (p.key === "r" && p.missing) b = `<button class="btn small" data-r>R-Pakete laden</button>`;
    else if (p.state === "fehlt" || p.state === "alt") b = (p.install ? `<button class="btn small" data-install="${p.key}">Installieren</button>` : "") + link(p.url, "Web-Seite");
    return row(p, b);
  }
  function summary() {
    const left = data.programs.filter(p => p.state !== "ok").length, bad = data.parts.filter(p => p.version === null);
    return (bad.length ? `Für alle Grundfunktionen fehlen noch: ${bad.map(p => p.name).join(", ")}.` : "Alles für das Zeichnen, Animieren und Exportieren ist da.") +
      (left ? ` ${left === 1 ? "Ein Zusatz ist" : left + " Zusätze sind"} nicht eingerichtet. Du brauchst sie nur für die Funktion, die dabeisteht.` : " Auch alle Zusätze sind eingerichtet.");
  }
  function draw() {
    if (!setupBox?.isConnected) return;
    if (!data) { setupBox.innerHTML = `<p class="su-lead">Der Computer wird geprüft …</p>`; return; }
    const missing = data.parts.filter(p => p.version === null);
    setupBox.innerHTML = `<p class="su-lead" role="status">${esc(summary())}</p>
      <h3>Zusätzliche Programme</h3><ul class="su-list">${data.programs.map(programRow).join("")}</ul>
      ${data.winget ? `<p class="su-small">„Installieren“ öffnet ein Fenster von Windows (winget), das die Datei vom Hersteller holt. Lizenz und Rückfragen bestätigst du dort.</p>` : ""}
      <h3>Grafikkarte</h3><ul class="su-list">${(cards || [{ name: "Shader und GPU-Partikel", use: "dauert ein paar Sekunden", state: "prüft" }]).map(c => row(c)).join("")}</ul>
      <details${missing.length ? " open" : ""}><summary>Python ${esc(data.python)} und die wichtigsten Pakete</summary><ul class="su-parts">${data.parts.map(p =>
        `<li class="${p.version === null ? "fehlt" : ""}"><b>${esc(p.name)}</b> ${p.version === null ? "fehlt" : esc(p.version)} <small>${esc(p.use)}</small></li>`).join("")}</ul>
        ${missing.length ? command(missing.map(p => p.name).join(" ")) : ""}</details>
      <p><button class="btn" data-again${hint("Nochmals prüfen", "sucht die Programme neu, etwa nachdem du selbst etwas installiert hast")}>${icon("rotate-ccw")}Nochmals prüfen</button></p>`;
    setupBox.querySelectorAll("[data-install]").forEach(b => { b.disabled = busy; b.onclick = () => install(b.dataset.install); });
    const r = setupBox.querySelector("[data-r]"); if (r) { r.disabled = busy; r.onclick = () => run("setup_r_packages", {}); }
    setupBox.querySelector("[data-again]").onclick = () => refresh(true);
    wireCommands(setupBox);
    show(setupBox);
  }
  function show(box) {                                         // Setup.open(…, "java") springt zur Zeile
    const fresh = wanted; if (wanted) { marked = wanted; wanted = null; }
    const el = marked && box.querySelector(`#su-${CSS.escape(marked)}`);
    if (el) { el.classList.add("found"); if (fresh) el.scrollIntoView({ block: "center" }); }
  }
  async function refresh(again) {
    if (again) { data = null; cards = null; }
    draw();
    try { await load(); } catch (e) { if (setupBox) setupBox.innerHTML = `<p class="su-note">${esc(e.message)}</p>`; return; }
    draw();
    if (!cards) { cards = (await backend.call("setup_graphics", {}).catch(e => ({ graphics: [{ name: "Grafikkarte", use: "", state: "fehlt", note: e.message }] }))).graphics; draw(); }
  }
  async function install(key) {
    const p = data.programs.find(x => x.key === key);
    if (await ask({ title: `${p.name} installieren?`, text: `Für: ${p.use}. Windows öffnet ein eigenes Fenster und lädt das Programm vom Hersteller. Dort bestätigst du die Lizenz und die Rückfrage von Windows.`, ok: "Installieren" }))
      await run("setup_install", { key });
  }
  async function run(cmd, body) {
    if (busy) return;
    busy = true; draw();
    try {
      let t = await backend.call(cmd, body);
      while (t.state === "running") { toast(t.text || "Wird vorbereitet …", 5000); await wait(700); t = await backend.call("setup_task", {}); }
      if (t.state !== "done") throw new Error(t.error || "Unbekannter Fehler");
      toast(t.text, 5000);
    } catch (e) { toast(e.message, 9000); } finally { busy = false; }
    await load().catch(() => {}); draw();
  }

  // ================================================================== Python-Pakete
  const command = (names) => `<div class="su-cmd"><code>pip install ${esc(names)}</code><button class="btn small" data-copy="pip install ${esc(names)}">${icon("copy")}Kopieren</button></div>`;
  function wireCommands(box) {
    box.querySelectorAll("[data-copy]").forEach(b => { b.onclick = () => navigator.clipboard.writeText(b.dataset.copy).then(() => toast("Kopiert. In PowerShell einfügen und Enter drücken."), () => toast("Kopieren nicht erlaubt")); });
  }
  const packRow = (p) => `<li class="su-row ${p.version ? "ok" : ""}"${hint(p.name, p.use || "Paket auf pypi.org")}><div><b>${esc(p.name)}</b> ${p.version ? `<span class="su-word">${esc(p.version)} ist da</span>` : ""}${p.use ? `<p>${esc(p.use)}</p>` : ""}</div>` +
    `<div class="su-acts">${p.version ? "" : `<button class="btn small" data-pack="${esc(p.name)}">Hinzufügen</button>`}</div></li>`;
  function wirePacks(box) { box.querySelectorAll("[data-pack]").forEach(b => { b.onclick = () => add(b.dataset.pack, b); }); }

  async function drawPacks() {
    const box = packBox;
    if (!box?.isConnected) return;
    let r;
    try { r = await backend.call("setup_packages", { source: getCode(), lang: state.lang }); } catch (e) { box.innerHTML = `<p class="su-note">${esc(e.message)}</p>`; return; }
    const before = box.querySelector("input")?.value || "", open = [...box.querySelectorAll("details[open]")].map(d => d.dataset.group);
    box.innerHTML = `<p class="su-lead">Pakete erweitern Python. In der Skizze holst du sie mit <code>import</code>. ${r.app ? "Sie bleiben auch nach Updates von plotart." : ""}</p>
      ${r.needed.length ? `<h3>Deine offene Skizze braucht</h3><ul class="su-list su-need">${r.needed.map(n => packRow({ name: n.name, use: n.known ? `für „import ${n.module}“` :
        `für „import ${n.module}“. Diesen Namen kennt plotart nicht. Prüf zuerst, ob er stimmt.` })).join("")}</ul>` : ""}
      <label class="su-search">${icon("search")}<input type="search" placeholder="Paket suchen: Name oder Zweck, z. B. Karte" aria-label="Paket suchen" autocomplete="off" spellcheck="false"${hint("Paketsuche", "sucht in den Vorschlägen und in den 15 000 beliebtesten Paketen von pypi.org")}></label>
      <div data-hits hidden></div>
      <div data-groups><h3>Vorschläge</h3>${r.groups.map((g, i) => `<details data-group="${esc(g.title)}"${open.includes(g.title) || !open.length && !i ? " open" : ""}><summary>${esc(g.title)}</summary><ul class="su-list">${g.items.map(packRow).join("")}</ul></details>`).join("")}
      ${r.own.length ? `<details data-group="eigene"${open.includes("eigene") ? " open" : ""}><summary>Von dir hinzugefügt, samt Zubehör (${r.own.length})</summary><ul class="su-parts">${r.own.map(p => `<li><b>${esc(p.name)}</b> ${esc(p.version)}</li>`).join("")}</ul></details>` : ""}</div>`;
    wirePacks(box);
    const field = box.querySelector("input"); let timer = null;
    field.oninput = () => { clearTimeout(timer); timer = setTimeout(() => find(field.value), 180); };
    field.onkeydown = (e) => { e.stopPropagation(); if (e.key === "Enter" && field.value.trim()) add(field.value.trim()); };
    if (wanted) { field.value = wanted; wanted = null; find(field.value); field.focus(); }
    else if (before) { field.value = before; find(before); }
  }
  async function find(q) {
    const box = packBox, hits = box.querySelector("[data-hits]"), groups = box.querySelector("[data-groups]");
    q = q.trim();
    hits.hidden = q.length < 2; groups.hidden = q.length >= 2;
    if (q.length < 2) return;
    const r = await backend.call("setup_search", { query: q }).catch(e => { toast(e.message); return { items: [] }; });
    if (box.querySelector("input").value.trim() !== q) return;                      // inzwischen weitergetippt
    const own = !r.exact && /^[A-Za-z0-9][\w.-]*$/.test(q);
    hits.innerHTML = `<ul class="su-list">${r.items.map(packRow).join("")}</ul>` +
      (own ? `<p class="su-small">${r.items.length ? "Nicht dabei?" : "Kein bekanntes Paket gefunden."} <button class="btn small ghost" data-pack="${esc(q)}">„${esc(q)}“ auf pypi.org nachschlagen</button></p>` : r.items.length ? "" : `<p class="su-small">Nichts gefunden. Versuch es mit dem englischen Namen.</p>`);
    wirePacks(hits);
  }
  // nachschlagen, erklären, laden, ausprobieren
  async function add(name, button) {
    if (busy) { toast("Es läuft gerade schon ein Download"); return; }
    busy = true; if (button) button.disabled = true;
    try {
      const p = await backend.call("setup_package", { name });
      if (p.installed) { toast(`„${p.name}“ ${p.installed} ist schon da`, 4000); return; }
      const facts = [p.summary.replace(/([^.!?])$/, "$1."), `Version ${p.version}` + (p.bytes ? `, ${fmtBytes(p.bytes)} und eventuell Zubehör` : "") + (p.license ? `, Lizenz: ${p.license}` : "") + "."];
      if (!p.fits) facts.push("Die neueste Fassung gibt es nicht fertig für dieses Python. plotart sucht dann eine ältere, das kann scheitern.");
      if (!p.popular) facts.push("Achtung: Dieses Paket ist wenig verbreitet. Pakete führen Code auf deinem Computer aus, prüf den Namen genau.");
      if (!Desktop.app()) { await ask({ title: p.name, text: facts.join(" ") + ` In PowerShell eingeben: pip install ${p.name}`, ok: "Kopieren" }) && await navigator.clipboard.writeText(`pip install ${p.name}`); return; }
      if (!await ask({ title: `„${p.name}“ hinzufügen?`, text: facts.join(" "), ok: "Hinzufügen" })) return;
      const t = await Desktop.follow("desktop_package_add", { name: p.name }, (t) => t.text || `„${p.name}“ wird gesucht …`);
      if (!t) return;
      await backend.call("desktop_packages_reload", {});
      if (t.problem) toast(`„${p.name}“ ist geladen, lässt sich aber nicht verwenden: ${t.problem}`, 12000);
      else toast(t.modules?.length ? `„${p.name}“ ist bereit. In der Skizze: import ${t.modules[0]}` : `„${p.name}“ ist bereit`, 6000);
      if (state.lang === "python") run_();
    } catch (e) { toast(e.message, 8000); } finally { busy = false; if (button) button.disabled = false; drawPacks(); }
  }
  const run_ = () => window.run ? window.run(0) : null;

  // ================================================================== öffnen, einhängen, erster Start
  const buildSetup = (el) => { el.classList.add("su"); setupBox = el; refresh(false); };
  const buildPacks = (el) => { el.classList.add("su"); packBox = el; drawPacks(); };
  const SECTIONS = { einrichtung: ["Einrichtung", buildSetup], pakete: ["Python-Pakete", buildPacks] };
  function open(id = "einrichtung", key = null) {
    if (typeof DESKTOP !== "undefined" && !DESKTOP) return;
    wanted = key; marked = null;
    if (framed()) { Settings.open(id); if (wanted) id === "pakete" ? drawPacks() : draw(); return; }
    const [title, build] = SECTIONS[id], d = document.createElement("dialog");
    d.className = "su-dialog";
    d.innerHTML = `<header><h2>${title}</h2><button class="btn icon ghost" aria-label="Schließen">${icon("x")}</button></header><div></div>`;
    d.querySelector("button").onclick = () => d.close();
    d.addEventListener("keydown", (e) => e.stopPropagation());
    d.onclose = () => d.remove();
    document.body.appendChild(d); d.showModal(); build(d.querySelector("div"));
  }
  async function start() {
    if (framed()) {
      Settings.add({ id: "einrichtung", label: "Einrichtung", icon: "check", order: 20, text: "Was plotart für welche Funktion braucht und was davon da ist", build: buildSetup });
      Settings.add({ id: "pakete", label: "Python-Pakete", icon: "package", order: 30, text: "Zusätzliche Bibliotheken für deine Skizzen", build: buildPacks });
    }
    if (localStorage.getItem(SEEN)) return;
    try { await load(); } catch (e) { return; }
    const box = document.querySelector("#startSetup"), done = () => { localStorage.setItem(SEEN, "1"); if (box) box.hidden = true; };
    if (box) {
      box.innerHTML = `<div class="su-start"><div><b>Dein Computer ist geprüft</b><p>${esc(summary())}</p></div><div class="su-acts"><button class="btn primary">Ansehen</button><button class="btn ghost">Später</button></div></div>`;
      const [yes, later] = box.querySelectorAll("button");
      yes.onclick = () => { done(); open(); }; later.onclick = done; box.hidden = false;
    }
  }
  const commands = () => [{ label: "Einrichtung prüfen", icon: "check", fn: () => open(), words: "installieren java r blender grafikkarte treiber fehlt download programme" },
    { label: "Python-Pakete hinzufügen", icon: "package", fn: () => open("pakete"), words: "pip bibliothek import modul pypi" }];
  return { open, start, commands };
})();
