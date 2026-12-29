/* plotart Studio – Verbindungen, zweiter Teil: Zeichenprogramme, Figma, Musik, Spiele, VS Code, LEDs.
   Füllt #connectWork (rechts, das offene Werk) und die Gruppen von Connect.setup (Einstellungen). Befehle: app_… (siehe plotart/apps/commands.py). */
const Apps = (() => {
  const nothing = { onVector() {}, onFile() {}, commands: () => [] };
  if (!DESKTOP) return nothing;
  const { part, setup, work } = Connect;
  const kit = (key, label) => `<button class="btn" data-kit="${key}">${label}</button><div class="vidmsg" data-out="${key}" role="status"></div>`;
  const KEEP = "plotart-verbinden";                 // Ports und Ziele, gelten beim nächsten Start wieder
  let status = null, kits = {};

  work.innerHTML = part("vector", "pen-tool", "Im Zeichenprogramm bearbeiten", "Inkscape, Illustrator, Affinity", `
      <ol class="steps"><li>Die Zeichnung öffnen. Jede Farbe oder benannte Ebene ist dort eine eigene Ebene.</li>
        <li>Formen verschieben, umfärben, löschen, dazuzeichnen und als SVG am selben Ort speichern.</li>
        <li>Die Änderungen erscheinen hier von selbst, die Regler funktionieren weiter.</li></ol>
      <div class="appbtns" data-out="programs"></div>
      <button class="btn wide" data-do="reveal" data-hint="Nur die Datei anlegen: Speichert die Zeichnung als SVG mit Ebenen und zeigt sie im Ordner. Für Programme, die hier nicht stehen.">Nur die Datei anlegen und zeigen</button>
      <div class="vidmsg" data-out="vector" role="status"></div>
      <div class="appbtns"><button class="btn small" data-do="fetch" data-hint="Änderungen jetzt holen: Liest die gespeicherte Datei aus dem Zeichenprogramm. Meistens passiert das von selbst.">Änderungen jetzt holen</button>
        <button class="btn small" data-do="reset" data-hint="Änderungen verwerfen: Die Zeichnung ist dann wieder so, wie der Code sie berechnet.">Änderungen verwerfen</button></div>`, "Öffnet dieses Werk als Vektorzeichnung in einem anderen Programm und holt zurück, was du dort änderst.") +
    `<button class="btn wide" data-do="copy" data-hint="Als Vektoren kopieren: Legt die Zeichnung in die Zwischenablage. In Figma mit Strg + V einfügen.">Als Vektoren kopieren (für Figma)</button>`;
  const groups = {
    music: part("music", "piano", "Ableton Live und Max", "Pegel, Tempo und Makros in beide Richtungen", `
      ${kit("ableton", "Skript für Ableton Live anlegen")}${kit("max", "Patch für Max anlegen")}`, "Die Lautstärke bewegt Regler, der Takt löst Formen aus, das Bild steuert Clips. Du brauchst Ableton Live oder Max auf diesem Computer.") +
    part("osc", "arrow-left-right", "Werte empfangen und senden (OSC)", "Für TouchOSC, Pure Data und alles andere mit OSC", `
      <div class="field"><label><span>Empfangen auf Port</span><input type="number" min="1024" max="65535" data-in="in" placeholder="aus" aria-label="Port zum Empfangen" data-hint="Empfangen auf Port: Hier hört plotart zu. Dieselbe Zahl trägst du im anderen Programm als Ziel-Port ein. Leer heißt aus."></label></div>
      <div class="field"><label><span>Senden an</span></label><input type="text" data-in="out" placeholder="127.0.0.1:9001, 127.0.0.1:9002" aria-label="Ziele zum Senden" data-hint="Senden an: Adresse und Port des anderen Programms. 127.0.0.1 ist dieser Computer. Mehrere Ziele trennt ein Beistrich."></div>
      <button class="btn" data-do="osc">Übernehmen</button>
      <div class="vidmsg" data-out="osc" role="status"></div>
      <p class="empty"><code>/regler/Name</code> mit einem Wert von 0 bis 1 bewegt den Regler mit diesem Namen. Jeden anderen Wert liest das Werk mit <code>osc("/adresse")</code>.</p>`, "OSC schickt einzelne Werte zwischen Programmen, etwa vom Handy oder von einem Musikprogramm. Die Skripte für Ableton und Max stellen die Ports von selbst ein."),
    design: part("figma", "shapes", "Figma", "Regler in Figma, Änderungen zurück", kit("figma", "Plugin für Figma anlegen"),
      "Zum Einfügen allein genügt rechts bei „Verbinden“ der Knopf „Als Vektoren kopieren“. Mit dem Plugin geht mehr: Regler in Figma bewegen, an derselben Stelle aktualisieren, Änderungen zurückschicken. Du brauchst die Desktop-App von Figma."),
    games: part("games", "gamepad-2", "Unity, Unreal, Godot", "Bild, 3D-Körper und Regler live in der Szene", `
      ${kit("unity", "Ordner für Unity anlegen")}${kit("unreal", "Skript für Unreal anlegen")}${kit("godot", "Projekt für Godot anlegen")}`, "Das Werk wird zur Oberfläche oder zum Körper in einer Spielwelt. Such dir die Engine aus, die du verwendest."),
    code: part("vscode", "code-xml", "VS Code", "Dort schreiben, Vorschau und Regler daneben", kit("vscode", "Erweiterung für VS Code anlegen"), "Für alle, die ihren Editor schon haben. Ohne Erweiterung geht es auch: Speichert ein anderes Programm die Datei, lädt plotart sie neu."),
    light: part("leds", "lightbulb", "Arduino, ESP32, LED-Streifen", "Über USB oder WLAN", `
      ${kit("arduino", "Programme für das Board anlegen")}
      <div class="field"><label><span>LED-Streifen</span></label><input type="text" data-in="leds" list="ledPorts" placeholder="usb:COM5 oder wled:192.168.1.50" aria-label="Ziel für leds()" data-hint="LED-Streifen: usb: und der Anschluss des Boards, oder wled: und die Adresse eines WLED-Geräts im WLAN."><datalist id="ledPorts"></datalist></div>
      <button class="btn" data-do="leds">Verbinden</button>
      <div class="vidmsg" data-out="leds" role="status"></div>
      <p class="empty">Im Code zeigt <code>leds([...])</code> eine Liste von Farben. Sensoren über WLAN brauchen den OSC-Empfang auf Port 9000 (oben bei Musik), im Code liest sie <code>sensor("licht")</code>.</p>`, "Ein kleines Board macht aus Farben Licht und aus Bewegung Werte. Du brauchst ein Arduino oder ESP32 oder ein fertiges WLED-Gerät."),
  };
  for (const [id, html] of Object.entries(groups)) setup.querySelector(`[data-group="${id}"]`).innerHTML = html;

  /** Rechts oder in den Einstellungen */
  const find = (css) => work.querySelector(css) || setup.querySelector(css), all = (css) => [...work.querySelectorAll(css), ...Object.keys(groups).flatMap((id) => [...setup.querySelector(`[data-group="${id}"]`).querySelectorAll(css)])];
  const out = (name) => find(`[data-out="${name}"]`), field = (name) => find(`[data-in="${name}"]`);
  const say = (name, text, err = false) => { const o = out(name); o.className = "vidmsg" + (err ? " err" : ""); o.textContent = text; };
  const remembered = () => { try { return JSON.parse(localStorage.getItem(KEEP)) || {}; } catch (e) { return {}; } };
  const remember = (x) => { try { localStorage.setItem(KEEP, JSON.stringify({ ...remembered(), ...x })); } catch (e) { /* privater Modus */ } };
  const onlyPython = () => { if (state.lang !== "python") throw new Error("Das geht mit Python-Skizzen."); };
  const payload = () => ({ ...sketchPayload(), name: fileStem() });

  // ---------------------------------------------------------------- Zustand
  function show(s) {
    status = s; kits = Object.fromEntries(s.kits.map((k) => [k.key, k]));
    out("programs").replaceChildren(...s.programs.map((p) => {
      const b = document.createElement("button");
      b.className = "btn"; b.disabled = !p.found; b.textContent = "In " + p.name.replace("Adobe ", "") + " öffnen";
      b.title = p.found ? "" : p.name + " ist auf diesem Computer nicht zu finden";
      b.onclick = () => openIn(p.key, b);
      return b;
    }));
    if (document.activeElement !== field("in")) field("in").value = s.osc_in || "";
    if (document.activeElement !== field("out")) field("out").value = s.osc_out || "";
    if (s.osc_in || s.osc_out) say("osc", (s.osc_in ? `Empfängt auf Port ${s.osc_in}` + (s.osc_count ? `, bisher ${s.osc_count} Nachrichten. ` : ", noch nichts gekommen. ") : "") + (s.osc_out ? `Sendet an ${s.osc_out}.` : ""));
    if (s.leds) { field("leds").value = s.leds.target; say("leds", s.leds.error || (s.leds.frames ? `${s.leds.count} LEDs, ${s.leds.frames} Bilder geschickt.` : "Verbunden. Die Skizze hat noch keine leds() geschickt."), !!s.leds.error); }
  }
  async function refresh() { try { show(await backend.call("app_status", {})); } catch (e) { say("vector", e.message, true); } }

  async function start() {                            // Ports vom letzten Mal, außer die Befehlszeile gibt andere vor
    await refresh();
    const r = remembered();
    try {
      if ((r.in || r.out) && status && !status.osc_in && !status.osc_out) show(await backend.call("app_osc", { in: r.in || 0, out: r.out || "" }));
    } catch (e) { say("osc", e.message, true); }
    if (r.leds) field("leds").value = r.leds;         // nicht von selbst verbinden: USB gehört vielleicht gerade der Arduino IDE
  }

  // ---------------------------------------------------------------- Zeichenprogramme
  const HINTS = {
    affinity: "Affinity speichert nicht als SVG: Datei > Exportieren > SVG wählen und diese Datei ersetzen. ",
    illustrator: "Beim Speichern als SVG unter „Objekt-IDs“ die Ebenennamen wählen. ",
  };
  async function openIn(program, button) {
    if (button) button.disabled = true;
    try {
      onlyPython();
      const r = await backend.call("app_vector_open", { ...payload(), program });
      out("vector").className = "vidmsg";
      out("vector").replaceChildren((r.started ? `${r.program} startet. ` : "Datei angelegt. ") + "Beim Speichern dort die Datei behalten:", Connect.copyRow(r.file));
      if (HINTS[program]) out("vector").append(HINTS[program]);
      if (r.backup) out("vector").append(`Eine ältere Fassung liegt daneben als ${r.backup}.`);
      if (state.animated) out("vector").append("Diese Skizze bewegt sich. Bearbeiten lässt sich ein Bild davon, zurück in die Skizze gehen Änderungen nur bei stehenden Bildern.");
    } catch (e) { say("vector", e.message, true); }
    if (button) button.disabled = false;
  }
  /** Änderungen sind da: apply_edits() ans Ende der Skizze setzen, wenn es noch fehlt, und neu zeichnen. */
  function take(m) {
    if (m.error) { UI.toast(m.error, 6000); say("vector", m.error, true); return; }
    const own = m.open ?? m.stem === stemOf(fileStem());
    const left = m.skipped ? ` ${m.skipped} ${m.skipped === 1 ? "Teil ließ" : "Teile ließen"} sich nicht übernehmen (Verläufe, neue Texte oder Bilder).` : "";
    say("vector", `Übernommen: ${m.summary}.${left}`);
    if (!own) { UI.toast(`Änderungen an „${m.stem}“ sind gespeichert (${m.summary}).`, 4000); return; }
    if (state.animated) { UI.toast("Eine bewegte Skizze kann keine Änderungen übernehmen.", 5000); return; }
    const line = `apply_edits("${m.edits}")`, code = getCode();
    const there = code.split("\n").some((l) => !l.trim().startsWith("#") && l.includes(line));
    if (!there && m.empty) { UI.toast("Keine Änderungen gefunden."); return; }
    if (!there) append(line, "Änderungen aus dem Zeichenprogramm, muss die letzte Zeile bleiben");
    run(0);
    UI.toast("Übernommen: " + m.summary + left, 3500);
  }
  function append(line, comment) {
    const text = (getCode().endsWith("\n") ? "" : "\n") + `\n${line}${comment ? "  # " + comment : ""}\n`;
    if (cm) cm.replaceRange(text, { line: cm.lastLine(), ch: cm.getLine(cm.lastLine()).length });      // bleibt rückgängig zu machen
    else { setCode(getCode() + text); }
  }
  const stemOf = (name) => name.replace(/[^\p{L}\p{N}_-]+/gu, "_").replace(/^_+|_+$/g, "").slice(0, 60) || "skizze";
  async function fetchNow() {
    try { onlyPython(); take(await backend.call("app_vector_fetch", { name: fileStem(), source: getCode() })); }
    catch (e) { say("vector", e.message, true); }
  }
  async function forget() {
    const name = `${stemOf(fileStem())}_aenderungen.json`;
    const lines = getCode().split("\n"), n = lines.findIndex((l) => l.includes(`apply_edits("${name}")`));
    if (n < 0) { say("vector", "Diese Skizze verwendet keine Änderungen."); return; }
    if (!await UI.ask({ title: "Änderungen verwerfen?", text: "Die Zeichnung ist dann wieder so, wie die Skizze sie berechnet. Die Datei bleibt als Sicherung im Ordner „daten“.", ok: "Verwerfen" })) return;
    try {
      await backend.call("app_vector_reset", { name: fileStem() });
      if (cm) cm.replaceRange("", { line: n, ch: 0 }, n < cm.lastLine() ? { line: n + 1, ch: 0 } : { line: n, ch: lines[n].length });
      else { lines.splice(n, 1); setCode(lines.join("\n")); }
      say("vector", "Verworfen."); run(0);
    } catch (e) { say("vector", e.message, true); }
  }
  async function copy() {
    try {
      onlyPython();
      const r = await backend.call("sketch_layered", sketchPayload());
      if (r.sketch_error) throw new Error(r.sketch_error.message);
      await navigator.clipboard.writeText(r.svg);
      UI.toast("Kopiert. In Figma mit Strg+V einfügen.");
    } catch (e) { UI.toast("Kopieren ging nicht: " + e.message, 5000); }
  }
  /** Eine fremde Zeichnung aus Figma liegt jetzt im Ordner „daten“. */
  function file(m) {
    refreshAssets();
    UI.toast(`„${m.file}“ aus ${m.from === "figma" ? "Figma" : m.from} ist da.`, 8000,
      state.lang === "python" ? { label: "In die Skizze", fn: () => { append(`draw_svg("${m.file}", 0, 0)`); run(0); } } : null);
  }

  // ---------------------------------------------------------------- Ordner, OSC, LEDs
  async function makeKit(b) {
    const key = b.dataset.kit;
    b.disabled = true; say(key, "");
    try {
      const r = await backend.call("app_kit", { program: key }), list = document.createElement("ol");
      list.className = "steps";
      list.append(...r.steps.map((s) => { const li = document.createElement("li"); li.textContent = s; return li; }));
      out(key).append("Angelegt:", Connect.copyRow(r.folder), list);
      if (r.kept.length) out(key).append(`Nicht überschrieben, weil schon bearbeitet: ${r.kept.join(", ")}`);
      const port = { ableton: "127.0.0.1:9001", max: "127.0.0.1:9002" }[key];
      if (kits[key] && kits[key].needs === "osc") {
        const now = field("out").value.trim(), to = !port || now.includes(port) ? now : now ? `${now}, ${port}` : port;
        await setOsc(field("in").value || 9000, to);
      }
    } catch (e) { say(key, e.message, true); }
    b.disabled = false;
  }
  async function setOsc(port, to) {
    show(await backend.call("app_osc", { in: parseInt(port, 10) || 0, out: to }));
    if (!status.osc_in && !status.osc_out) say("osc", "Ausgeschaltet.");
    remember({ in: status.osc_in, out: status.osc_out });
  }
  async function setLeds() {
    const target = field("leds").value.trim();
    say("leds", target ? "Verbinde …" : "");
    try { show(await backend.call("app_leds", { target })); remember({ leds: target }); if (!target) say("leds", "Getrennt."); }
    catch (e) { say("leds", e.message, true); }
  }

  const click = (name, fn) => { find(`[data-do="${name}"]`).onclick = fn; };
  click("reveal", (e) => openIn("", e.currentTarget)); click("fetch", fetchNow); click("reset", forget); click("copy", copy);
  click("osc", () => setOsc(field("in").value, field("out").value).catch((e) => say("osc", e.message, true)));
  click("leds", setLeds);
  for (const b of all("[data-kit]")) b.onclick = () => makeKit(b);
  for (const d of all("details")) d.addEventListener("toggle", () => {
    if (!d.open) return;
    refresh();
    if (d.dataset.part === "leds") backend.call("app_ports", {}).then((r) => {
      find("#ledPorts").replaceChildren(...r.ports.map((p) => new Option(p.name || p.port, "usb:" + p.port)));
    }).catch(() => {});                               // ohne pyserial: von Hand eintragen
  });
  start();

  const go = (key) => () => Connect.open(key);
  return {
    onVector: take, onFile: file,
    commands: () => state.lang !== "python" ? [] : [
      { label: "In Inkscape, Illustrator oder Affinity bearbeiten", icon: "pen-tool", fn: go("vector"), words: "ebenen svg vektor verbinden" },
      { label: "Zeichnung als Vektoren kopieren", icon: "copy", fn: copy, words: "figma svg zwischenablage" },
      { label: "Mit Figma verbinden", icon: "arrow-left-right", fn: go("figma"), words: "plugin vektor" },
      { label: "Mit Ableton Live oder Max verbinden", icon: "arrow-left-right", fn: go("music"), words: "musik osc midi pegel makro" },
      { label: "Werte über OSC empfangen und senden", icon: "arrow-left-right", fn: go("osc"), words: "touchosc pure data port" },
      { label: "Mit Unity, Unreal oder Godot verbinden", icon: "arrow-left-right", fn: go("games"), words: "spiele engine 3d textur" },
      { label: "In VS Code schreiben", icon: "code-xml", fn: go("vscode"), words: "erweiterung editor" },
      { label: "Mit Arduino, ESP32 oder LED-Streifen verbinden", icon: "lightbulb", fn: go("leds"), words: "wled neopixel sensor usb" },
    ],
  };
})();
