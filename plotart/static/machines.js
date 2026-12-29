/* plotart Studio – Geräte und Dateien: Plotter und Laser ansteuern, Laser-/Schneide-SVG, STL, Einbetten.
   Nichts bewegt sich ohne ausdrückliche Bestätigung: plot_prepare liefert Kennung und Bestätigungswort,
   erst der Dialog danach ruft plot_start auf. Stoppen geht immer, auch bei geschlossenem Fenster. */
const Machines = (() => {
  const num = (id) => { const v = parseFloat($(id).value); return Number.isFinite(v) ? v : null; };
  const zip = (b64, type) => new Blob([Uint8Array.from(atob(b64), c => c.charCodeAt(0))], { type });
  const failed = (r) => { if (r.sketch_error) throw new Error(`Fehler in der Skizze: ${r.sketch_error.message || r.sketch_error}`); return r; };

  // ---------------------------------------------------------------- Dateien
  /** Knopf sperren, Ergebnis oder Fehler darunter anzeigen. */
  function saving(button, message, work) {
    $(button).onclick = async () => {
      const out = $(message);
      $(button).disabled = true; out.className = "vidmsg"; out.textContent = "rechnet …";
      try { out.textContent = await work(); }
      catch (e) { out.className = "vidmsg err"; out.textContent = e.message; }
      $(button).disabled = false;
    };
  }
  $("cutKind").onchange = () => { const foil = $("cutKind").value === "cutter"; $("cutFoil").hidden = !foil; $("cutLaser").hidden = $("laserOpen").hidden = foil; };
  saving("cutSave", "cutMsg", async () => {
    const cutter = $("cutKind").value === "cutter";
    const options = cutter ? { mirror: $("cutMirror").checked } : { cut_all: $("cutAll").checked, kerf: num("cutKerf") || 0 };
    const r = failed(await backend.call("sketch_laser", { ...sketchPayload(), cutter, options, title: fileStem() }));
    await deliver(new Blob([r.svg], { type: "image/svg+xml" }), fileName("svg").replace(/\.svg$/, cutter ? "_schneideplotter.svg" : "_laser.svg"));
    return cutter ? `Gespeichert: ${r.stats.colors.length} Farben, ${r.stats.paths} Konturen`
      : `Gespeichert: ${r.stats.areas} Flächen gravieren, ${fmtNum(r.stats.mark_mm / 1000)} m ritzen, ${fmtNum(r.stats.cut_mm / 1000)} m schneiden`;
  });
  $("stlKind").onchange = () => { const mesh = $("stlKind").value === "mesh"; $("stlRelief").hidden = mesh; $("stlSizeLabel").textContent = mesh ? "Längste Seite (mm)" : "Breite (mm)"; };
  saving("stlSave", "stlMsg", async () => {
    const kind = $("stlKind").value, relief = kind !== "mesh", size = num("stlSize") || 100;
    const options = relief ? { width_mm: size, height_mm: num("stlHeight") || 3, base_mm: num("stlBase") || 1, invert: kind === "litho" } : { size_mm: size };
    const r = failed(await backend.call("sketch_stl", { ...sketchPayload(), relief, options }));
    await deliver(zip(r.stl_base64, "model/stl"), fileName("stl"));
    return `Gespeichert: ${r.info.size.map(v => fmtNum(v)).join(" × ")} mm, ${r.info.triangles.toLocaleString("de-AT")} Dreiecke. ${(r.info.warnings || []).join(" ")}`;
  });
  const embed = (react) => async () => {
    const params = { ...paramsWithKeys() }; delete params.__keys__; delete params.__input__;
    const r = failed(await backend.call("embed_package", { source: getCode(), seed: state.seed, params, react }));
    await deliver(zip(r.zip_base64, "application/zip"), r.name + ".zip");
    return react ? "Gespeichert. Entpacken, dann im Ordner npm install und npm run dev ausführen." : "Gespeichert. Entpacken und einbetten.html öffnen.";
  };
  saving("embedZip", "embedMsg", embed(false));
  saving("embedReact", "embedMsg", embed(true));

  // ---------------------------------------------------------------- Zeichnen und Lasern: Einstellungen
  const OPS = [["gravieren", "Gravieren"], ["ritzen", "Ritzen"], ["schneiden", "Schneiden"]];
  const FIELDS = [["width", "Breite (mm)"], ["height", "Höhe (mm)"], ["draw_speed", "Tempo (mm/s)"], ["travel_speed", "Leerfahrt (mm/s)"], ["pen_up", "Stift oben"], ["pen_down", "Stift unten"]];
  const STATES = { bereit: "Bereit", verbinden: "Verbindet …", "läuft": "Arbeitet", pausiert: "Pause", stiftwechsel: "Stift wechseln",
    heimfahrt: "Fährt zurück", fertig: "Fertig", gestoppt: "Gestoppt", fehler: "Fehler" };
  const ENDED = ["fertig", "gestoppt", "fehler"];
  let info = null, tool = "stift", gen = 0, timer = null, pens = [], off = new Set(), ready = false, job = null, poll = null;
  let saved = {};                                  // { last: {stift, laser}, port, changes: {gerät: {...}}, laser: {...} }
  try { saved = JSON.parse(localStorage.getItem("plotart-geraete")) || {}; } catch (e) {}
  const store = () => { try { localStorage.setItem("plotart-geraete", JSON.stringify(saved)); } catch (e) {} };
  const machine = () => info.machines.find(m => m.key === $("plotDevice").value);

  $("laserGrid").innerHTML = "<small></small><small>Leistung %</small><small>Tempo mm/s</small><small>Durch&shy;gänge</small>" +
    OPS.map(([k, t]) => `<span>${t}</span>` + [["power", 0, 100, "Leistung in Prozent"], ["speed", 0.1, 500, "Tempo in mm/s"], ["passes", 1, 50, "Durchgänge"]]
      .map(([p, lo, hi, l]) => `<input type="number" data-op="${k}" data-key="${p}" min="${lo}" max="${hi}" aria-label="${t}: ${l}">`).join("")).join("");
  $("machineFields").innerHTML = '<div class="row2">' + FIELDS.map(([k, t]) =>
    `<div class="field" data-field="${k}"><label for="m_${k}"><span>${t}</span></label><input type="number" id="m_${k}" step="any"></div>`).join("") +
    '</div><p class="empty">Leere Felder nehmen den Startwert. Er ist nicht an echten Geräten geprüft; Tempo und Stifthöhe bitte vorsichtig einstellen.</p>';

  function options() {
    const o = { device: $("plotDevice").value, machine: saved.changes?.[$("plotDevice").value] || {}, offset: [num("plotX") || 0, num("plotY") || 0],
      rotate: { "": null, 1: true, 0: false }[$("plotRotate").value] };
    if (tool === "stift") {
      o.pens = { pen_width: num("plotPenWidth"), fill: $("plotFill").value || null, fill_spacing: num("plotSpacing"), text_font: $("plotFont").value || null,
        hidden_lines: $("plotHidden").checked, pens: num("plotMaxPens"), pen_set: $("plotSet").value || null, set_colors: $("plotSetColors").checked };
      Object.assign(o, { light_first: $("plotLight").checked, marks: $("plotMarks").checked, repeat: num("plotRepeat") ?? 1, first_line: num("plotFrom") ?? 1 });
      if (off.size) o.only = pens.map(p => p.n).filter(n => !off.has(n));
    } else {
      o.laser = { cut_all: $("laserCutAll").checked };
      for (const i of $("laserGrid").querySelectorAll("input")) if (i.value !== "") (o.laser[i.dataset.op] ||= {})[i.dataset.key] = parseFloat(i.value);
    }
    return o;
  }
  function showDevice() {
    const m = machine(), own = saved.changes?.[m.key] || {};
    for (const [k] of FIELDS) { const i = $("m_" + k); i.placeholder = m[k]; i.value = own[k] ?? ""; i.closest(".field").hidden = tool === "laser" && k.startsWith("pen_"); }
    $("plotYLabel").textContent = m.origin === "unten" ? "Abstand unten (mm)" : "Abstand oben (mm)";
    (saved.last ||= {})[tool] = m.key; store();
  }
  function showSet(width = false) {                // width: auch die Stiftbreite aus dem Set übernehmen
    const set = info.pen_sets.find(p => p.key === $("plotSet").value);
    $("plotSetRow").hidden = !set; $("plotSetHelp").textContent = set ? set.hint : "";
    if (!set) $("plotSetColors").checked = false;
    else if (width) $("plotPenWidth").value = set.width;
  }
  async function findPorts() {
    const sel = $("plotPort"), keep = sel.value || saved.port;
    sel.innerHTML = '<option value="simulation">Probelauf ohne Gerät</option>'; $("plotPortHelp").textContent = "";
    try {
      const { ports } = await backend.call("plot_ports", {});
      for (const p of ports) sel.add(new Option(`${p.port} (${p.name})`, p.port));
      if (!ports.length) $("plotPortHelp").textContent = "Kein Gerät gefunden. Eingeschaltet und per USB angesteckt?";
      if (ports.some(p => p.port === keep)) sel.value = keep;
    } catch (e) { $("plotPortHelp").textContent = e.message; }
  }
  function note(text, err = false) { $("plotNote").textContent = text; $("plotNote").classList.toggle("err", err); }
  function setReady(on) { ready = on; $("plotStart").disabled = $("plotFrame").disabled = !on; $("plotGcode").disabled = !on || machine().protocol === "ebb"; }

  // ---------------------------------------------------------------- Simulation
  const THEME = ["--bg:--stage", "--panel:--panel", "--ink:--ink", "--soft:--muted", "--line:--line", "--mark:--mark"].map(p => p.split(":"));
  function playerPage(html) {                      // Farben des Studios; die Angaben rechts zeigt das Studio selbst
    const css = getComputedStyle(document.documentElement), dark = document.documentElement.dataset.theme === "dark";
    const vars = THEME.map(([to, from]) => `${to}:${css.getPropertyValue(from)}`).join(";");
    return html.replace("</head>", `<style>:root{color-scheme:${dark ? "dark" : "light"}!important}body{${vars};grid-template-columns:1fr!important;font:13.5px system-ui,sans-serif!important}aside{display:none}footer{grid-column:1!important}</style></head>`)
      .replace("</body>", "<script>t = end; show();<\/script></body>");          // zuerst das fertige Blatt, Abspielen beginnt von vorn
  }
  function changed() { setReady(false); clearTimeout(timer); timer = setTimeout(simulate, 350); }
  async function simulate() {
    const mine = ++gen, o = options();
    $("plotSim").classList.add("old"); note("rechnet …");
    try {
      if (o.only && !o.only.length) throw new Error("Mindestens ein Stift muss ausgewählt sein");
      const r = failed(await backend.call("sketch_plot", { ...sketchPayload(), options: o, format: "html", title: fileStem() }));
      if (mine !== gen) return;
      $("plotSim").srcdoc = playerPage(r.html); $("plotSim").classList.remove("old"); note("");
      if (!o.only) pens = r.summary.layers.map(l => ({ ...l, n: l.number }));
      showSummary(r.summary); setReady(true);
    } catch (e) { if (mine === gen) { note(e.message, true); if (!off.size) $("plotInfo").innerHTML = ""; } }
  }
  function showSummary(s) {
    const laser = s.tool === "laser", list = laser ? s.layers : pens;
    $("plotInfo").innerHTML = list.map((l) => `<label class="pen">${laser ? "<span></span>" : `<input type="checkbox" data-n="${l.n}" ${off.has(l.n) ? "" : "checked"}>`}` +
      `<i style="background:${esc(l.color)}"></i><span>${esc(l.name)}</span><span>${esc(l.time)}</span></label>`).join("") +
      `<div class="sum"><span>${fmtNum(s.width)} × ${fmtNum(s.height)} mm${s.rotated ? ", gedreht" : ""}</span><span>ca. ${esc(s.time)}</span></div>` +
      s.warnings.map(w => `<p class="warn">${esc(w)}</p>`).join("");
  }
  $("plotInfo").onchange = (e) => { const n = +e.target.dataset.n; if (e.target.checked) off.delete(n); else off.add(n); changed(); };
  $("plotForm").onsubmit = (e) => e.preventDefault();
  $("plotForm").oninput = (e) => {
    const id = e.target.id;
    if (id === "plotPort") { saved.port = $("plotPort").value; store(); return; }
    if (id.startsWith("m_")) {
      const own = ((saved.changes ||= {})[$("plotDevice").value] ||= {}), v = num(id);
      if (v === null) delete own[id.slice(2)]; else own[id.slice(2)] = v;
      store();
    } else if (id === "plotDevice") showDevice();
    else if (e.target.closest("#plotPens")) {
      if (id === "plotSet") showSet(true);
      if (!["plotLight", "plotMarks", "plotRepeat", "plotFrom"].includes(id)) off.clear();         // andere Einstellungen ergeben andere Stifte
    }
    if (e.target.dataset.op) { saved.laser = Object.fromEntries([...$("laserGrid").querySelectorAll("input")].map(i => [`${i.dataset.op}.${i.dataset.key}`, i.value])); store(); }
    changed();
  };
  $("plotPorts").onclick = findPorts;
  $("plotGcode").onclick = async () => {
    try {
      const r = failed(await backend.call("sketch_plot", { ...sketchPayload(), options: options(), format: "gcode", title: fileStem() }));
      deliver(new Blob([r.gcode], { type: "text/plain" }), fileName("gcode"));
    } catch (e) { toast(e.message); }
  };

  async function open(kind = "stift") {
    if (job && !ENDED.includes(job.state)) kind = job.tool || tool;          // läuft gerade: nur den Lauf zeigen
    try { info ||= await backend.call("plot_options", {}); } catch (e) { toast(e.message); return; }
    if ($("plotFill").options.length === 1) {
      for (const [k, t] of Object.entries(info.fills)) $("plotFill").add(new Option(k[0].toUpperCase() + k.slice(1), k));
      for (const p of info.pen_sets) $("plotSet").add(new Option(p.title, p.key));
      for (const f of info.fonts) $("plotFont").add(new Option(f, f));
      for (const i of $("laserGrid").querySelectorAll("input")) i.value = saved.laser?.[`${i.dataset.op}.${i.dataset.key}`] ?? "";
    }
    tool = kind; off.clear(); $("plotFrom").value = 1;
    const list = info.machines.filter(m => m.tool === tool);
    $("plotDevice").innerHTML = list.map(m => `<option value="${m.key}">${esc(m.title)}</option>`).join("");
    if (list.some(m => m.key === saved.last?.[tool])) $("plotDevice").value = saved.last[tool];
    $("plotTitle").textContent = tool === "laser" ? "Lasern" : "Zeichnen";
    $("plotStart").textContent = tool === "laser" ? "Lasern …" : "Zeichnen …";
    $("plotPens").hidden = tool === "laser"; $("plotLaser").hidden = tool !== "laser";
    if (tool === "stift") { showSet(); if (!$("plotSet").value) $("plotPenWidth").value = $("penWidth").value; $("plotHidden").checked = $("hiddenLines").checked; }
    showDevice(); $("plotOverlay").classList.add("on"); showRun();
    if (DESKTOP) findPorts();
    simulate();
  }
  function close() {
    if (!$("plotOverlay").classList.contains("on")) return;
    $("plotOverlay").classList.remove("on"); gen++; clearTimeout(timer); $("plotSim").srcdoc = "";
    showRun();
  }
  $("plotOpen").onclick = () => open("stift");
  $("laserOpen").onclick = () => { $("laserCutAll").checked = $("cutAll").checked; open("laser"); };
  $("plotClose").onclick = close;

  // ---------------------------------------------------------------- Lauf
  async function start(mode) {
    if (!ready) return;
    const port = $("plotPort").value, m = machine(), trial = port === "simulation";
    let r;
    setReady(false);
    try { r = failed(await backend.call("plot_prepare", { ...sketchPayload(), options: options(), port, mode, title: fileStem() })); }
    catch (e) { toast(e.message, 5000); return; }
    finally { setReady(true); }
    const corner = m.origin === "unten" ? "vorne links" : "hinten links";
    const what = mode === "rahmen" ? "Umriss abfahren" : tool === "laser" ? "Laser starten" : "Zeichnen starten";
    const text = trial ? "Probelauf ohne Gerät: Es bewegt sich nichts."
      : `${m.title} an ${port}. Motoren stromlos, Kopf von Hand an den Nullpunkt (${corner}) geschoben, ` +
        (tool === "laser" ? "Material eingelegt? " : `${r.summary.layers[0].name} eingesetzt? `) +
        (mode === "rahmen" ? (tool === "laser" ? "Der Laser bleibt aus." : "Der Stift bleibt oben.") : `Dauer ca. ${r.summary.time}.`) +
        (r.confirm === "laser" ? " Schutzbrille auf, Absaugung an, Gerät nie allein lassen." : "");
    const yes = await ask({ title: what + "?", text: text + (r.confirm === "laser" ? " Zum Starten „laser“ eintippen." : ""), ok: what, word: r.confirm === "laser" ? "laser" : "" });
    if (!yes) { backend.call("plot_stop", {}).catch(() => {}); return; }         // der vorbereitete Auftrag verfällt
    try { job = { ...await backend.call("plot_start", { id: r.id, confirm: r.confirm }), tool, trial }; showRun(); watch(); }
    catch (e) { toast(e.message, 5000); }
  }
  $("plotStart").onclick = () => start("alles");
  $("plotFrame").onclick = () => start("rahmen");

  function watch() {
    clearTimeout(poll);
    poll = setTimeout(async () => {
      try { const s = await backend.call("plot_status", {}); if (s.state !== "leer") job = { ...job, ...s, lost: false }; else job = null; }
      catch (e) { job = { ...job, lost: true }; }
      showRun();
      if (job && !ENDED.includes(job.state)) watch();
    }, 400);
  }
  function showRun() {
    const s = job, active = !!s && !ENDED.includes(s.state), on = $("plotOverlay").classList.contains("on");
    $("plotRun").hidden = !s; $("runStop").hidden = !active;
    $("plotForm").classList.toggle("off", !!s); $("plotActs").hidden = !!s; $("plotInfo").hidden = !!s;
    $("plotPill").hidden = !active || on;
    if (!s) return;
    const pct = Math.round(s.progress * 100), title = (STATES[s.state] || s.state) + (s.trial ? " (Probelauf)" : "");
    $("runState").textContent = title;
    $("runBar").style.width = pct + "%";
    $("runMsg").className = "vidmsg" + (s.state === "fehler" || s.lost ? " err" : "");
    $("runMsg").textContent = s.lost ? "Keine Verbindung zu plotart. Im Zweifel das Gerät am Schalter ausschalten!"
      : s.message || (s.state === "läuft" ? `${s.layer_name}: ${pct} %, noch ca. ${s.time_left}` : "");
    $("runPause").hidden = s.state !== "läuft";
    $("runResume").hidden = !["pausiert", "stiftwechsel"].includes(s.state);
    $("runResume").textContent = s.state === "stiftwechsel" ? "Stift ist eingesetzt, weiter" : "Weiter";
    $("runHome").hidden = s.state !== "gestoppt" || !s.position || s.homed;
    $("runDone").hidden = active;
    $("runAgain").hidden = !["gestoppt", "fehler"].includes(s.state) || s.tool !== "stift" || s.mode !== "alles" || !s.position;
    $("pillOpen").textContent = `${title} · ${pct} %`;
  }
  async function control(cmd) {
    if (cmd === "plot_home") { job.state = "heimfahrt"; job.message = ""; showRun(); watch(); }     // dauert; währenddessen weiter abfragen
    try { const s = await backend.call(cmd, { id: job?.id }); job = { ...job, ...s, homed: cmd === "plot_home" }; }
    catch (e) { toast(cmd === "plot_stop" ? `Stopp kam nicht an: ${e.message} Bitte das Gerät am Schalter ausschalten!` : e.message, 8000); }
    showRun(); watch();
  }
  $("runPause").onclick = () => control("plot_pause");
  $("runResume").onclick = () => control("plot_resume");
  $("runHome").onclick = () => control("plot_home");
  $("runStop").onclick = $("pillStop").onclick = () => control("plot_stop");
  $("runDone").onclick = () => { job = null; showRun(); };
  $("runAgain").onclick = () => {                  // fertige Stifte abwählen, beim angefangenen ab der letzten Linie weiter
    const at = pens.findIndex(p => p.n === job.pen);
    pens.slice(0, Math.max(0, at)).forEach(p => off.add(p.n));
    $("plotFrom").value = job.line; job = null; showRun(); changed();
    toast("Blatt liegen lassen, Motoren stromlos schalten und den Kopf wieder genau an den Nullpunkt schieben.", 7000);
  };
  $("pillOpen").onclick = () => open(job?.tool || "stift");
  if (DESKTOP) backend.call("plot_status", {}).then((s) => {         // Seite neu geladen, während ein Gerät arbeitet
    if (s.state && !["leer", "bereit"].includes(s.state) && !ENDED.includes(s.state)) { job = { ...s, tool: s.machine?.includes("laser") ? "laser" : "stift" }; showRun(); watch(); }
  }).catch(() => {});

  return { open, close };
})();
