/* plotart Studio – Verbindungen zu anderen Programmen.
   Rechts im Bereich „Verbinden“ (box) steht, wer verbunden ist und was sich mit dem offenen Werk tun lässt.
   Alles zum Einrichten (setup) steht in den Einstellungen, Abschnitt „Verbindungen“; rahmen.js hängt es dort ein.
   apps.js füllt die Gruppen und #connectWork. Befehle: live_status und live_kit. */
const Connect = (() => {
  const box = document.getElementById("panel-connect"), setup = document.createElement("div");
  const icon = (name, cls = "ic") => `<svg class="${cls}"><use href="icons.svg#${name}"/></svg>`;
  /** Ein Programm zum Aufklappen. why: wofür und was man dazu braucht, in ein, zwei Sätzen */
  const part = (key, ic, title, sub, body, why = "") => `<details class="exp" name="connect" data-part="${key}" data-hint="${title}: ${why || sub}"><summary>${icon(ic)}<b>${title}</b><small>${sub}</small>${icon("chevron-down", "ic chev")}</summary><div>${why ? `<p class="why">${why}</p>` : ""}${body}</div></details>`;
  const group = (id, title, text) => `<h2>${title}</h2><p class="empty">${text}</p><div data-group="${id}"></div>`;

  setup.className = "connectset";
  setup.innerHTML = `
    <div class="connected" data-out="clients" role="status"></div>
    <details class="how"><summary>So funktioniert eine Verbindung</summary><div>
      <p>plotart rechnet das Bild, das andere Programm zeigt es oder verändert es. Beide reden dabei direkt auf deinem Computer miteinander, ohne Internet und ohne Konto.</p>
      <p>Das Einrichten machst du <b>einmal</b> je Programm: plotart legt einen Ordner mit fertigen Dateien an, du öffnest sie im anderen Programm. Danach verbindet es sich von selbst, sobald plotart läuft.</p>
      <p>Verbundene Programme sehen Bild und Regler des offenen Werks und können Regler bewegen. <b>Code ausführen oder Dateien lesen können sie nicht.</b></p></div></details>
    ${group("live", "Bild und Regler live", "Für Projektionen, Konzerte und Installationen: Das Bild läuft im anderen Programm mit, die Regler funktionieren in beide Richtungen.")}
    ${group("music", "Musik", "Ton steuert das Bild, oder das Bild steuert den Ton.")}
    ${group("design", "Gestaltung", "Zeichnungen als bearbeitbare Vektoren weitergeben und Änderungen zurückholen.")}
    ${group("games", "Spiele und 3D", "Bilder und Körper aus plotart in einer Spielwelt verwenden.")}
    ${group("code", "Code", "In einem anderen Editor schreiben und hier zuschauen.")}
    ${group("light", "Licht und Sensoren", "LED-Streifen leuchten in den Farben des Werks, Sensoren bewegen es.")}
    ${group("access", "Zugang", "Wer sich verbinden darf und unter welcher Adresse.")}`;
  setup.querySelector('[data-group="live"]').innerHTML = part("cables", "workflow", "cables", "Bild, Regler, Linien und 3D", `
      <ol class="steps"><li>Ordner anlegen. Darin liegen fünf fertige Patches und die Bausteine.</li>
        <li>In cables „Open patch“ wählen und <b>1-bild.cables</b> öffnen.</li>
        <li>Das Bild des offenen Werks läuft dort sofort mit.</li></ol>
      <button class="btn primary" data-kit="cables">Ordner für cables anlegen</button>
      <div class="vidmsg" data-out="cables"></div>`, "cables verbindet Bausteine zu bewegten Bildern im Browser. Du brauchst das kostenlose Programm „cables standalone“ oder ein Konto auf cables.gl.") +
    part("touchdesigner", "blocks", "TouchDesigner", "Bild, Regler, Linien und 3D", `
      <ol class="steps"><li>Skript anlegen und den Befehl kopieren.</li>
        <li>In TouchDesigner im Menü <b>Dialogs</b> den <b>Textport</b> öffnen (oder F4), einfügen, Enter.</li>
        <li>Der Baustein „plotart“ erscheint und verbindet sich selbst.</li></ol>
      <button class="btn primary" data-kit="touchdesigner">Skript für TouchDesigner anlegen</button>
      <div class="vidmsg" data-out="touchdesigner"></div>`, "TouchDesigner steuert Projektionen, Bühnenbilder und Installationen. Du brauchst es auf diesem Computer, die kostenlose Fassung genügt.");
  setup.querySelector('[data-group="access"]').innerHTML = `
    <div class="setrow"><div><b>Patches auf der Website cables.gl zulassen</b><small>Normalerweise dürfen sich nur Programme auf diesem Computer verbinden. Eingeschaltet darf es auch ein Patch, der im Browser auf cables.gl läuft. Gilt, bis plotart beendet wird.</small></div>
      <input type="checkbox" role="switch" data-do="web" aria-label="Patches auf der Website cables.gl zulassen"></div>
    <div class="setrow" data-hint="Adresse: Hierhin verbindet sich ein eigenes Programm. Die fertigen Dateien oben kennen sie schon."><div><b>Adresse</b><small>Nur für eigene Programme nötig (WebSocket). Die fertigen Dateien oben kennen sie schon. Der Aufbau der Nachrichten steht in docs/live-verbindung.md.</small></div>
      <input type="text" readonly data-out="url" aria-label="Adresse"></div>
    <div class="setrow" data-out="tokenField" hidden data-hint="Zugangs-Token: Ein Kennwort für Geräte im selben Netz. Gib es nur an, wem du vertraust."><div><b>Zugangs-Token</b><small>plotart ist im Netzwerk freigegeben. Andere Geräte brauchen dieses Kennwort.</small></div>
      <input type="text" readonly data-out="token" aria-label="Zugangs-Token"></div>`;

  box.innerHTML = `
    <div class="panelhead"><h2>Verbinden</h2></div>
    <div class="connected" data-out="clients" role="status"></div>
    <div id="connectWork"></div>
    <h3>Einrichten</h3>
    <p class="empty">Einmal je Programm, danach verbindet es sich von selbst.</p>
    <div class="setlinks"></div>
    <p class="empty">Im Modus „Interaktiv“ (Taste I) zeigen Studio und verbundene Programme denselben Moment. Sonst läuft das Werk für sie im Hintergrund weiter.</p>`;
  for (const [key, ic, label, hint] of [["cables", "workflow", "cables", "Bild und Regler live in cables"], ["touchdesigner", "blocks", "TouchDesigner", "Bild und Regler live in TouchDesigner"],
    ["music", "piano", "Ableton Live und Max", "Musik steuert das Bild und umgekehrt"], ["figma", "shapes", "Figma", "Vektoren einsetzen, Änderungen zurückholen"], ["games", "gamepad-2", "Unity, Unreal, Godot", "Bild und 3D-Körper für Spiele"],
    ["vscode", "code-xml", "VS Code", "Dort schreiben, hier zuschauen"], ["leds", "lightbulb", "LEDs, Arduino, ESP32", "Licht und Sensoren"]]) {
    const b = document.createElement("button"); b.type = "button"; b.className = "item"; b.dataset.hint = `${label}: ${hint}. Öffnet die Einstellungen zum Einrichten.`;
    b.innerHTML = `${icon(ic)}<span>${label}</span>`; b.onclick = () => open(key); box.querySelector(".setlinks").append(b);
  }

  const out = (name) => setup.querySelector(`[data-out="${name}"]`);
  const WANTS = { image: "Bild", lines: "Linien", mesh: "3D", osc: "Werte" };

  /** Text mit Knopf zum Kopieren. Alles über textContent, denn Pfade und Namen kommen von außen. */
  function copyRow(text) {
    const row = document.createElement("div"), code = document.createElement("code"), b = document.createElement("button");
    row.className = "copyrow"; code.textContent = text; b.className = "btn small"; b.textContent = "Kopieren";
    b.onclick = async () => {
      try { await navigator.clipboard.writeText(text); b.textContent = "Kopiert"; }
      catch (e) { getSelection().selectAllChildren(code); b.textContent = "Strg+C drücken"; }
      setTimeout(() => { b.textContent = "Kopieren"; }, 2000);
    };
    row.append(code, b);
    return row;
  }

  async function refresh() {
    if (!DESKTOP) return;
    let s;
    try { s = await backend.call("live_status", {}); }
    catch (e) { for (const c of [box, setup]) c.querySelector(".connected").textContent = e.message; return; }
    show(s);
  }
  function show(s) {
    for (const list of [box, setup].map((c) => c.querySelector(".connected"))) {
      list.replaceChildren(...s.clients.map((c) => {
        const p = document.createElement("p"), b = document.createElement("b"), small = document.createElement("small");
        b.textContent = c.name; small.textContent = c.wants.map((w) => WANTS[w] || w).join(", ") || "nur Steuerung";
        p.append(b, small);
        return p;
      }));
      if (!s.clients.length) list.textContent = "Gerade ist kein Programm verbunden.";
      list.classList.toggle("on", s.clients.length > 0);
    }
    const badge = document.getElementById("connectCount");
    badge.textContent = s.clients.length || "";
    setup.querySelector('[data-do="web"]').checked = s.web;
    const host = ["localhost", "[::1]"].includes(location.hostname) ? "127.0.0.1" : location.hostname;
    out("url").value = `ws://${host}:${s.port}`;
    out("tokenField").hidden = !s.token; out("token").value = s.token;
  }

  setup.querySelector('[data-do="web"]').onchange = async (e) => {
    try { show(await backend.call("live_status", { web: e.target.checked })); }
    catch (err) { e.target.checked = !e.target.checked; UI.toast(err.message, 5000); }
  };
  for (const b of setup.querySelectorAll("[data-kit]")) b.onclick = async () => {
    const msg = out(b.dataset.kit);
    b.disabled = true; msg.className = "vidmsg"; msg.textContent = "";
    try {
      const r = await backend.call("live_kit", { program: b.dataset.kit });
      msg.append(r.command ? "Befehl für den Textport:" : "Angelegt:", copyRow(r.command || r.open));
      if (r.kept.length) msg.append(`Nicht überschrieben, weil schon bearbeitet: ${r.kept.join(", ")}`);
    } catch (e) { msg.className = "vidmsg err"; msg.textContent = e.message; }
    b.disabled = false;
  };
  /** Ein Programm zeigen: Was das offene Werk betrifft, steht rechts, das Einrichten in den Einstellungen */
  function open(key) {
    const work = box.querySelector(`[data-part="${key}"]`);
    if (work) { Areas.go("arbeiten"); UI.panel("connect"); work.open = true; }
    else {
      Settings.open("verbindungen");
      const d = setup.querySelector(`[data-part="${key}"]`);
      if (d) { d.open = true; d.scrollIntoView({ block: "center" }); }
    }
    refresh();
  }
  document.querySelector('.rail [data-panel="connect"]').addEventListener("click", refresh);
  refresh();
  return { refresh, open, copyRow, part, setup, work: box.querySelector("#connectWork") };
})();
