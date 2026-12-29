/* plotart Studio – Bereich „Plotter“: vom Werk zum gezeichneten Blatt, auch für Laser.
   Aufbau: Kopf · maßstabsgetreue Vorschau · Schritte Werk, Blatt, Stifte, Linien, Gerät, Prüfen · Fuß mit Dauer und Start.
   Gerechnet wird in Python (plotart/machines/setup.py), hier stehen nur die Einstellungen.
   Nichts bewegt sich ohne ausdrückliche Bestätigung: plot_prepare liefert Kennung und Bestätigungswort, erst der Dialog
   danach ruft plot_start auf. Stoppen geht immer, auch wenn ein anderer Bereich offen ist (Knopf unten im Bild). */
const Plotter = (() => {
  const root = $("areaPlotter"), at = (id) => document.getElementById(id);
  const failed = (r) => { if (r.sketch_error) throw new Error(`Fehler in der Skizze: ${r.sketch_error.message || r.sketch_error}`); return r; };
  const ic = (name) => `<svg class="ic"><use href="icons.svg#${name}"/></svg>`;
  const comma = (v, digits = 1) => Number(v).toLocaleString("de-AT", { maximumFractionDigits: digits });
  const read = (key, fallback) => { try { return JSON.parse(localStorage.getItem(key)) || fallback; } catch (e) { return fallback; } };
  const write = (key, value) => { try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) {} };

  // ---------------------------------------------------------------- Einstellungen
  // id → [Schritt, Beschriftung, Art, Standard, Erklärung, Extras]. Art: number, select, check
  const FIELDS = {
    paper: ["blatt", "Papier", "select", "auto", "Papier: das Blatt, das am Gerät liegt. „Automatisch“ lässt Werken in Millimetern ihre Größe und bringt alle anderen auf A4."],
    paperW: ["blatt", "Breite (mm)", "number", 210, "Breite: gemessen am echten Blatt.", { min: 10, max: 5000, half: 1, when: (v) => v.paper === "eigen" }],
    paperH: ["blatt", "Höhe (mm)", "number", 297, "Höhe: gemessen am echten Blatt.", { min: 10, max: 5000, half: 1, when: (v) => v.paper === "eigen" }],
    landscape: ["blatt", "Ausrichtung", "select", "", "Ausrichtung: Hoch- oder Querformat des Blatts.", { options: [["", "Wie das Werk"], ["hoch", "Hochformat"], ["quer", "Querformat"]], when: (v) => !["auto", "werk", "eigen"].includes(v.paper) }],
    margin: ["blatt", "Rand (mm)", "number", 15, "Rand: So weit bleibt der Stift vom Blattrand weg. Dort ist Platz für Klebeband oder Klemmen.", { min: 0, max: 500, half: 1 }],
    percent: ["blatt", "Größe (%)", "number", 100, "Größe: 100 % füllt den Zeichenbereich oder behält die Originalgröße.", { min: 1, max: 1000, half: 1 }],
    fit: ["blatt", "Einpassen", "select", "blatt", "Einpassen: wie das Werk in den Zeichenbereich kommt."],
    shiftX: ["blatt", "Nach rechts (mm)", "number", 0, "Verschieben: rückt die Zeichnung auf dem Blatt nach rechts, negative Werte nach links.", { half: 1 }],
    shiftY: ["blatt", "Nach unten (mm)", "number", 0, "Verschieben: rückt die Zeichnung auf dem Blatt nach unten, negative Werte nach oben.", { half: 1 }],

    penSet: ["stifte", "Stift", "select", "", "Stift: übernimmt die Breite und kennt ungefähr die Farben."],
    setColors: ["stifte", "Nur Farben aus diesem Set", "check", false, "Farben aus dem Set: Jede Farbe des Werks bekommt den ähnlichsten Stift.", { when: (v) => v.penSet }],
    penWidth: ["stifte", "Stiftbreite (mm)", "number", 0.45, "Stiftbreite: bestimmt die Vorschau, die Dichte von Füllungen und die Prüfungen.", { min: 0.05, max: 10, step: 0.05, half: 1 }],
    maxPens: ["stifte", "Höchstens Stifte", "number", "", "Höchstens Stifte: Ähnliche Farben teilen sich einen Stift.", { min: 1, max: 50, half: 1, placeholder: "alle" }],
    passes: ["stifte", "Durchgänge", "select", "farbe", "Durchgänge: wonach die Zeichnung auf Stifte aufgeteilt wird.", { options: [["farbe", "Ein Stift je Farbe"], ["ebene", "Nach Ebenen und Farben"], ["werk", "Farben genau wie im Werk übereinander"]] }],
    light: ["stifte", "Helle Stifte zuerst", "check", false, "Helle zuerst: So nimmt keine helle Spitze dunkle Tinte auf."],
    marks: ["stifte", "Passkreuze in den Ecken", "check", false, "Passkreuze: Jeder Stift zeichnet Kreuze in die Ecken. Liegen sie übereinander, sitzt er richtig."],
    repeat: ["stifte", "Durchgänge je Linie", "number", 1, "Durchgänge je Linie: hin und zurück, deckt bei Gelstiften besser.", { min: 1, max: 5 }],

    fill: ["linien", "Flächen füllen", "select", "", "Flächen füllen: Ein Stift kennt nur Linien, Flächen entstehen durch Schraffur."],
    fillSpacing: ["linien", "Abstand (mm)", "number", "", "Abstand der Fülllinien. Leer: dunkle Farben dichter, helle lockerer.", { min: 0.1, max: 50, step: 0.1, half: 1, placeholder: "nach Farbe", when: (v) => v.fill }],
    fillAngle: ["linien", "Winkel (°)", "number", 45, "Winkel der Fülllinien.", { min: -180, max: 180, half: 1, when: (v) => v.fill }],
    font: ["linien", "Text in Einstrich-Schrift", "select", "", "Einstrich-Schrift: Buchstaben aus einfachen Linien. Normale Schriften bestehen aus Flächen."],
    hidden: ["linien", "Verdeckte Linien entfernen", "check", false, "Verdeckte Linien: zeichnet nicht, was hinter einer deckenden Fläche liegt, etwa bei 3D."],
    order: ["linien", "Reihenfolge", "select", "kurz", "Reihenfolge der Linien eines Stifts.", { options: [["kurz", "Kürzeste Wege, verbindet berührende Linien"], ["werk", "Genau wie im Werk"]] }],
    doubles: ["linien", "Doppelte Linien", "select", "linien", "Doppelte Linien: Was schon am Papier ist, muss der Stift nicht noch einmal zeichnen.", { options: [["linien", "Gleiche Linien nur einmal"], ["kanten", "Auch gemeinsame Kanten nur einmal"], ["behalten", "Alle zeichnen"]] }],
    simplify: ["linien", "Vereinfachen (mm)", "number", 0.02, "Vereinfachen: So weit darf eine Linie höchstens vom Original abweichen. 0,02 mm sieht man nicht.", { min: 0, max: 2, step: 0.01 }],

    rotate: ["geraet", "Blatt am Gerät drehen", "select", "", "Drehen: legt das Blatt um 90° gedreht auf das Gerät.", { options: [["", "Nur wenn es sonst nicht passt"], ["1", "Um 90°"], ["0", "Nie"]] }],
    offX: ["geraet", "Blatt von links (mm)", "number", 0, "Lage: Abstand des Blatts vom Nullpunkt des Geräts.", { half: 1 }],
    offY: ["geraet", "Blatt von oben (mm)", "number", 0, "Lage: Abstand des Blatts vom Nullpunkt des Geräts.", { half: 1 }],
  };
  const LASER_HIDES = ["stifte", "linien"];
  const MACHINE = [["width", "Breite (mm)"], ["height", "Höhe (mm)"], ["draw_speed", "Tempo (mm/s)"], ["travel_speed", "Leerfahrt (mm/s)"], ["accel", "Beschleunigung (mm/s²)"],
    ["pen_time", "Heben und Senken (s)"], ["pen_up", "Stift oben"], ["pen_down", "Stift unten"]];
  const OPS = [["gravieren", "Gravieren"], ["ritzen", "Ritzen"], ["schneiden", "Schneiden"]];
  const STEPS = [["werk", "Werk", "image", "Werk: was gezeichnet wird – deine Skizze, eine SVG-Datei oder ein Testblatt."],
    ["blatt", "Blatt", "file", "Blatt: Papierformat, Rand und Größe der Zeichnung."],
    ["stifte", "Stifte", "pen-tool", "Stifte: welche Farbe womit und in welcher Reihenfolge gezeichnet wird."],
    ["linien", "Linien", "workflow", "Linien: Flächen füllen, Text zeichnen und Wege verkürzen."],
    ["geraet", "Gerät", "plug", "Gerät: Plotter oder Laser, Anschluss, Tempo und Stifthöhe."],
    ["pruefen", "Prüfen", "check", "Prüfen: was am Papier anders wird als am Bildschirm, und wie lange es dauert."]];
  const DEFAULTS = Object.fromEntries(Object.entries(FIELDS).map(([k, f]) => [k, f[3]]));
  const TEMPLATES = [["Leeres A4-Blatt", "A4", 0.4, '# Zeichenbereich: innerhalb der Ränder\nfor i in range(40):\n    y = rand + i * (height - 2 * rand) / 39\n    line(rand, y, width - rand, y + noise(i * 0.2) * 12 - 6)'],
    ["Zwei Stifte auf A5", "A5", 0.4, 'blend_mode(MULTIPLY)                 # Farben mischen sich wie Tinte\ntranslate(rand, rand)\nfor farbe, versatz in (("#33bfc9", 0), ("#a04cc0", 0.05)):\n    stroke(farbe)\n    for linie in cloth_lines(width - 2 * rand, height - 2 * rand, 90, 1.2, 0.2, seed=7, drift=versatz):\n        polyline(linie)']];

  let info = null, built = false, shown = false, tool = "stift", step = "werk", gen = 0, timer = null, ready = false, job = null, poll = null;
  let v = { ...DEFAULTS, ...read("plotart-plotter", {}) };                       // Werte der Felder
  let presets = read("plotart-plotter-vorlagen", {}), saved = read("plotart-geraete", {});   // Gerät: { last, port, changes, laser }
  let work = { kind: "werk" }, pixel = { on: false, spacing: 1, levels: 3, bend: 0.2, color: "#1a1a1a" };       // nur für dieses Werk
  let pens = [], off = new Set(), order = null, wishes = {}, openPen = null, placed = [], from = 1, last = null, cutAll = false;
  let view = { zoom: 0, area: true }, pxPerMm = +read("plotart-bildschirm", 0) || 96 / 25.4;
  const keep = () => write("plotart-plotter", v), store = () => write("plotart-geraete", saved);
  const machine = () => info.machines.find(m => m.key === saved.last?.[tool]) || info.machines.find(m => m.tool === tool);
  const num = (x) => { const n = typeof x === "number" ? x : parseFloat(x); return Number.isFinite(n) ? n : null; };

  function options() {
    const m = machine(), o = { device: m.key, machine: saved.changes?.[m.key] || {}, offset: [num(v.offX) || 0, num(v.offY) || 0],
      rotate: { "": null, 1: true, 0: false }[v.rotate] };
    if (tool === "laser") {
      o.laser = { cut_all: cutAll };
      for (const [k, x] of Object.entries(saved.laser || {})) { const [op, key] = k.split("."); if (num(x) !== null) (o.laser[op] ||= {})[key] = num(x); }
      return o;
    }
    o.pens = { pen_width: num(v.penWidth) || 0.45, pen_set: v.penSet || null, set_colors: !!(v.penSet && v.setColors), pens: num(v.maxPens), fill: v.fill || null,
      fill_spacing: v.fill ? num(v.fillSpacing) : null, fill_angle: num(v.fillAngle) ?? 45, text_font: v.font || null, hidden_lines: v.hidden,
      by_layer: v.passes === "ebene", in_order: v.passes === "werk" };
    o.sheet = { paper: v.paper, width: num(v.paperW), height: num(v.paperH), landscape: { "": null, quer: true, hoch: false }[v.landscape],
      margin: num(v.margin) || 0, fit: v.fit, scale: num(v.percent) || 100, shift: [num(v.shiftX) || 0, num(v.shiftY) || 0] };
    o.tidy = { duplicates: v.doubles, simplify: num(v.simplify) ?? 0.02, order: v.order };
    Object.assign(o, { light_first: v.light, marks: v.marks, repeat: num(v.repeat) ?? 1, first_line: from });
    if (work.kind === "svg") o.source = { kind: "svg", text: work.text };
    else if (work.kind === "test") o.test = work.test;
    else if (pixel.on) o.source = { kind: "pixel", spacing: num(pixel.spacing), levels: num(pixel.levels), bend: num(pixel.bend), color: pixel.color };
    if (pens.length) {
      if (off.size) o.only = pens.filter(p => !off.has(p.key)).map(p => p.number);
      if (order) o.order = order.map(k => pens.find(p => p.key === k)?.number).filter(Boolean);
      const own = {};
      for (const p of pens) if (wishes[p.key]) {
        const w = { ...wishes[p.key] };
        if (w.with) { w.with = pens.find(q => q.key === w.with)?.number; if (!w.with) delete w.with; }
        own[p.number] = w;
      }
      o.pen_settings = own;
    }
    return o;
  }
  /** Was gerechnet wird. Bei Dateien und Testblättern genügt eine leere Skizze. */
  function payload() {
    if (work.kind !== "werk") return { source: 'size("A4")\n', params: {}, seed: 1 };
    if (state.lang !== "python") throw new Error("Aus dieser Sprache kommen hier keine Linien. Speichere das Bild als SVG und öffne es unter „Werk“, oder übertrage den Code nach Python.");
    return sketchPayload();
  }
  const title = () => work.kind === "svg" ? work.name.replace(/\.svg$/i, "") : work.kind === "test" ? "Testblatt-" + work.test : fileStem();

  // ---------------------------------------------------------------- Aufbau
  function field(id) {
    const [, label, kind, , hint, x = {}] = FIELDS[id], fid = "pl_" + id;
    const h = `data-hint="${esc(hint)}" data-id="${id}"`;
    if (kind === "check") return `<label class="check" ${h}><input type="checkbox" id="${fid}"> ${label}</label>`;
    const input = kind === "select" ? `<select id="${fid}">${(x.options || []).map(([k, t]) => `<option value="${k}">${t}</option>`).join("")}</select>`
      : `<input type="number" id="${fid}" step="${x.step || "any"}" ${x.min !== undefined ? `min="${x.min}"` : ""} ${x.max !== undefined ? `max="${x.max}"` : ""} placeholder="${x.placeholder || ""}">`;
    return `<div class="field${x.half ? " half" : ""}" ${h}><label for="${fid}"><span>${label}</span></label>${input}</div>`;
  }
  const fields = (...ids) => `<div class="plfields">${ids.map(field).join("")}</div>`;
  function build() {
    built = true;
    root.innerHTML = `
      <header class="plhead"><h1>Plotter</h1>
        <div class="seg" role="group" aria-label="Werkzeug"><button class="btn" data-tool="stift" data-hint="Stift: zeichnen mit AxiDraw, iDraw oder einem GRBL-Plotter.">Stift</button><button class="btn" data-tool="laser" data-hint="Laser: gravieren, ritzen und schneiden mit einem GRBL-Laser.">Laser</button></div>
        <button class="btn ghost" id="plPreset" aria-haspopup="menu" data-hint="Vorlagen: Papier, Stifte und Linien unter einem Namen speichern und wieder laden.">${ic("star")}Vorlagen${ic("chevron-down")}</button>
        <span class="grow"></span>
        <select id="plZoom" aria-label="Maßstab der Vorschau" data-hint="Maßstab: „Echte Größe“ zeigt jeden Millimeter so groß wie am Papier.">
          <option value="0">Ganzes Blatt</option><option value="1">Echte Größe</option><option value="2">200 %</option><option value="4">400 %</option><option value="abgleich">Bildschirm abgleichen …</option></select>
        <label class="plarea" data-hint="Zeichenbereich: gestrichelter Rahmen innerhalb der Ränder."><input type="checkbox" id="plArea" checked> Zeichenbereich</label>
        <button class="btn" id="plFile" aria-haspopup="menu" data-hint="Speichern: SVG in Millimetern mit einer Ebene je Stift, einzelne Dateien je Stift, G-Code oder die Simulation.">${ic("download")}Als Datei${ic("chevron-down")}</button>
</header>
      <div class="plbody">
        <div class="plotsim"><iframe id="plSim" sandbox="allow-scripts" aria-label="Vorschau des Blatts"></iframe><div class="plotnote" id="plNote" role="status"></div></div>
        <nav class="plsteps" aria-label="Schritte">${STEPS.map(([k, t, i, h]) => `<button data-step="${k}" data-hint="${esc(h)}">${ic(i)}<span>${t}</span><b hidden></b></button>`).join("")}</nav>
        <div class="plside"><form id="plForm" autocomplete="off">
          <section data-panel="werk"><h2>Was soll gezeichnet werden?</h2>
            <div class="plcards" id="plWork"></div><div id="plWorkMore"></div>
            <h3>Neu beginnen</h3><p class="help">Eine neue Skizze in Millimetern, mit Rändern und passender Strichstärke.</p>
            <div class="plbuttons">${TEMPLATES.map((t, i) => `<button type="button" class="btn" data-template="${i}">${t[0]}</button>`).join("")}</div>
            <h3>Beispiele für den Stift</h3><div class="plexamples" id="plExamples"></div></section>
          <section data-panel="blatt"><h2>Blatt</h2>${fields("paper", "paperW", "paperH", "landscape", "margin", "percent", "fit", "shiftX", "shiftY")}<p class="help" id="plSheetInfo"></p></section>
          <section data-panel="stifte"><h2>Stifte</h2>
            <div class="plpens" id="plPens"></div>
            ${fields("penSet")}<p class="help" id="plSetHelp"></p>${fields("setColors", "penWidth", "maxPens", "passes", "light", "marks", "repeat")}</section>
          <section data-panel="linien"><h2>Linien</h2>${fields("fill", "fillSpacing", "fillAngle", "font", "hidden")}<h3>Aufräumen</h3>${fields("order", "doubles", "simplify")}<p class="help" id="plSaved"></p></section>
          <section data-panel="geraet"><h2>Gerät</h2>
            <div class="field" data-hint="Gerät: gibt Arbeitsbereich, Tempo und Sprache vor. Eigene Geräte beginnen mit einem ähnlichen Profil."><label for="plDevice"><span>Gerät</span></label><select id="plDevice"></select></div>
            <div class="field desktop-only" data-hint="Anschluss: USB-Kabel zum Gerät. Der Probelauf rechnet alles mit einem simulierten Gerät durch."><label for="plPort"><span>Anschluss</span><button type="button" class="btn small" id="plPorts">Neu suchen</button></label><select id="plPort"><option value="simulation">Probelauf ohne Gerät</option></select><div class="help" id="plPortHelp"></div></div>
            <div id="plLaser"><h3>Vorgänge</h3><div class="lasergrid" id="plLaserGrid"></div><label class="check"><input type="checkbox" id="plCutAll"> Alle Linien schneiden</label></div>
            <div class="desktop-only"><h3>Einrichten</h3><div class="plbuttons">
              <button type="button" class="btn" id="plTryPen" data-hint="Stifthöhe: senkt den Stift, damit du ihn im Halter richtig festschrauben kannst, und hebt ihn wieder.">Stifthöhe einstellen …</button>
              <button type="button" class="btn" id="plFrame" data-hint="Umriss: fährt einmal um die Zeichnung, Stift oben oder Laser aus. So siehst du, ob das Blatt richtig liegt.">Umriss abfahren …</button></div></div>
            <h3>Lage am Gerät</h3>${fields("rotate", "offX", "offY")}
            <details class="keylist"><summary>Gerät anpassen</summary><div class="plfields plmachine">${MACHINE.map(([k, t]) => `<div class="field half" data-machine="${k}"><label for="plm_${k}"><span>${t}</span></label><input type="number" id="plm_${k}" step="any"></div>`).join("")}</div>
              <p class="help">Leere Felder nehmen den Startwert. Er ist nicht an echten Geräten geprüft, stell Tempo und Stifthöhe vorsichtig ein.</p></details></section>
          <section data-panel="pruefen"><h2>Prüfen</h2><div id="plFindings"></div><h3>Zahlen</h3><dl class="plfacts" id="plFacts"></dl>
            <div id="plFromRow"><h3>Weiterzeichnen</h3><div class="field" data-hint="Ab Linie: Nach einem Stopp überspringt der erste Stift, was schon am Papier ist."><label for="plFrom"><span>Beim ersten Stift ab Linie</span></label><input type="number" id="plFrom" min="1" step="1" value="1"></div></div></section>
        </form>
        <div class="plrun" id="plRun" hidden><h2 id="runState"></h2><div class="progress"><i id="runBar"></i></div><div class="vidmsg" id="runMsg"></div>
          <button class="btn wide" id="runPause">Pause</button><button class="btn primary wide" id="runResume" hidden>Weiter</button>
          <button class="btn wide" id="runHome" hidden>Zum Nullpunkt zurückfahren</button><button class="btn wide" id="runAgain" hidden>Ab dieser Stelle neu vorbereiten</button>
          <button class="btn wide" id="runDone" hidden>Fertig</button><button class="btn stop wide" id="runStop" hidden>Sofort stoppen</button></div>
        <footer class="plfoot" id="plFoot"><div><b id="plTime"></b><small id="plSum"></small></div><button class="btn primary desktop-only" id="plStart" data-hint="Zeichnen: fragt vor dem Start noch einmal nach.">Zeichnen …</button></footer></div>
      </div>`;
    const fillIn = (id, list) => { at("pl_" + id).innerHTML += list.map(([k, t]) => `<option value="${esc(k)}">${esc(t)}</option>`).join(""); };
        fillIn("paper", [["auto", "Automatisch"], ["werk", "Wie das Werk"], ...Object.entries(info.papers).map(([k, s]) => [k, `${k} (${size(...s)})`]), ["eigen", "Eigenes Format"]]);
    fillIn("fit", Object.entries(info.fits));
    fillIn("penSet", [["", "Eigener, Breite eingeben"], ...info.pen_sets.map(p => [p.key, p.title])]);
    fillIn("fill", [["", "Nein, nur Umriss"], ...Object.keys(info.fills).map(k => [k, k[0].toUpperCase() + k.slice(1)])]);
    fillIn("font", [["", "Text weglassen"], ...info.fonts.map(f => [f, f])]);
    at("plLaserGrid").innerHTML = "<small></small><small>Leistung %</small><small>Tempo mm/s</small><small>Durch&shy;gänge</small>" +
      OPS.map(([k, t]) => `<span>${t}</span>` + [["power", 0, 100, "Leistung in Prozent"], ["speed", 0.1, 500, "Tempo in mm/s"], ["passes", 1, 50, "Durchgänge"]]
        .map(([p, lo, hi, l]) => `<input type="number" data-laser="${k}.${p}" min="${lo}" max="${hi}" value="${esc(saved.laser?.[`${k}.${p}`] ?? "")}" aria-label="${t}: ${l}">`).join("")).join("");
    wire();
    examples();
  }

  function wire() {
    root.onclick = (e) => {
      const b = e.target.closest("button"); if (!b) return;
      if (b.dataset.tool) { tool = b.dataset.tool; off.clear(); order = null; from = 1; showAll(); changed(0); }
      else if (b.dataset.step) go(b.dataset.step);
      else if (b.dataset.goto) go(b.dataset.goto);
      else if (b.dataset.template) begin(TEMPLATES[+b.dataset.template]);
      else if (b.dataset.pen) penClick(b.dataset.pen, b.dataset.act);
    };
    at("plForm").onsubmit = (e) => e.preventDefault();
    at("plForm").addEventListener("input", input);
    at("plPreset").onclick = presetMenu; at("plFile").onclick = fileMenu;
    at("plZoom").onchange = async () => {
      const z = at("plZoom").value;
      if (z === "abgleich") { at("plZoom").value = String(view.zoom); await calibrate(); } else view.zoom = +z;
      tellPlayer();
    };
    at("plArea").onchange = () => { view.area = at("plArea").checked; tellPlayer(); };
    at("plSim").onload = tellPlayer;
    at("plPorts").onclick = findPorts;
    at("plStart").onclick = () => start("alles"); at("plFrame").onclick = () => start("rahmen"); at("plTryPen").onclick = () => start("stift");
    at("runPause").onclick = () => control("plot_pause"); at("runResume").onclick = () => control("plot_resume");
    at("runHome").onclick = () => control("plot_home"); at("runStop").onclick = () => control("plot_stop");
    at("runDone").onclick = () => { job = null; showRun(); };
    at("runAgain").onclick = again;
  }
  function input(e) {
    const t = e.target, id = t.id;
    if (id.startsWith("pl_")) {
      const k = id.slice(3);
      v[k] = t.type === "checkbox" ? t.checked : t.type === "number" ? (num(t.value) ?? "") : t.value;
      if (k === "penSet") { const set = info.pen_sets.find(p => p.key === v.penSet); if (set) v.penWidth = set.width; }
      if (k === "light" && v.light) order = null;
      if (["maxPens", "passes", "penSet", "setColors", "fill", "font"].includes(k)) { off.clear(); from = 1; }
      keep(); showFields();
    } else if (id === "plDevice") { (saved.last ||= {})[tool] = t.value; store(); showDevice(); }
    else if (id === "plPort") { saved.port = t.value; store(); return; }
    else if (id.startsWith("plm_")) {
      const own = ((saved.changes ||= {})[machine().key] ||= {}), x = num(t.value);
      if (x === null) delete own[id.slice(4)]; else own[id.slice(4)] = x;
      store();
    } else if (t.dataset.laser) { (saved.laser ||= {})[t.dataset.laser] = t.value; store(); }
    else if (id === "plCutAll") cutAll = t.checked;
    else if (id === "plFrom") from = Math.max(1, Math.round(num(t.value) || 1));
    else if (t.dataset.pixel) { pixel[t.dataset.pixel] = t.type === "checkbox" ? t.checked : t.value; if (t.type === "checkbox") showWork(); }
    else if (t.name === "plKind") { pick(t.value); return; }
    else if (id === "plTest") work.test = t.value;
    else if (t.dataset.wish) { penInput(t); }
    else return;
    changed();
  }

  // ---------------------------------------------------------------- Schritte und Felder
  function go(name) {
    if (tool === "laser" && LASER_HIDES.includes(name)) name = "geraet";
    step = name;
    for (const b of root.querySelectorAll(".plsteps button")) b.setAttribute("aria-current", b.dataset.step === step ? "step" : "false");
    for (const s of root.querySelectorAll("[data-panel]")) s.hidden = s.dataset.panel !== step;
    at("plForm").scrollTop = 0;
  }
  function showFields() {
    for (const [id, [, , kind, , , x = {}]] of Object.entries(FIELDS)) {
      const el = at("pl_" + id);
      if (kind === "check") el.checked = !!v[id]; else if (document.activeElement !== el) el.value = v[id];
      if (kind === "select" && el.selectedIndex < 0) { v[id] = DEFAULTS[id]; el.value = v[id]; }
      el.closest("[data-id]").hidden = !!x.when && !x.when(v);
    }
    at("plSetHelp").textContent = info.pen_sets.find(p => p.key === v.penSet)?.hint || "";
  }
  function showDevice() {
    const list = info.machines.filter(m => m.tool === tool), m = machine(), own = saved.changes?.[m.key] || {};
    at("plDevice").innerHTML = list.map(x => `<option value="${x.key}">${esc(x.title)}</option>`).join(""); at("plDevice").value = m.key;
    for (const [k] of MACHINE) { const i = at("plm_" + k); i.placeholder = comma(m[k], 2); i.value = own[k] ?? ""; i.closest(".field").hidden = tool === "laser" && k.startsWith("pen_"); }
    root.querySelector('[data-id="offY"] label span').textContent = m.origin === "unten" ? "Blatt von unten (mm)" : "Blatt von oben (mm)";
  }
  function showAll() {
    const laser = tool === "laser";
    for (const b of root.querySelectorAll("[data-tool]")) b.setAttribute("aria-pressed", b.dataset.tool === tool);
    for (const b of root.querySelectorAll(".plsteps button")) b.hidden = laser && (LASER_HIDES.includes(b.dataset.step) || b.dataset.step === "blatt");
    at("plLaser").hidden = !laser; at("plTryPen").hidden = at("plFromRow").hidden = laser; at("plPreset").hidden = laser;
    at("plStart").textContent = laser ? "Lasern …" : "Zeichnen …"; at("plCutAll").checked = cutAll;
    if (laser) { work = { kind: "werk" }; if (step === "blatt") step = "werk"; }
    showFields(); showDevice(); showWork(); go(step);
  }

  // ---------------------------------------------------------------- Schritt „Werk“
  function showWork() {
    const py = state.lang === "python", laser = tool === "laser";
    const card = (k, i, t, s, dis) => `<label class="plcard"><input type="radio" name="plKind" value="${k}" ${work.kind === k ? "checked" : ""} ${dis ? "disabled" : ""}>${ic(i)}<span><b>${esc(t)}</b><small>${esc(s)}</small></span></label>`;
    at("plWork").innerHTML = card("werk", "image", "Das offene Werk", py ? `${fileStem()}, Seed ${state.seed}` : "Nur Python-Skizzen liefern hier Linien", !py) +
      (laser ? "" : card("svg", "upload", "Eine SVG-Datei", work.kind === "svg" ? work.name : "Aus Inkscape, Illustrator, Figma oder einer anderen Sprache") +
        card("test", "grid-3x3", "Ein Testblatt", "Gerät und Stifte kennenlernen"));
    at("plWorkMore").innerHTML = laser ? "" : work.kind === "test"
      ? `<div class="field"><label for="plTest"><span>Testblatt</span></label><select id="plTest">${Object.entries(info.tests).map(([k, t]) => `<option value="${k}" ${k === work.test ? "selected" : ""}>${esc(t)}</option>`).join("")}</select></div>`
      : work.kind === "svg" ? "" : `<label class="check" data-hint="Annäherung: rechnet das fertige Bild in Schraffur um. Für Fotos, Shader und andere Pixelbilder."><input type="checkbox" data-pixel="on" ${pixel.on ? "checked" : ""}> Bild in Linien übersetzen (Annäherung)</label>` +
        (pixel.on ? `<div class="plfields">${[["spacing", "Linienabstand (mm)", 0.2, 20, 0.1], ["levels", "Stufen", 1, 6, 1], ["bend", "Wölbung", -1, 1, 0.1]].map(([k, t, lo, hi, st]) =>
          `<div class="field half"><label for="plx_${k}"><span>${t}</span></label><input type="number" id="plx_${k}" data-pixel="${k}" min="${lo}" max="${hi}" step="${st}" value="${pixel[k]}"></div>`).join("")}
          <div class="field half"><label for="plx_color"><span>Farbe</span></label><input type="color" id="plx_color" data-pixel="color" value="${pixel.color}"></div></div>` : "");
  }
  function pick(kind) {
    if (kind === "svg") {
      const f = document.createElement("input"); f.type = "file"; f.accept = ".svg,image/svg+xml";
      f.onchange = async () => { if (f.files[0]) { work = { kind: "svg", name: f.files[0].name, text: await f.files[0].text() }; fresh(); } };
      f.click(); showWork();                                                     // bis eine Datei gewählt ist, bleibt alles, wie es war
      return;
    }
    work = kind === "test" ? { kind, test: "massstab" } : { kind };
    fresh();
  }
  function fresh(wait = 0) { pens = []; placed = []; off.clear(); order = null; openPen = null; from = 1; at("plFrom").value = 1; showWork(); changed(wait); }
  async function begin([name, paper, pen, body]) {
    work = { kind: "werk" }; pixel.on = false; pens = []; placed = []; off.clear(); order = null; from = 1;
    await loadExample({ title: name, source: `"""${name}"""\nsize("${paper}")\nrand = param("Rand (mm)", 15, 5, 40)\nbackground("#ffffff")\nno_fill()\nstroke("#1a1a1a")\nstroke_weight(${pen})\n\n${body}\n` });
    v.paper = "auto"; v.penWidth = pen; keep();
    leave();
    toast("Neue Skizze in Millimetern. Zeichnen kannst du sie jederzeit im Bereich „Plotter“.", 5000);
  }
  async function examples() {
    try {
      const { examples: list } = await backend.call("sketch_examples", {});
      const mine = list.filter(x => /^(18[0-2]|25\d|26\d)_/.test(x.name));
      at("plExamples").innerHTML = mine.map((x, i) => `<button type="button" class="plex" data-ex="${i}" aria-label="${esc(x.title)}"><img src="thumbs/${esc(x.name)}.webp" alt="" loading="lazy"><span>${esc(x.name.split("_")[0])} · ${esc(x.title.replace(/^Stift(plotter)?: /, ""))}</span></button>`).join("");
      at("plExamples").onclick = async (e) => {
        const b = e.target.closest("[data-ex]"); if (!b) return;
        work = { kind: "werk" }; pixel.on = false;
        await loadExample(mine[+b.dataset.ex]); fresh();
      };
    } catch (e) { at("plExamples").previousElementSibling.hidden = true; }
  }

  // ---------------------------------------------------------------- Stifte
  function takePens(list) {                                                       // Farbe und Name erkennen einen Stift wieder
    const seen = {};
    pens = list.map(p => { const k = p.color + "|" + p.name, n = seen[k] = (seen[k] || 0) + 1; return { ...p, key: k + "|" + n }; });
    const known = new Set(pens.map(p => p.key));
    for (const k of off) if (!known.has(k)) off.delete(k);
    if (order && !order.some(k => known.has(k))) order = null;
  }
  function inOrder(layers) {
    const rank = new Map((layers || []).map((l, i) => [l.number, i])), list = pens.filter(p => rank.has(p.number)).sort((a, b) => rank.get(a.number) - rank.get(b.number));
    for (const p of pens) if (!rank.has(p.number)) {                              // ausgelassen oder zusammengelegt: behält seinen Platz
      const i = placed.indexOf(p.key), before = placed.slice(0, Math.max(0, i)).reverse().find(k => list.some(q => q.key === k));
      list.splice(i < 0 ? list.length : before ? list.findIndex(q => q.key === before) + 1 : 0, 0, p);
    }
    placed = list.map(p => p.key);
    return list;
  }
  function showPens(layers) {
    if (at("plPens").contains(document.activeElement) && document.activeElement.dataset.wish) return;       // beim Tippen nicht neu bauen
    const list = inOrder(layers), m = machine();
    at("plPens").innerHTML = list.map((p, i) => {
      const l = layers.find(x => x.number === p.number), w = wishes[p.key] || {}, k = esc(p.key), color = w.color || p.color, mate = pens.find(q => q.key === w.with && !off.has(q.key));
      const small = off.has(p.key) ? "wird ausgelassen" : mate ? "zusammen mit " + (mate.name || "Stift " + mate.number) : l ? `${l.paths} Linien, ${comma(l.draw_mm / 1000)} m, ${l.time}` : "";
      return `<div class="plpen${off.has(p.key) ? " off" : ""}"><input type="checkbox" data-wish="use" data-key="${k}" ${off.has(p.key) ? "" : "checked"} aria-label="Mit diesem Stift zeichnen">
        <i style="background:${esc(color)}"></i><button type="button" class="plname" data-pen="${k}" data-act="open" aria-expanded="${openPen === p.key}"><b>${esc(w.name || p.name || "Stift " + p.number)}</b><small>${esc(small)}</small></button>
        <button type="button" class="btn ghost small icon" data-pen="${k}" data-act="up" ${i ? "" : "disabled"} title="Früher zeichnen">${ic("chevron-down")}</button>
        <button type="button" class="btn ghost small icon" data-pen="${k}" data-act="down" ${i < list.length - 1 ? "" : "disabled"} title="Später zeichnen">${ic("chevron-down")}</button>
        ${openPen === p.key ? `<div class="plfields plown">
          <div class="field half"><label><span>Name</span><input type="text" data-wish="name" data-key="${k}" value="${esc(w.name || "")}" placeholder="z. B. Gelstift weiß"></label></div>
          <div class="field half"><label><span>Farbe des Stifts</span><input type="color" data-wish="color" data-key="${k}" value="${esc(color)}"></label></div>
          <div class="field half"><label><span>Tempo (mm/s)</span><input type="number" data-wish="speed" data-key="${k}" min="0.1" max="500" step="any" value="${w.speed ?? ""}" placeholder="${comma(saved.changes?.[m.key]?.draw_speed ?? m.draw_speed)}"></label></div>
          <div class="field half"><label><span>Stift unten</span><input type="number" data-wish="down" data-key="${k}" step="any" value="${w.down ?? ""}" placeholder="${comma(saved.changes?.[m.key]?.pen_down ?? m.pen_down)}"></label></div>
          <div class="field half"><label><span>Durchgänge je Linie</span><input type="number" data-wish="repeat" data-key="${k}" min="1" max="5" step="1" value="${w.repeat ?? ""}" placeholder="${v.repeat || 1}"></label></div>
          <div class="field half"><label><span>Zusammen mit</span><select data-wish="with" data-key="${k}"><option value="">eigener Durchgang</option>${pens.filter(q => q.key !== p.key && !wishes[q.key]?.with).map(q => `<option value="${esc(q.key)}" ${w.with === q.key ? "selected" : ""}>${esc(wishes[q.key]?.name || q.name || "Stift " + q.number)}</option>`).join("")}</select></label></div></div>` : ""}</div>`;
    }).join("");
  }
  function penClick(key, act) {
    if (act === "open") { openPen = openPen === key ? null : key; showPens(last?.layers || []); return; }
    const list = inOrder(last?.layers).map(p => p.key), i = list.indexOf(key), j = i + (act === "up" ? -1 : 1);
    if (j < 0 || j >= list.length) return;
    [list[i], list[j]] = [list[j], list[i]];
    order = list; from = 1;
    if (v.light) { v.light = false; keep(); showFields(); }
    changed(0);
  }
  function penInput(t) {
    const k = t.dataset.key, what = t.dataset.wish;
    if (what === "use") { if (t.checked) off.delete(k); else off.add(k); t.blur(); return; }
    const w = (wishes[k] ||= {}), x = t.type === "number" ? num(t.value) : t.value;
    if (x === null || x === "") delete w[what]; else w[what] = x;
    if (what === "with") t.blur();
  }

  // ---------------------------------------------------------------- Vorschau
  const THEME = ["--bg:--stage", "--panel:--panel", "--ink:--ink", "--soft:--muted", "--line:--line", "--mark:--mark"].map(p => p.split(":"));
  function playerPage(html) {                      // Farben des Studios; die Angaben rechts zeigt das Studio selbst
    const css = getComputedStyle(document.documentElement), dark = document.documentElement.dataset.theme === "dark";
    const vars = THEME.map(([to, name]) => `${to}:${css.getPropertyValue(name)}`).join(";");
    return html.replace("</head>", `<style>:root{color-scheme:${dark ? "dark" : "light"}!important}body{${vars};grid-template-columns:1fr!important;font:13.5px system-ui,sans-serif!important}aside{display:none}footer{grid-column:1!important}</style></head>`)
      .replace("</body>", "<script>t = end; show();<\/script></body>");          // zuerst das fertige Blatt, Abspielen beginnt von vorn
  }
  function tellPlayer() { at("plSim").contentWindow?.postMessage({ plotart: "player", zoom: view.zoom * pxPerMm, area: view.area, upright: true }, "*"); }
  /** Eine Bankkarte ist nach ISO/IEC 7810 (ID-1) überall 85,60 mm breit. */
  function calibrate() {
    return new Promise((done) => {
      const d = document.createElement("dialog"), start = Math.round(85.6 * pxPerMm);
      d.className = "plcal"; d.setAttribute("aria-label", "Bildschirm abgleichen");
      d.innerHTML = `<form method="dialog"><h2>Bildschirm abgleichen</h2><p>Halte eine Bankkarte quer an den Bildschirm und stelle den Rahmen auf ihre Breite (85,6 mm). Danach stimmt „Echte Größe“ genau.</p>
        <div class="plcalbox"><i></i></div><input type="range" min="180" max="900" value="${start}" aria-label="Breite der Karte">
        <div class="acts"><button class="btn" value="">Abbrechen</button><button class="btn primary" value="ok">Übernehmen</button></div></form>`;
      const box = d.querySelector("i"), r = d.querySelector("input"), show = () => { box.style.width = r.value + "px"; box.style.height = r.value * 53.98 / 85.6 + "px"; };
      r.oninput = show; show(); document.body.append(d);
      d.addEventListener("keydown", (e) => e.stopPropagation());
      d.onclose = () => { if (d.returnValue === "ok") { pxPerMm = r.value / 85.6; write("plotart-bildschirm", pxPerMm); view.zoom = 1; if (built) at("plZoom").value = "1"; } d.remove(); done(); };
      d.showModal();
    });
  }
  function note(text, err = false) { at("plNote").textContent = text; at("plNote").classList.toggle("err", err); }
  function setReady(on) { ready = on; for (const id of ["plStart", "plFrame", "plTryPen"]) at(id).disabled = !on; }
  function changed(wait = 350) { if (!built) return; setReady(false); clearTimeout(timer); timer = setTimeout(simulate, wait); }
  async function simulate() {
    if (!shown) return;
    const mine = ++gen;
    at("plSim").classList.add("old"); note("rechnet …");
    try {
      if (pens.length && pens.every(p => off.has(p.key))) throw new Error("Mindestens ein Stift muss ausgewählt sein.");
      const r = failed(await backend.call("sketch_plot", { ...payload(), options: options(), format: "html", title: title() }));
      if (mine !== gen) return;
      if (r.error) throw new Error(r.error);
      at("plSim").srcdoc = playerPage(r.html); at("plSim").classList.remove("old"); note("");
      last = r.summary; takePens(r.pens); showResult(last); setReady(true);
    } catch (e) { if (mine === gen) { note(e.message, true); at("plTime").textContent = ""; at("plSum").textContent = "Noch nicht bereit"; showBadge([{ level: "fehler" }]); at("plFindings").innerHTML = finding({ level: "fehler", text: e.message }); } }
  }
  const JUMP = { Werk: "werk", Blatt: "blatt", Stifte: "stifte", Linien: "linien" };
  function finding(f) {
    const to = JUMP[/„(Werk|Blatt|Stifte|Linien)“/.exec(f.tip || f.text)?.[1]] || { ausserhalb: "blatt", rand: "blatt" }[f.key];
    return `<div class="plfind ${f.level}">${ic(f.level === "ok" ? "check" : f.level === "hinweis" ? "lightbulb" : "triangle-alert")}<div><b>${esc(f.text)}</b>${f.tip ? `<small>${esc(f.tip)}</small>` : ""}${to ? `<button type="button" class="btn small" data-goto="${to}">Einstellen</button>` : ""}</div></div>`;
  }
  function showBadge(list) {
    const n = list.filter(f => f.level !== "hinweis" && f.level !== "ok").length, b = root.querySelector('[data-step="pruefen"] b');
    b.hidden = !n; b.textContent = n;
  }
  const size = (w, h, turned) => turned ? size(h, w) : `${comma(w)} × ${comma(h)} mm`;
  function showResult(s) {
    const list = [...(s.findings || []), ...s.warnings.map(w => ({ level: "warnung", text: w }))].sort((a, b) => (a.level === "hinweis") - (b.level === "hinweis"));
    at("plFindings").innerHTML = (list.length ? list : [{ level: "ok", text: "Alles in Ordnung, das Blatt lässt sich so zeichnen." }]).map(finding).join("");
    showBadge(list);
    const sum = (k) => s.layers.reduce((a, l) => a + l[k], 0) / 1000, saved_ = s.saved;
    at("plTime").textContent = "ca. " + s.time;
    at("plSum").textContent = `${size(s.width, s.height, s.rotated)}${s.rotated ? ", am Gerät gedreht" : ""}` + (tool === "stift" ? ` · ${s.layers.length === 1 ? "1 Stift" : s.layers.length + " Stifte"}` : "");
    const facts = [["Gezeichnet", comma(sum("draw_mm")) + " m"], ["Leerfahrt", comma(sum("travel_mm")) + " m"], ["Linien", s.layers.reduce((a, l) => a + l.paths, 0).toLocaleString("de-AT")]];
    const changes = s.layers.filter((l, i) => i && l.change).length;
    if (tool === "stift") facts.push(["Stiftwechsel", changes], ["Zeichnung", size(s.bounds[2] - s.bounds[0], s.bounds[3] - s.bounds[1], s.rotated)]);
    if (s.sheet) facts.push(["Maßstab", comma(s.sheet.scale) + " % der Originalgröße"]);
    at("plFacts").innerHTML = facts.map(([a, b]) => `<dt>${a}</dt><dd>${esc(String(b))}</dd>`).join("");
    const a = s.sheet;
    at("plSheetInfo").textContent = a ? `Zeichenbereich ${size(a.area[2] - a.area[0], a.area[3] - a.area[1], s.rotated)}, das Werk ist auf ${comma(a.scale)} % der Originalgröße.${v.paper === "auto" && a.name === "werk" ? " Es ist in Millimetern angelegt und bringt seinen Rand selbst mit." : ""}` : "";
    at("plSaved").textContent = saved_ ? `Leerfahrt ${comma(saved_.before.travel_mm / 1000)} m → ${comma(saved_.after.travel_mm / 1000)} m` +
      (saved_.duplicates ? `, ${saved_.duplicates.toLocaleString("de-AT")} doppelte ${v.doubles === "kanten" ? "Linien und Kanten" : "Linien"} ausgelassen` : "") +
      (saved_.points > 0 ? `, ${saved_.points.toLocaleString("de-AT")} überflüssige Punkte entfernt` : "") + "." : "";
    if (tool === "stift") showPens(s.layers);
  }

  // ---------------------------------------------------------------- Vorlagen und Dateien
  const PERSONAL = ["shiftX", "shiftY", "percent"];                               // gehören zum Werk, nicht zur Vorlage
  function presetMenu() {
    const names = Object.keys(presets).sort((a, b) => a.localeCompare(b, "de"));
    UI.menu(at("plPreset"), [...(names.length ? [{ head: "Laden" }, ...names.map(n => ({ label: n, icon: "star", fn: () => { v = { ...v, ...presets[n].v }; if (presets[n].device) (saved.last ||= {}).stift = presets[n].device; store(); keep(); showAll(); changed(0); } })), "-"] : []),
      { label: "Einstellungen als Vorlage speichern …", icon: "save", fn: async () => {
        const name = await ask({ title: "Vorlage speichern", text: "Merkt sich Blatt, Stifte, Linien und Gerät.", ok: "Speichern", input: `${v.paper === "auto" ? "Meine Einstellungen" : v.paper}, ${info.pen_sets.find(p => p.key === v.penSet)?.title || comma(v.penWidth, 2) + " mm"}` });
        if (!name) return;
        if (presets[name] && !await ask({ title: `„${name}“ ersetzen?`, ok: "Ersetzen" })) return;
        presets[name] = { v: Object.fromEntries(Object.entries(v).filter(([k]) => !PERSONAL.includes(k))), device: machine().key }; write("plotart-plotter-vorlagen", presets); toast(`Vorlage „${name}“ gespeichert`);
      } },
      ...names.map(n => ({ label: `„${n}“ löschen`, icon: "trash-2", fn: async () => { if (await ask({ title: `Vorlage „${n}“ löschen?`, ok: "Löschen" })) { delete presets[n]; write("plotart-plotter-vorlagen", presets); } } })),
      "-", { label: "Alles auf Anfang", icon: "rotate-ccw", fn: () => { v = { ...DEFAULTS }; wishes = {}; keep(); fresh(); showAll(); } }]);
  }
  function fileMenu() {
    const pen = tool === "stift", ebb = machine().protocol === "ebb";
    const save = (format, name, type, pickOut) => async () => {
      try {
        const r = failed(await backend.call("sketch_plot", { ...payload(), options: options(), format, title: title() }));
        if (r.error) throw new Error(r.error);
        await deliver(new Blob([pickOut(r)], { type }), name);
      } catch (e) { toast(e.message, 6000); }
    };
    const base = title() + (work.kind === "werk" ? "_" + state.seed : "");
    UI.menu(at("plFile"), [
      ...(pen ? [{ label: "SVG in Millimetern", info: "eine Ebene je Stift", icon: "file", fn: save("svg", base + "_plotter.svg", "image/svg+xml", r => r.svg) },
        { label: "Eine SVG je Stift", info: "ZIP", icon: "layers", fn: save("svg-stifte", base + "_stifte.zip", "application/zip", r => Uint8Array.from(atob(r.zip_base64), c => c.charCodeAt(0))) }] : []),
      { label: "G-Code", info: ebb ? "nicht für AxiDraw" : "für GRBL und iDraw", icon: "terminal", disabled: ebb, fn: save("gcode", base + ".gcode", "text/plain", r => r.gcode) },
      { label: "Simulation als Web-Seite", icon: "play", fn: save("html", base + "_simulation.html", "text/html", r => r.html) }]);
  }

  // ---------------------------------------------------------------- Öffnen und Schließen
  /** sub: ein Schritt aus der Adresse, zum Beispiel #plotter/blatt */
  async function open(sub) {
    const wish = { papier: "blatt", laser: "geraet" }[sub] || sub;
    if (sub === "laser" || sub === "stift") tool = sub;
    if (STEPS.some(([k]) => k === wish)) step = wish;
    if (shown) { showAll(); if (sub === "laser" || sub === "stift") changed(0); return; }
    try { info ||= await backend.call("plot_options", {}); } catch (e) { toast(e.message); return; }
    if (job && !ENDED.includes(job.state)) tool = job.tool || tool;               // läuft gerade: nur den Lauf zeigen
    if (!built) build();
    shown = true;
    if (work.kind === "werk" && state.lang !== "python") work = { kind: "test", test: "massstab" };
    if ($("hiddenLines").checked) v.hidden = true;                                  // im Export schon gewählt
    showAll(); showRun(); changed(0);
    if (DESKTOP) findPorts();
  }
  function close() { if (!shown) return; shown = false; gen++; clearTimeout(timer); at("plSim").srcdoc = ""; showRun(); }
  /** Von anderen Stellen des Studios: show("laser", { cutAll: true }) */
  function show(kind = "stift", wish = {}) {
    if (!job || ENDED.includes(job.state)) { tool = kind; cutAll = !!wish.cutAll; if (kind === "laser") step = "geraet"; }
    if (shown) { showAll(); changed(0); } else Areas.go("plotter", "");
  }
  const leave = () => Areas.go("arbeiten");
  /** Ein anderes Werk ist offen, der Bereich bleibt stehen */
  function opened() { if (!shown || job) return; work = { kind: "werk" }; pixel.on = false; fresh(600); }

  // ---------------------------------------------------------------- Lauf am Gerät
  const STATES = { bereit: "Bereit", verbinden: "Verbindet …", "läuft": "Arbeitet", pausiert: "Pause", stiftwechsel: "Stift wechseln",
    heimfahrt: "Fährt zurück", fertig: "Fertig", gestoppt: "Gestoppt", fehler: "Fehler" };
  const ENDED = ["fertig", "gestoppt", "fehler"];
  async function findPorts() {
    const sel = at("plPort"), wish = sel.value === "simulation" ? saved.port : sel.value;
    sel.innerHTML = '<option value="simulation">Probelauf ohne Gerät</option>'; at("plPortHelp").textContent = "";
    try {
      const { ports, error } = await backend.call("plot_ports", {});
      if (error) throw new Error(error);
      for (const p of ports) sel.add(new Option(`${p.port} (${p.name})`, p.port));
      if (!ports.length) at("plPortHelp").textContent = "Kein Gerät gefunden. Eingeschaltet und per USB angesteckt?";
      if (ports.some(p => p.port === wish)) sel.value = wish;
    } catch (e) { at("plPortHelp").textContent = e.message; }
  }
  async function start(mode) {
    if (!ready) return;
    const port = at("plPort").value, m = machine(), trial = port === "simulation";
    let r;
    setReady(false);
    try { r = failed(await backend.call("plot_prepare", { ...payload(), options: options(), port, mode, title: title() })); if (r.error) throw new Error(r.error); }
    catch (e) { toast(e.message, 5000); return; }
    finally { setReady(true); }
    const corner = m.origin === "unten" ? "vorne links" : "hinten links", laser = tool === "laser";
    const what = mode === "rahmen" ? "Umriss abfahren" : mode === "stift" ? "Stift senken" : laser ? "Laser starten" : "Zeichnen starten";
    const text = trial ? "Probelauf ohne Gerät: Es bewegt sich nichts."
      : mode === "stift" ? `${m.title} an ${port}. Der Stift senkt sich dort, wo der Kopf gerade steht, und bleibt unten, bis du „Weiter“ drückst. Papier untergelegt, Stift locker im Halter?`
      : `${m.title} an ${port}. Motoren stromlos, Kopf von Hand an den Nullpunkt (${corner}) geschoben, ` +
        (laser ? "Material eingelegt? " : `${r.summary.layers[0].name} eingesetzt? `) +
        (mode === "rahmen" ? (laser ? "Der Laser bleibt aus." : "Der Stift bleibt oben.") : `Dauer ca. ${r.summary.time}.`) +
        (r.confirm === "laser" ? " Schutzbrille auf, Absaugung an, Gerät nie allein lassen." : "");
    const yes = await ask({ title: what + "?", text: text + (r.confirm === "laser" ? " Zum Starten „laser“ eintippen." : ""), ok: what, word: r.confirm === "laser" ? "laser" : "" });
    if (!yes) { backend.call("plot_stop", {}).catch(() => {}); return; }         // der vorbereitete Auftrag verfällt
    try {
      const s = await backend.call("plot_start", { id: r.id, confirm: r.confirm });
      if (s.error) throw new Error(s.error);
      job = { ...s, tool, trial }; showRun(); watch();
    } catch (e) { toast(e.message, 5000); }
  }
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
    const s = job, active = !!s && !ENDED.includes(s.state);
    $("plotPill").hidden = !active || shown;
    const pct = s ? Math.round(s.progress * 100) : 0, name = s ? (STATES[s.state] || s.state) + (s.trial ? " (Probelauf)" : "") : "";
    $("pillOpen").textContent = `${name} · ${pct} %`;
    if (!built) return;
    at("plRun").hidden = !s; at("plForm").hidden = at("plFoot").hidden = !!s; at("runStop").hidden = !active;
    root.classList.toggle("running", !!s);
    if (!s) return;
    at("runState").textContent = name;
    at("runBar").style.width = pct + "%";
    at("runMsg").className = "vidmsg" + (s.state === "fehler" || s.lost ? " err" : "");
    at("runMsg").textContent = s.lost ? "Keine Verbindung zu plotart. Im Zweifel das Gerät am Schalter ausschalten!"
      : s.message || (s.state === "läuft" ? `${s.layer_name}: ${pct} %, noch ca. ${s.time_left}` : "");
    at("runPause").hidden = s.state !== "läuft" || s.mode === "stift";
    at("runResume").hidden = !["pausiert", "stiftwechsel"].includes(s.state);
    at("runResume").textContent = s.state === "stiftwechsel" ? "Stift ist eingesetzt, weiter" : s.mode === "stift" ? "Stift sitzt, wieder heben" : "Weiter";
    at("runHome").hidden = s.state !== "gestoppt" || !s.position || s.homed;
    at("runDone").hidden = active;
    at("runAgain").hidden = !["gestoppt", "fehler"].includes(s.state) || s.tool !== "stift" || s.mode !== "alles" || !s.position || !pens.length;
  }
  async function control(cmd) {
    if (cmd === "plot_home") { job.state = "heimfahrt"; job.message = ""; showRun(); watch(); }     // dauert; währenddessen weiter abfragen
    try { const s = await backend.call(cmd, { id: job?.id }); if (s.error) throw new Error(s.error); job = { ...job, ...s, homed: cmd === "plot_home" }; }
    catch (e) { toast(cmd === "plot_stop" ? `Stopp kam nicht an: ${e.message} Bitte das Gerät am Schalter ausschalten!` : e.message, 8000); }
    showRun(); watch();
  }
  function again() {                               // fertige Stifte abwählen, beim angefangenen ab der letzten Linie weiter
    const list = inOrder(last?.layers), i = list.findIndex(p => p.number === job.pen);
    list.slice(0, Math.max(0, i)).forEach(p => off.add(p.key));
    from = job.line; at("plFrom").value = from; job = null; showRun(); go("pruefen"); changed(0);
    toast("Blatt liegen lassen, Motoren stromlos schalten und den Kopf wieder genau an den Nullpunkt schieben.", 7000);
  }
  $("pillStop").onclick = () => control("plot_stop");
  $("pillOpen").onclick = () => show(job?.tool || "stift");
  if (DESKTOP) backend.call("plot_status", {}).then((s) => {         // Seite neu geladen, während ein Gerät arbeitet
    if (s.state && !["leer", "bereit"].includes(s.state) && !ENDED.includes(s.state)) { job = { ...s, tool: s.machine?.includes("laser") ? "laser" : "stift" }; showRun(); watch(); }
  }).catch(() => {});

  Settings.add({ id: "plotter", label: "Plotter", icon: "pen-tool", order: 60, text: "Dein Gerät und dein Bildschirm. Papier, Stifte und Linien stellst du im Bereich „Plotter“ ein und speicherst sie dort als Vorlage.",
    async build(el) {
      info ||= await backend.call("plot_options", {});
      for (const [kind, label, text] of [["stift", "Plotter", "Dieses Gerät ist im Bereich „Plotter“ vorausgewählt."], ["laser", "Laser", "Dieses Gerät ist beim Lasern vorausgewählt."]]) {
        const s = document.createElement("select");
        for (const m of info.machines.filter(m => m.tool === kind)) s.add(new Option(m.title, m.key));
        if (saved.last?.[kind]) s.value = saved.last[kind];
        s.onchange = () => { (saved.last ||= {})[kind] = s.value; store(); };
        el.append(Settings.row(label, text, s));
      }
      el.append(Settings.row("Bildschirm abgleichen", "Danach zeigt „Echte Größe“ jeden Millimeter so groß wie am Papier.", Settings.button("Mit einer Bankkarte abgleichen …", calibrate)));
    } });
  Areas.register("plotter", { open, close, opened });
  return { show };
})();
