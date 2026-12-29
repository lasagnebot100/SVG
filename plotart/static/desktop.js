/* Das Studio als Windows-Programm (plotart/desktop.py, desktop/host/): Updates, Ordner, Pakete, Schließen.
   Im Browser und in der Web-App bleibt alles hier still. Mit plotart.exe spricht die Seite über kurze Wörter:
   „closing“, „quit“, „stay“, „install“, „folder“ hinaus, „close“ herein. */
const Desktop = (() => {
  const host = window.chrome?.webview;
  const send = (word) => host?.postMessage(word);
  let info = null, news = null, leaving = false, busy = false;
  const on = () => !!info?.app;
  const wait = (ms) => new Promise(r => setTimeout(r, ms));

  async function start() {
    try { info = await backend.call("desktop_info", {}); } catch (e) { return; }
    if (!on()) return;
    // anderer Skizzen-Ordner als beim letzten Mal: die offene Datei gehört noch zum alten
    const KEY = "plotart-skizzen-ordner", before = localStorage.getItem(KEY);
    if (before && before !== info.skizzen) { state.file = null; state.savedSource = null; updateFileLabel(); persist(); toast(`Skizzen-Ordner: ${info.skizzen}`, 5000); }
    localStorage.setItem(KEY, info.skizzen);
    if (typeof Settings !== "undefined") Settings.add({ id: "app", label: "plotart", icon: "folder", order: 90, text: "Updates und Ordner", build });
    host?.addEventListener("message", (e) => { if (e.data === "close") close(); });
    const b = document.createElement("button");
    b.id = "newsUpdate"; b.className = "btn"; b.textContent = "Nach Updates suchen"; b.onclick = () => { $("news").close(); look(true); };
    $("newsClose").before(b);
    opened();
    setTimeout(() => look(false), 4000); setInterval(() => look(false), 6 * 3600e3);
  }

  // ---------------------------------------------------------------- Updates
  async function look(asked) {
    if (busy) return;
    let r;
    try { r = await backend.call("desktop_update_check", {}); } catch (e) { if (asked) toast(e.message, 5000); return; }
    news = r.newer ? r : null;
    showButton();
    if (!asked) return;
    if (news) install(); else toast(`Version ${r.current} ist die neueste`, 4000);
  }
  function showButton() {
    let b = $("appUpdate");
    if (!news) { b?.remove(); return; }
    if (!b) { b = document.createElement("button"); b.id = "appUpdate"; b.onclick = install; $("version").before(b); }
    b.textContent = `Update auf ${news.latest}`; b.title = news.title;
  }
  async function install() {
    if (busy || !news) return;
    if (!await ask({ title: `Version ${news.latest} installieren?`, text: `${news.title.replace(/^[\d.]+ – /, "")}. Der Download hat ${fmtBytes(news.bytes)}, danach startet plotart neu. ` +
      "Deine Skizzen und die offene Skizze bleiben, wie sie sind.", ok: "Jetzt aktualisieren", cancel: "Später" })) return;
    if (!await follow("desktop_update_load", {}, (t) => t.total ? `Update wird geladen: ${Math.round(100 * t.done / t.total)} %` : "Update wird geladen …")) return;
    if (await ready("Trotzdem aktualisieren")) { leaving = true; toast("plotart startet gleich neu …", 60000); send("install"); }
  }
  // startet eine Aufgabe im Hintergrund und zeigt den Fortschritt; das Ergebnis, wenn sie geklappt hat, sonst false
  async function follow(cmd, body, text) {
    if (busy) { toast("Es läuft gerade schon ein Download"); return false; }
    busy = true;
    try {
      let t = await backend.call(cmd, body);
      while (t.state === "running") {
        toast(text(t), 5000);
        await wait(400);
        t = await backend.call("desktop_task", {}).catch((e) => ({ state: "error", error: e.message }));
      }
      if (t.state !== "done") throw new Error(t.error || "Unbekannter Fehler");
      return t;
    } catch (e) { toast(e.message, 8000); return false; } finally { busy = false; }
  }

  // ---------------------------------------------------------------- Schließen
  // Ungespeichertes ist kein Grund zu fragen: Beim nächsten Start ist es wieder da. Nur was gerade läuft, ginge verloren.
  async function ready(yes) {
    const [plot, jobs] = await Promise.all([backend.call("plot_status", {}).catch(() => ({})), backend.call("export_list", {}).catch(() => ({}))]);
    if (["verbinden", "läuft", "pausiert", "stiftwechsel"].includes(plot.state) &&
        !await ask({ title: "Das Gerät zeichnet noch", text: "Beim Beenden wird es gestoppt, die Zeichnung bleibt unfertig.", ok: yes })) return false;
    const n = (jobs.jobs || []).filter(j => j.state === "running").length;
    if (n && !await ask({ title: n === 1 ? "Ein Export läuft noch" : `${n} Exporte laufen noch`, text: "Beim Beenden wird er abgebrochen.".replace("wird er", n === 1 ? "wird er" : "werden sie"), ok: yes })) return false;
    persist();
    await Promise.race([Werkbank.backupNow(), wait(2000)]);
    return true;
  }
  let asking = false;
  async function close() {
    send("closing");                                        // sonst fragt plotart.exe nach ein paar Sekunden selbst
    if (asking) return;
    asking = true;
    try { if (await ready("Trotzdem beenden")) { leaving = true; send("quit"); } else send("stay"); } finally { asking = false; }
  }

  // ---------------------------------------------------------------- Projektdatei per Doppelklick
  async function opened() {
    try {
      for (;;) {
        const r = await backend.call("desktop_opened", {});
        if (!r.name) return;
        await Werkbank.openProject(new File([Uint8Array.from(atob(r.data), c => c.charCodeAt(0))], r.name));
      }
    } catch (e) { toast("Projekt nicht geöffnet: " + e.message, 5000); }
  }

  // ---------------------------------------------------------------- Ordner und Pakete
  const show = (what) => backend.call("desktop_show", { what }).catch(e => toast(e.message, 5000));
  async function changeFolder() {
    if (await ready("Trotzdem wechseln")) { leaving = true; send("folder"); setTimeout(() => { leaving = false; }, 1000); }
  }
  // Mit den neuen Einstellungen stehen Ordner und Updates dort (Abschnitt „plotart“), sonst im Datei-Menü
  const items = () => on() ? ["-", { label: "Skizzen-Ordner öffnen", icon: "folder-open", fn: () => show("skizzen") },
    { label: "Anderer Skizzen-Ordner …", icon: "folder", fn: changeFolder },
    { label: "Exporte öffnen", icon: "download", fn: () => show("exporte") }] : [];
  const fileItems = () => typeof Settings === "undefined" ? items() : [];
  function build(el) {
    el.classList.add("su");
    el.innerHTML = `<ul class="su-list">
      <li class="su-row"><div><b>Version ${esc(info.version)}</b><p>${news ? `Version ${esc(news.latest)} ist da.` : "Neue Versionen meldet plotart von selbst."}</p></div><div class="su-acts"><button class="btn small" data-do="update" data-hint="Updates: sucht auf GitHub nach einer neuen Version und installiert sie auf Wunsch">Nach Updates suchen</button></div></li>
      <li class="su-row"><div><b>Skizzen</b><p>${esc(info.skizzen)}</p></div><div class="su-acts"><button class="btn small" data-do="skizzen" data-hint="Skizzen-Ordner öffnen: zeigt deine Skizzen im Explorer">Öffnen</button><button class="btn small" data-do="wechseln" data-hint="Anderer Ordner: plotart startet mit den Skizzen aus dem gewählten Ordner neu">Anderer Ordner …</button></div></li>
      <li class="su-row"><div><b>Exporte</b><p>${esc(info.exporte)}</p></div><div class="su-acts"><button class="btn small" data-do="exporte" data-hint="Exporte öffnen: zeigt fertige Bilder und Videos im Explorer">Öffnen</button></div></li></ul>`;
    const acts = { update: () => look(true), skizzen: () => show("skizzen"), wechseln: changeFolder, exporte: () => show("exporte") };
    el.querySelectorAll("[data-do]").forEach(b => { b.onclick = acts[b.dataset.do]; });
  }
  const commands = () => on() ? [...items().slice(1).map(i => ({ ...i, words: "windows explorer ordner" })),
    { label: "Nach Updates suchen", icon: "sparkles", fn: () => look(true), words: "version aktualisieren neu" }] : [];
  return { start, opened, fileItems, commands, follow, app: on, leaving: () => leaving };
})();
