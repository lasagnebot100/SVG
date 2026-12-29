/* plotart Studio – der Rahmen: Bereiche (Start, Kurse, Arbeiten, Plotter, Einstellungen) und die Einstellungen.
   Areas.go("plotter") wechselt, Areas.go("einstellungen/verbindungen") öffnet einen Abschnitt; die Adresse geht mit (#plotter).
   Areas.register("plotter", { open(sub), close() }) meldet einen Bereich an, sein Behälter ist #areaPlotter.
   Settings.add({ id, label, icon, text, order, build(el), show(el) }) meldet einen Abschnitt der Einstellungen an.
   „Arbeiten“ bleibt immer aufgebaut, die anderen Bereiche liegen darüber: Nichts wird neu geladen, nichts geht verloren. */
const Areas = (() => {
  const $ = (id) => document.getElementById(id);
  const NAMES = { start: "areaStart", kurse: "areaKurse", arbeiten: null, plotter: "areaPlotter", einstellungen: "areaEinstellungen" };
  const pages = {};
  let now = "arbeiten", sub = "", last = "arbeiten", resume = false, begun = false;

  /** Solange ein Bereich noch keine eigene Seite hat, führt sein Knopf an die Stelle im Studio, wo es das heute gibt */
  const FALLBACK = { plotter: () => openExport("exPlot") };

  function register(id, page) { pages[id] = page; if (now === id) page.open?.(sub); }
  function go(target, rest) {
    let [id, ...more] = String(target).split("/");
    const to = rest ?? more.join("/");
    if (!(id in NAMES)) id = "start";
    if (!pages[id] && FALLBACK[id]) { go("arbeiten"); FALLBACK[id](); return; }
    if (id === now) { if (to !== sub) { sub = to; pages[id]?.open?.(sub); address(); } return; }
    UI.closeMenu(); UI.closeGallery();
    pages[now]?.close?.();
    if (now === "arbeiten" && state.animated && !live.on && anim.playing) { resume = true; setPlaying(false); }      // verdeckt nicht weiterrechnen
    if (now !== "einstellungen") last = now;
    now = id; sub = to;
    document.body.dataset.area = id;
    for (const [k, el] of Object.entries(NAMES)) if (el) $(el).hidden = k !== id;
    $("areaArbeiten").inert = id !== "arbeiten";
    mark();
    if (id === "arbeiten") { dispatchEvent(new Event("resize")); if (cm) cm.refresh(); if (resume) { resume = false; setPlaying(true); } }
    else if (document.activeElement && $("areaArbeiten").contains(document.activeElement)) document.activeElement.blur();
    pages[id]?.open?.(sub);
    address();
  }
  function mark() {
    for (const b of document.querySelectorAll("[data-go]")) {
      if (b.dataset.go === now) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
    }
  }
  function address() {
    const want = "#" + now + (sub ? "/" + sub : "");
    if (location.hash !== want) history.replaceState(null, "", location.pathname + location.search + want);
  }
  addEventListener("hashchange", () => { const h = decodeURIComponent(location.hash.slice(1)); if (h) go(h); });
  /** Tastenkürzel von „Arbeiten“ gelten nur dort. Suchen und Hilfe gehen überall. */
  function blocks(e) {
    if (now === "arbeiten") return false;
    const k = e.key.toLowerCase();
    return !((e.ctrlKey || e.metaKey) && k === "k" || k === "f1" || k === "escape");
  }
  /** Verdeckt spielt keine Animation: Sie läuft weiter, sobald „Arbeiten“ wieder zu sehen ist */
  function waits() { if (now === "arbeiten" || live.on) return false; resume = true; return true; }
  /** Ein anderes Werk ist offen (Werke.fresh): zeigen, außer der Bereich arbeitet selbst mit dem Werk */
  function opened() { if (begun && now !== "plotter") go("arbeiten"); }
  const back = () => go(last === "einstellungen" ? "arbeiten" : last);

  /** Nach dem Laden: Adresse, sonst die Startseite, wenn sie nicht abgeschaltet ist */
  function begin(saved) {
    document.body.dataset.area = now; mark();
    const h = decodeURIComponent(location.hash.slice(1));
    if (h.split("/")[0] in NAMES) go(h);
    else if (Extras.store("plotart-startseite") !== false) go("start");
    else address();
    begun = true; Start.ready(saved); Learn.take();
  }
  for (const b of document.querySelectorAll("[data-go]")) b.addEventListener("click", () => b.dataset.go === "einstellungen" && now === "einstellungen" ? back() : go(b.dataset.go));
  return { go, back, begin, register, blocks, waits, opened, get current() { return now; }, get last() { return last; } };
})();

const Settings = (() => {
  const $ = (id) => document.getElementById(id), { esc, icon } = UI;
  const list = [];
  let open = null;
  function add(section) {
    const old = list.findIndex(s => s.id === section.id);
    if (old >= 0) list.splice(old, 1);
    list.push({ order: 50, icon: "settings-2", text: "", ...section });
    list.sort((a, b) => a.order - b.order);
    if (Areas.current === "einstellungen") show(open);
  }
  function show(id) {
    const s = list.find(x => x.id === id) || list[0];
    if (!s) return;
    const changed = open !== s.id;
    open = s.id;
    const nav = $("setNav"); nav.replaceChildren();
    for (const x of list) {
      const b = document.createElement("button"); b.className = "item"; b.type = "button"; b.setAttribute("aria-current", x === s ? "true" : "false");
      b.innerHTML = `${icon(x.icon)}<span>${esc(x.label)}</span>`; b.dataset.hint = `${x.label}: ${x.text}`;
      b.onclick = () => Areas.go("einstellungen", x.id); nav.append(b);
    }
    if (!s.el) {                                            // erst beim ersten Öffnen aufbauen
      s.el = document.createElement("section"); s.el.className = "setpage"; s.el.id = "set-" + s.id;
      s.el.innerHTML = `<h1>${esc(s.label)}</h1>${s.text ? `<p class="lead">${esc(s.text)}</p>` : ""}<div class="setbody"></div>`;
      s.build(s.el.lastChild);
    }
    if ($("setMain").firstChild !== s.el) $("setMain").replaceChildren(s.el);
    if (changed) $("setMain").scrollTop = 0;
    s.show?.(s.el.lastChild);
    UI.nameButtons(s.el);
  }
  const go = (id) => Areas.go("einstellungen", id || open || "");
  Areas.register("einstellungen", { open: (sub) => show(sub || open) });

  // ---------------------------------------------------------------- Bausteine für Abschnitte
  /** Eine Zeile: links Name und Erklärung, rechts das Bedienelement */
  function row(label, text, control) {
    const d = document.createElement("div"); d.className = "setrow";
    d.innerHTML = `<div><b>${esc(label)}</b>${text ? `<small>${esc(text)}</small>` : ""}</div>`;
    if (control) { d.append(control); if (!control.dataset.hint) control.dataset.hint = `${label}: ${text}`; if (!control.getAttribute("aria-label") && !control.textContent) control.setAttribute("aria-label", label); }
    return d;
  }
  function toggle(on, change) {
    const i = document.createElement("input"); i.type = "checkbox"; i.checked = on; i.setAttribute("role", "switch");
    i.onchange = () => change(i.checked, i); return i;
  }
  function button(label, fn, cls = "") {
    const b = document.createElement("button"); b.type = "button"; b.className = "btn " + cls; b.textContent = label; b.onclick = fn; return b;
  }
  function pick(options, value, change) {                   // [[Wert, Text, Symbol]]
    const box = document.createElement("div"); box.className = "seg"; box.setAttribute("role", "radiogroup");
    for (const [v, label, ic] of options) {
      const b = button(label, () => { for (const x of box.children) x.setAttribute("aria-pressed", x === b); change(v); });
      if (ic) b.insertAdjacentHTML("afterbegin", icon(ic));
      b.setAttribute("aria-pressed", v === value); box.append(b);
    }
    return box;
  }
  const commands = () => list.map(s => ({ label: "Einstellungen: " + s.label, icon: s.icon, fn: () => go(s.id), words: "optionen " + s.text }));
  return { add, open: go, row, toggle, button, pick, commands };
})();

// ================================================================== Kurse: eigene Seite lernen.html, hier eingebettet, damit das Studio dahinter offen bleibt
/* Die Seite erkennt an window.parent !== window, dass sie eingebettet ist, und lässt dann ihre Kopfzeile weg.
   Sie meldet sich mit parent.postMessage({ plotart: "bereich", to: "arbeiten" }, location.origin). Liegt eine Übergabe bereit
   (localStorage „plotart.uebergabe“: { lang, source, title, panel }), öffnet das Studio sie als Werk. */
const Learn = (() => {
  const box = document.getElementById("areaKurse");
  let frame = null;
  async function open(sub) {
    if (!frame) {
      if (!(await fetch("lernen.html").catch(() => ({}))).ok) { Areas.go("arbeiten"); UI.panel("course"); return; }
      frame = document.createElement("iframe"); frame.title = "Kurse"; frame.src = "lernen.html" + (sub ? "#" + sub : ""); box.replaceChildren(frame);
    } else if (sub) frame.contentWindow.location.hash = sub;
  }
  /** Aus der Übung wird ein eigenes Werk */
  async function take() {
    let r = null;
    try { r = JSON.parse(localStorage.getItem("plotart.uebergabe") || "null"); localStorage.removeItem("plotart.uebergabe"); } catch (e) { return; }
    if (!r?.source || !(r.lang in Werke.names())) return;
    Areas.go("arbeiten");
    if (!await Extras.openDoc({ lang: r.lang, source: String(r.source), seed: r.seed || 1, params: r.params || {}, keys: {} })) return;
    if (/^area:/.test(r.panel || "")) Areas.go(r.panel.slice(5)); else if (r.panel && document.getElementById("panel-" + r.panel)) UI.panel(r.panel);
  }
  addEventListener("message", (e) => {
    if (e.origin !== location.origin || e.source !== frame?.contentWindow || e.data?.plotart !== "bereich") return;
    Areas.go(String(e.data.to || "arbeiten")); take();
  });
  Areas.register("kurse", { open });
  return { take };
})();

// ================================================================== Abschnitte, die zum Rahmen gehören
Settings.add({ id: "allgemein", label: "Allgemein", icon: "settings", order: 10, text: "Wie sich plotart beim Öffnen und beim Arbeiten verhält.", build(el) {
  const store = Extras.store;
  el.append(
    Settings.row("Mit der Startseite beginnen", "Beim Öffnen wählst du zwischen Arbeiten und Kursen. Ausgeschaltet geht es gleich mit dem letzten Werk weiter.",
      Settings.toggle(store("plotart-startseite") !== false, (v) => store("plotart-startseite", v))),
    Settings.row("Erklärzeile", "Die Zeile ganz unten sagt zu allem, worüber die Maus fährt, was es ist und was es macht.",
      Settings.toggle(Hints.on, (v) => Hints.toggle(v))),
    Settings.row("Automatisch ausführen", "Das Bild zeichnet sich nach jeder Änderung am Code von selbst neu. Bei langsamen Werken hilft es, das auszuschalten.",
      Settings.toggle(state.live, (v) => { if (v !== state.live) $("live").click(); })));
}, show(el) { el.querySelectorAll("input")[2].checked = state.live; } });

Settings.add({ id: "aussehen", label: "Aussehen", icon: "contrast", order: 20, text: "Farben der Oberfläche und die Aufteilung des Fensters. Deine Werke verändert das nicht.", build(el) {
  el.append(Settings.row("Farbschema", "Hell, dunkel oder so, wie dein Computer eingestellt ist.",
    Settings.pick([["auto", "System", "monitor"], ["light", "Hell", "sun"], ["dark", "Dunkel", "moon"]], UI.theme(), (v) => UI.setTheme(v))));
  const h = document.createElement("h2"); h.textContent = "Arbeitsbereiche"; el.append(h, document.createElement("div"));
}, show(el) { Werkbank.tuneInto(el.lastChild, "spaces"); } });

Settings.add({ id: "speichern", label: "Speichern", icon: "save", order: 30, text: "Wann plotart speichert und wie du einen früheren Stand zurückholst.", build(el) {
  const store = Extras.store;
  if (DESKTOP) el.append(Settings.row("Laufend in die Datei speichern", "Hat das Werk schon eine Datei, landet jede Änderung nach kurzer Zeit von selbst darin.",
    Settings.toggle(store("plotart-autosave") === true, (v) => { store("plotart-autosave", v); if (v) Werkbank.backupNow(); })));
  el.append(
    Settings.row("Automatische Sicherungen", "Alle paar Sekunden wird der Stand gesichert, auch ohne Datei. So geht bei einem Absturz nichts verloren.",
      Settings.button("Sicherungen ansehen …", () => { Areas.go("arbeiten"); Werkbank.backupMenu(); })),
    Settings.row("Code im Bild mitspeichern", "Ein gespeichertes PNG oder SVG enthält Code, Seed und Regler. Ziehst du es ins Studio, geht das Werk dort weiter.",
      Settings.toggle($("expRecipe").checked, (v) => { if ($("expRecipe").checked !== v) $("expRecipe").click(); })));
} });

Settings.add({ id: "tasten", label: "Tastenkürzel", icon: "keyboard", order: 40, text: "Jede Funktion kann eine andere Taste bekommen.", build() {}, show(el) { Werkbank.tuneInto(el, "keys"); } });
Settings.add({ id: "codebausteine", label: "Codebausteine", icon: "braces", order: 45, text: "Eigene Textstücke, die du beim Schreiben mit Strg + J einfügst.", build() {}, show(el) { Werkbank.tuneInto(el, "snips"); } });
if (DESKTOP) Settings.add({ id: "verbindungen", label: "Verbindungen", icon: "arrow-left-right", order: 50, text: "plotart mit anderen Programmen und Geräten verbinden.",
  build(el) { el.append(Connect.setup); }, show() { Connect.refresh(); } });
Settings.add({ id: "ueber", label: "Über plotart", icon: "info", order: 90, text: "Version, Neuerungen und Lizenzen.", build(el) {
  el.append(
    Settings.row("Version", $("version").textContent.replace("Version ", "") || "–", Settings.button("Was ist neu?", () => openNews())),
    Settings.row("Hilfe", "Alle Funktionen der Skizzen-Sprache mit kurzer Erklärung.", Settings.button("Hilfe öffnen", () => $("help").click())));
}, show(el) { el.querySelector("small").textContent = $("version").textContent.replace("Version ", "") || "–"; } });
