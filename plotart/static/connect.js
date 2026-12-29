/* plotart Studio – Bereich „Verbinden“: Live-Verbindung zu cables und TouchDesigner.
   Zeigt, wer verbunden ist, und legt die Dateien für beide Programme an (Befehle live_status und live_kit). */
const Connect = (() => {
  const box = document.getElementById("panel-connect");
  const icon = (name, cls = "ic") => `<svg class="${cls}"><use href="icons.svg#${name}"/></svg>`;
  const part = (key, ic, title, sub, body) => `<details class="exp" name="connect" data-part="${key}"><summary>${icon(ic)}<b>${title}</b><small>${sub}</small>${icon("chevron-down", "ic chev")}</summary><div>${body}</div></details>`;

  box.innerHTML = `
    <div class="panelhead"><h2>Verbinden</h2><button class="btn small" data-do="refresh">${icon("rotate-ccw")}Aktualisieren</button></div>
    <div class="connected" data-out="clients" role="status"></div>
    ${part("cables", "workflow", "cables", "Bild, Regler, Linien und 3D", `
      <ol class="steps"><li>Ordner anlegen. Darin liegen fünf fertige Patches und die Bausteine.</li>
        <li>In cables „Open patch“ wählen und <b>1-bild.cables</b> öffnen.</li>
        <li>Das Bild dieser Skizze läuft dort sofort mit.</li></ol>
      <button class="btn primary wide" data-kit="cables">Ordner für cables anlegen</button>
      <div class="vidmsg" data-out="cables"></div>
      <label class="check"><input type="checkbox" data-do="web"> Auch Patches auf der Website cables.gl zulassen</label>
      <p class="empty">Ohne diesen Schalter dürfen sich nur Programme auf diesem Computer verbinden. Er gilt, bis plotart beendet wird.</p>`)}
    ${part("touchdesigner", "blocks", "TouchDesigner", "Bild, Regler, Linien und 3D", `
      <ol class="steps"><li>Skript anlegen und den Befehl kopieren.</li>
        <li>In TouchDesigner im Menü <b>Dialogs</b> den <b>Textport</b> öffnen (oder F4), einfügen, Enter.</li>
        <li>Der Baustein „plotart“ erscheint und verbindet sich selbst.</li></ol>
      <button class="btn primary wide" data-kit="touchdesigner">Skript für TouchDesigner anlegen</button>
      <div class="vidmsg" data-out="touchdesigner"></div>`)}
    ${part("address", "globe", "Andere Programme", "Adresse und Token", `
      <div class="field"><label><span>Adresse (WebSocket)</span></label><input type="text" readonly data-out="url" aria-label="Adresse"></div>
      <div class="field" data-out="tokenField" hidden><label><span>Zugangs-Token</span></label><input type="text" readonly data-out="token" aria-label="Zugangs-Token"></div>
      <p class="empty">Verbundene Programme sehen Bild und Regler der offenen Skizze. Code ausführen können sie nicht. Wie die Nachrichten aussehen, steht in docs/live-verbindung.md.</p>`)}
    <div id="connectApps"></div>
    <p class="empty">Im Modus „Interaktiv“ (Taste I) zeigen Studio und verbundene Programme denselben Moment. Sonst läuft die Skizze für sie im Hintergrund weiter.</p>`;

  const out = (name) => box.querySelector(`[data-out="${name}"]`);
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
    catch (e) { out("clients").textContent = e.message; return; }
    show(s);
  }
  function show(s) {
    const list = out("clients");
    list.replaceChildren(...s.clients.map((c) => {
      const p = document.createElement("p"), b = document.createElement("b"), small = document.createElement("small");
      b.textContent = c.name; small.textContent = c.wants.map((w) => WANTS[w] || w).join(", ") || "nur Steuerung";
      p.append(b, small);
      return p;
    }));
    if (!s.clients.length) list.textContent = "Noch kein Programm verbunden.";
    list.classList.toggle("on", s.clients.length > 0);
    const badge = document.getElementById("connectCount");
    badge.textContent = s.clients.length || "";
    box.querySelector('[data-do="web"]').checked = s.web;
    const host = ["localhost", "[::1]"].includes(location.hostname) ? "127.0.0.1" : location.hostname;
    out("url").value = `ws://${host}:${s.port}`;
    out("tokenField").hidden = !s.token; out("token").value = s.token;
  }

  box.querySelector('[data-do="refresh"]').onclick = refresh;
  box.querySelector('[data-do="web"]').onchange = async (e) => {
    try { show(await backend.call("live_status", { web: e.target.checked })); }
    catch (err) { e.target.checked = !e.target.checked; out("cables").className = "vidmsg err"; out("cables").textContent = err.message; }
  };
  for (const b of box.querySelectorAll("[data-kit]")) b.onclick = async () => {
    const msg = out(b.dataset.kit);
    b.disabled = true; msg.className = "vidmsg"; msg.textContent = "";
    try {
      const r = await backend.call("live_kit", { program: b.dataset.kit });
      msg.append(r.command ? "Befehl für den Textport:" : "Angelegt:", copyRow(r.command || r.open));
      if (r.kept.length) msg.append(`Nicht überschrieben, weil schon bearbeitet: ${r.kept.join(", ")}`);
    } catch (e) { msg.className = "vidmsg err"; msg.textContent = e.message; }
    b.disabled = false;
  };
  function open(key) {
    UI.panel("connect");
    for (const d of box.querySelectorAll("details")) d.open = d.dataset.part === key;
    refresh();
  }
  document.querySelector('.rail [data-panel="connect"]').addEventListener("click", refresh);
  refresh();
  return { refresh, open, copyRow };
})();
