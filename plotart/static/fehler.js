/* Fehlernummern: Jede Meldung im Studio und in den Kursen bekommt eine feste Nummer wie P201, mit Erklärung zum Nachschlagen.
   Die Liste kommt aus fehler.json (sketch/errorcodes.py). Die Zuordnung hier entspricht code_for() dort.
   Fehler.codeFor(text, sprache, befehl) → "P201" · Fehler.find("P201") → Eintrag · Fehler.chip("P201") → Knopf zum Anzeigen */
window.Fehler = (() => {
  "use strict";
  let list = null, order = {}, areas = {}, rules = [], wait = null;
  const known = new Map();                                 // Meldung → Nummer, wenn das Programm sie mitgeschickt hat
  function load() {
    return wait ||= fetch("fehler.json").then((r) => { if (!r.ok) throw new Error("fehler.json fehlt"); return r.json(); }).then((d) => {
      list = d.entries.map((e) => ({ ...e, rx: new RegExp(e.match) })); order = d.order; areas = d.areas; rules = d.commands.map(([rx, a]) => [new RegExp("^(?:" + rx + ")"), a]);
    }).catch((e) => { wait = null; throw e; });
  }
  function codeFor(message, lang = "", command = "") {
    const text = String(message || "");
    if (known.has(text)) return known.get(text);
    if (!list) return "";
    const home = lang ? "" : rules.find(([rx]) => rx.test(command))?.[1] || "";
    for (const area of home + (order[lang] ?? order[""]).replace(home, "")) {
      const hit = list.find((e) => e.code[0] === area && e.code !== "A999" && e.rx.test(text));
      if (hit) return hit.code;
    }
    return list.some((e) => e.code === home + "199") ? home + "199" : "A999";
  }
  /** Antwort des Programms: Nummern merken, die es selbst vergeben hat */
  function learn(r) {
    const e = r && (r.sketch_error || (r.error && typeof r.error === "object" ? r.error : null));
    if (e?.code && e.message) known.set(e.message, e.code);
    if (typeof r?.error === "string" && r.code) known.set(r.error, r.code);
    if (known.size > 300) known.delete(known.keys().next().value);
  }
  const find = (code) => list?.find((e) => e.code === code) || null;
  /** Kleiner Knopf mit der Nummer. open(code) zeigt die Erklärung. */
  function chip(code, open) {
    const b = document.createElement("button"), e = find(code);
    b.type = "button"; b.className = "errcode"; b.textContent = code;
    b.dataset.hint = `Fehlernummer ${code}: ${e ? e.title + ". " : ""}Klicken zeigt Erklärung und Lösung.`;
    b.setAttribute("aria-label", `Fehler ${code}${e ? ", " + e.title : ""}: Erklärung öffnen`);
    b.onclick = (ev) => { ev.stopPropagation(); open(code); };
    return b;
  }
  /** Fehlt ein Paket oder Programm, führt ein Knopf gleich zur Einrichtung (nur wo es sie gibt). */
  function setup(code, message) {
    let S = null; try { S = window.Setup || window.parent.Setup; } catch (e) { /* fremde Seite */ }
    const pack = code === "P503" && /(?:Das Paket „|No module named ')([\w-]+)/.exec(message)?.[1], tool = { L101: "processing", L102: "r", L103: "java", L105: "openframeworks", L107: /nicht gefunden/.test(message) && "openscad" }[code];
    if (!S?.open || !(pack || tool)) return null;
    const b = document.createElement("button"); b.type = "button"; b.className = "btn small"; b.textContent = "Einrichten";
    b.onclick = (ev) => { ev.stopPropagation(); S.open(pack ? "pakete" : "einrichtung", pack || tool); };
    return b;
  }
  return { load, setup, codeFor, learn, find, chip, get list() { return list || []; }, get areas() { return areas; } };
})();

/* ------------------------------------------------------------------ im Studio: Nummer neben jede Fehlermeldung */
Fehler.studio = ({ backend, lang, open }) => {
  const plain = backend.call.bind(backend), failed = new Map(), cons = document.getElementById("console"), toast = document.getElementById("toast");
  backend.call = async (cmd, body) => {
    try { const r = await plain(cmd, body); Fehler.learn(r); return r; }
    catch (e) { failed.set(e.message, cmd); if (failed.size > 60) failed.delete(failed.keys().next().value); throw e; }
  };
  const kind = () => ({ python: "python", p5: "p5", typescript: "typescript", three: "three", hydra: "p5" }[lang()] || "");
  const clean = (t) => t.replace(/^\s*(⚠|Fehler:)?\s*(Zeile \d+: )?(Typ passt nicht: )?/, "").trim();
  function mark(span) {
    if (span.dataset.code !== undefined) return;
    const text = clean(span.textContent); if (!text || /^… und \d+ weitere/.test(text)) return;
    const first = text.split("\n")[0], cmd = failed.get(text) || failed.get(first) || "", home = { r: "r_run", kotlin: "kotlin_run", processing: "pde_run", openscad: "scad_run", openframeworks: "of_run" }[lang()] || "";
    const code = Fehler.codeFor(first, cmd ? "" : kind(), cmd || home);
    span.dataset.code = code;
    if (code) { span.prepend(Fehler.chip(code, open), " "); const b = Fehler.setup(code, first); if (b) span.append(" ", b); }
  }
  // Die Konsole ist oft zugeklappt: Nummer auch in der Meldung über dem Bild und in der Kopfzeile der Konsole
  const box = document.getElementById("stageErr"), head = document.getElementById("consoleState");
  function scan() {
    const errs = [...cons.querySelectorAll(".err")]; errs.forEach(mark);
    const last = errs.at(-1), code = last?.dataset.code; box.querySelectorAll(".errcode, .btn").forEach((b) => b.remove());
    if (!code) return;
    box.prepend(Fehler.chip(code, open)); const help = Fehler.setup(code, last.textContent); if (help) box.append(help);
    if (head.classList.contains("err") && !head.textContent.startsWith(code)) head.textContent = code + " " + head.textContent;
  }
  Fehler.load().then(() => {
    new MutationObserver(scan).observe(cons, { childList: true }); scan();
    if (toast) new MutationObserver(() => {
      const s = toast.firstElementChild; if (!s || s.dataset.code !== undefined || !failed.has(s.textContent)) return;
      const code = Fehler.codeFor(s.textContent, "", failed.get(s.textContent)); s.dataset.code = code; if (code) s.append(" ", Fehler.chip(code, open));
    }).observe(toast, { childList: true });
  }, () => {});
};
