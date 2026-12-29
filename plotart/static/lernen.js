/* plotart Kurse – eigene Seite, getrennt vom Studio. Inhalte: kurse.json (plotart/learn), Fehlernummern: fehler.json.
   Adressen: #<kurs>, #<kurs>/<lektion>, #fehler, #fehler/P201.
   Python und Processing rechnet das Programm (learn_run), p5.js, TypeScript, Three.js und Shader laufen hier (lernen-lauf.js).
   Fortschritt: localStorage „plotart.lernen“ { last, done, code, params }.
   Ein eigenes Projekt geht als „plotart.uebergabe“ { lang, source, title, panel, seed, params } ans Studio. */
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id), page = $("seite"), EMBEDDED = window.parent !== window;
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const icon = (n) => `<svg class="ic" aria-hidden="true"><use href="icons.svg#${n}"/></svg>`;
  const el = (html) => { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstChild; };
  const store = (key, value) => { try { if (value === undefined) return JSON.parse(localStorage.getItem(key) || "null"); localStorage.setItem(key, JSON.stringify(value)); return true; } catch (e) { return value === undefined ? null : false; } };
  let toastTimer = 0;
  function say(text, ms = 3200) { const m = $("meldung"); m.textContent = text; m.classList.add("on"); clearTimeout(toastTimer); toastTimer = setTimeout(() => m.classList.remove("on"), ms); }
  const media = matchMedia("(prefers-color-scheme: dark)");
  function theme() { const t = store("plotart-ui")?.theme || "auto"; document.documentElement.dataset.theme = t === "auto" ? (media.matches ? "dark" : "light") : t; }
  media.addEventListener("change", theme); addEventListener("storage", (e) => { if (e.key === "plotart-ui") theme(); });

  // ================================================================== Verbindung zum Programm
  const TOKEN = (() => { try { return new URLSearchParams(location.search).get("token") || sessionStorage.getItem("plotart-token") || ""; } catch (e) { return ""; } })();
  const http = { standalone: false, async call(cmd, body) {
    const r = await fetch("api/" + cmd, { method: "POST", headers: { "Content-Type": "application/json", "X-Plotart-Token": TOKEN }, body: JSON.stringify(body) });
    const j = await r.json(); Fehler.learn(j); if (!r.ok || j.error) throw new Error(j.error || r.statusText); return j; } };
  let ready = null;
  /** In der Browser-Version rechnet Python im Hintergrund. Eingebettet nehmen wir das des Studios, statt es zweimal zu laden. */
  function backend() {
    return ready ||= (async () => {
      let own = null; try { own = EMBEDDED && window.parent.PLOTART_BACKEND; } catch (e) { /* fremde Seite */ }
      if (own) return own;
      await new Promise((ok) => { const s = document.createElement("script"); s.src = "backend.js"; s.onload = s.onerror = ok; document.head.append(s); });
      const b = window.PLOTART_BACKEND; if (!b) return http;
      b.onProgress = (t) => { if (lesson) status(t); }; return b;
    })();
  }
  async function call(cmd, body) { const r = await (await backend()).call(cmd, body); Fehler.learn(r); return r; }

  // ================================================================== Inhalte und Fortschritt
  let data = null, memo = { last: null, done: {}, code: {}, params: {}, ...(store("plotart.lernen") || {}) }, lesson = null;
  const remember = () => store("plotart.lernen", memo);
  const id = (c, l) => `${c.key}/${l.key}`, course = (key) => data.courses.find((c) => c.key === key);
  const done = (c) => c.lessons.filter((l) => memo.done[id(c, l)]).length, next = (c) => c.lessons.find((l) => !memo.done[id(c, l)]) || c.lessons[0];
  function migrate() {                                      // Stand aus dem alten Kurs im Studio
    const old = store("plotart-kurs"), c = course("python-grundlagen"); if (!old || memo.moved || !c) return;
    for (const l of c.lessons) { if (old.done?.[l.key]) memo.done[id(c, l)] ??= old.done[l.key]; if (old.code?.[l.key]) memo.code[id(c, l)] ??= old.code[l.key]; if (old.last === l.key) memo.last ??= id(c, l); }
    memo.moved = true; remember();
  }
  const count = (n, one, many) => `${n} ${n === 1 ? one : many}`;
  /** kleine Auszeichnung: ``` Code ```, `Code`, **fett**, [Text](https://…), Zeilenende = Absatz */
  function rich(text) {
    const inline = (l) => esc(l).split(/(`[^`]+`)/).map((p, i) => i % 2 ? `<code>${p.slice(1, -1)}</code>`
      : p.replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>").replace(/\[([^\]]+)\]\((https:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')).join("");
    // Verweise können Code enthalten und umgekehrt nicht: zuerst Code trennen, dann der Rest
    return text.split("```").map((part, i) => i % 2 ? `<pre>${esc(part.replace(/^\n|\s+$/g, ""))}</pre>` : part.trim().split("\n").filter(Boolean).map((l) => `<p>${inline(l)}</p>`).join("")).join("");
  }
  const go = (to) => { location.hash = to; };

  // ================================================================== zum Studio
  function studio(to) {
    if (EMBEDDED) window.parent.postMessage({ plotart: "bereich", to }, location.origin);
    else location.href = (document.querySelector('link[rel="manifest"]') ? "index.html" : "/") + "#" + to;
  }
  for (const b of document.querySelectorAll("[data-to]")) b.onclick = () => b.dataset.to ? studio(b.dataset.to) : go("");

  // ================================================================== Übersicht
  let filter = { lang: "", level: "", ...(store("plotart.lernen.filter") || {}) };
  const cover = (c) => `<img src="kurse/${c.key}.webp" alt="" loading="lazy" onerror="this.remove()">`;
  function overview() {
    document.title = "Kurse – plotart";
    const [ck, lk] = (memo.last || "").split("/"), c0 = course(ck), l0 = c0?.lessons.find((l) => l.key === lk), here = l0 && memo.done[memo.last] ? c0.lessons[c0.lessons.indexOf(l0) + 1] || next(c0) : l0;
    const first = course("ohne-code"), all = data.courses.reduce((n, c) => n + c.lessons.length, 0), lead = here ? c0 : first, target = here || first.lessons[0];
    page.replaceChildren(el(`<div class="uebersicht">
      <section class="weiter"><div class="bild">${cover(lead)}</div><div>
        <h1>${here ? "Weiterlernen" : "Generative Kunst lernen"}</h1>
        <p>${here ? `${esc(c0.title)}, Lektion ${c0.lessons.indexOf(here) + 1}: <b>${esc(here.title)}</b>` : `${all} Übungen, vom ersten Regler bis zum eigenen Algorithmus. Jede läuft sofort, und aus jeder kann ein eigenes Projekt werden.`}</p>
        <div class="acts"><a class="btn strong big" href="#${id(lead, target)}">${here ? "Weiter" : "Ohne Vorkenntnisse beginnen"}</a>${here ? "" : '<a class="btn big" href="#python-grundlagen">Gleich mit Code</a>'}</div></div></section>
      <div class="filter"><div class="seg" role="group" aria-label="Niveau" id="fLevel"></div>
        <label>Sprache <select id="fLang" data-hint="Sprache: Zeigt nur Kurse in dieser Programmiersprache."><option value="">Alle Sprachen</option>${Object.entries(data.languages).filter(([k]) => data.courses.some((c) => c.lang === k)).map(([k, l]) => `<option value="${k}">${esc(l.name)}</option>`).join("")}</select></label>
        <span class="grow"></span><a class="btn ghost" href="#fehler" data-hint="Fehlernummern: Jede Fehlermeldung hat eine Nummer. Hier steht, was sie bedeutet und wie du sie löst.">${icon("triangle-alert")}Fehlernummern</a></div>
      <div id="kursliste"></div></div>`));
    $("fLang").value = filter.lang; $("fLang").onchange = (e) => { filter.lang = e.target.value; list(); };
    for (const [k, n, about] of [["", "Alle", "Kurse aller Niveaus"], ...data.levels.map((l) => [String(l.key), l.name, l.about])]) {
      const b = el(`<button class="btn" type="button" aria-pressed="${filter.level === k}">${esc(n)}</button>`); b.dataset.hint = `${n}: ${about}`;
      b.onclick = () => { filter.level = k; for (const x of $("fLevel").children) x.setAttribute("aria-pressed", x === b); list(); }; $("fLevel").append(b);
    }
    list();
  }
  function list() {
    store("plotart.lernen.filter", filter);
    const box = $("kursliste"); box.replaceChildren();
    for (const level of data.levels) {
      const hits = data.courses.filter((c) => c.level === level.key && (!filter.level || String(level.key) === filter.level) && (!filter.lang || c.lang === filter.lang));
      if (!hits.length) continue;
      box.append(el(`<section class="stufe"><header><h2>${esc(level.name)}</h2><p>${esc(level.about)}</p></header><div class="karten">${hits.map((c) => { const n = done(c);
        return `<a class="karte" href="#${c.key}"><div class="bild">${cover(c)}</div><div class="kt"><small>${esc(c.level ? data.languages[c.lang].name : "Regler")}${c.plotter ? " · Plotter" : ""} · ${count(c.lessons.length, "Lektion", "Lektionen")}</small><h3>${esc(c.title)}</h3><p>${esc(c.about)}</p>${n ? bar(n, c.lessons.length) : ""}</div></a>`; }).join("")}</div></section>`));
    }
    if (!box.children.length) box.append(el('<p class="leer">Für diese Auswahl gibt es noch keinen Kurs. Wähl ein anderes Niveau oder eine andere Sprache.</p>'));
  }
  const bar = (n, all) => `<div class="balken" role="progressbar" aria-valuemin="0" aria-valuenow="${n}" aria-valuemax="${all}" aria-label="${n} von ${all} Lektionen geschafft"><i style="width:${100 * n / all}%"></i></div>`;

  function courseView(c) {
    document.title = `${c.title} – plotart`;
    const n = done(c), after = c.after && course(c.after), todo = next(c), lang = data.languages[c.lang];
    page.replaceChildren(el(`<div class="kurs"><a class="zurueck" href="#">${icon("chevron-left")}Alle Kurse</a>
      <header><div class="bild">${cover(c)}</div><div><small>${esc(data.levels[c.level].name)}${c.level ? " · " + esc(lang.name) : ""}</small><h1>${esc(c.title)}</h1><p>${esc(c.about)}</p><p><b>Danach:</b> ${esc(c.goal)}</p>
        ${lang.run === "server" ? `<p class="braucht">${esc(NEEDS[c.lang])}</p>` : ""}
        <div class="acts"><a class="btn strong big" href="#${id(c, todo)}">${n === c.lessons.length ? "Von vorne ansehen" : n ? "Weiter mit Lektion " + (c.lessons.indexOf(todo) + 1) : "Beginnen"}</a>${n ? bar(n, c.lessons.length) : ""}</div></div></header>
      <ol>${c.lessons.map((l, i) => `<li><a href="#${id(c, l)}" class="${l === todo && n < c.lessons.length ? "dran" : ""}"><i>${memo.done[id(c, l)] ? icon("check") : i + 1}</i><b>${esc(l.title)}</b><small>${esc(l.about)}</small></a></li>`).join("")}</ol>
      ${after ? `<p class="danach">Danach passt gut: <a href="#${after.key}">${esc(after.title)}</a></p>` : ""}</div>`));
  }
  const NEEDS = { r: "Dafür muss R am Computer installiert sein. Zusatzpakete brauchst du keine.", kotlin: "Dafür muss Java 21 oder neuer am Computer installiert sein. Beim ersten Mal lädt plotart den Kotlin-Compiler." };

  // ================================================================== Farben für Sprachen ohne eigenen Modus im Editor
  const WORDS = {
    glsl: ["void float int bool vec2 vec3 vec4 mat2 mat3 mat4 sampler2D uniform in out inout const for while if else return break continue true false", "sin cos tan atan mix smoothstep step fract floor ceil mod abs min max clamp length distance dot cross normalize pow exp sqrt texture iTime iResolution iMouse iFrame"],
    processing: ["void int float boolean String color char class new for while if else switch case break return true false this extends null", "size background fill noFill stroke noStroke strokeWeight ellipse rect line triangle arc point random noise sin cos width height frameCount mouseX mouseY push pop pushMatrix popMatrix translate rotate"],
    r: ["function for while if else in TRUE FALSE NULL NA return repeat break next", "c seq rep plot points lines image contour polygon par outer runif rnorm sample sin cos rgb colorRampPalette hcl.colors plotart_param"],
    kotlin: ["fun val var for in until step while if else return class object true false null when import", "param colorParam repeat listOf fillOf strokeOf Random Gart println sin cos PI"] };
  CodeMirror.defineMode("einfach", (_, conf) => {
    const keys = new Set(WORDS[conf.lang][0].split(" ")), known = new Set(WORDS[conf.lang][1].split(" ")), hash = conf.lang === "r";
    return { startState: () => ({ block: false }), lineComment: hash ? "#" : "//", token(s, st) {
      if (st.block) { if (s.skipTo("*/")) { s.next(); s.next(); st.block = false; } else s.skipToEnd(); return "comment"; }
      if (s.eatSpace()) return null;
      if (hash ? s.match(/^#.*/) : s.match(/^\/\/.*/)) return "comment";
      if (!hash && s.match("/*")) { st.block = true; return "comment"; }
      if (s.match(/^"(?:[^"\\]|\\.)*"?/) || s.match(/^'(?:[^'\\]|\\.)*'?/)) return "string";
      if (s.match(/^#[0-9a-fA-F]{6}\b/) || s.match(/^(?:0x[\da-fA-F]+|\d+\.?\d*(?:e-?\d+)?)[fL]?/)) return "number";
      const w = s.match(/^[A-Za-zÀ-ž_][\wÀ-ž.]*/) && s.current(); if (w) return keys.has(w) ? "keyword" : known.has(w) ? "builtin" : null;
      s.next(); return null; } };
  });
  const mode = (lang) => lang === "python" ? "python" : lang === "p5" || lang === "three" ? "javascript" : lang === "typescript" ? { name: "javascript", typescript: true } : { name: "einfach", lang };

  // ================================================================== Lektion
  let cm = null, run = 0, runner = null, params = {}, specs = [], timer = 0, busy = false, again = false, seed = 1, play = null, picture = "", shown = null, checkId = 0, hadError = false;
  const status = (t) => { const s = $("lStatus"); if (s) { s.textContent = t || ""; s.hidden = !t; } };
  function leave() { run++; clearTimeout(timer); runner?.stop(); runner = null; play = null; lesson = null; again = false; if (picture) URL.revokeObjectURL(picture); picture = ""; }
  const code = () => cm ? cm.getValue() : lesson.l.code;
  const startValues = (l) => ({ ...(memo.params[id(lesson.c, l)] || {}) });

  function lessonView(c, l) {
    lesson = { c, l, key: id(c, l), run: data.languages[c.lang].run }; seed = 1; specs = []; shown = null; hadError = false;
    params = startValues(l); memo.last = lesson.key; remember();
    const i = c.lessons.indexOf(l), nx = c.lessons[i + 1], pv = c.lessons[i - 1], slow = c.lang === "kotlin";
    document.title = `${l.title} – ${c.title}`;
    page.replaceChildren(el(`<div class="lektion${l.nocode ? " nocode" : ""}">
      <section class="text" aria-label="Erklärung"><nav><a class="zurueck" href="#${c.key}">${icon("chevron-left")}${esc(c.title)}</a><span class="grow"></span>
          ${pv ? `<a class="btn ghost icon small" href="#${id(c, pv)}" aria-label="Vorige Lektion: ${esc(pv.title)}">${icon("chevron-left")}</a>` : ""}<span class="nr">${i + 1} / ${c.lessons.length}</span>${nx ? `<a class="btn ghost icon small" href="#${id(c, nx)}" aria-label="Nächste Lektion: ${esc(nx.title)}">${icon("chevron-right")}</a>` : ""}</nav>
        <h1>${esc(l.title)}</h1>${rich(l.text)}
        <div class="aufgabe"><h2>Aufgabe</h2>${rich(l.task)}<ul class="ziele">${l.checks.map((t) => `<li>${icon("circle")}<span>${esc(t)}</span></li>`).join("")}</ul></div>
        <div class="geschafft" id="lDone" hidden><b>Geschafft!</b> ${nx ? `<a class="btn primary" href="#${id(c, nx)}">Weiter: ${esc(nx.title)}</a>` : `<p>Das war die letzte Lektion dieses Kurses.${c.after && course(c.after) ? ` Weiter geht es mit <a href="#${c.after}">${esc(course(c.after).title)}</a>.` : ""}</p>`}</div>
        <div class="acts"><button class="btn small" data-do="hint" aria-expanded="false">${icon("lightbulb")}Tipp</button><button class="btn small" data-do="solution" aria-expanded="false">${icon("eye")}Lösung</button><button class="btn small ghost" data-do="again">${icon("rotate-ccw")}Neu beginnen</button></div>
        <div id="lMore"></div></section>
      ${l.nocode ? "" : `<section class="code" aria-label="Code"><div class="leiste"><b>${esc(data.languages[c.lang].name)}</b><span class="grow"></span><span class="muted">${slow ? "Strg + Enter führt aus" : "Das Bild folgt beim Tippen"}</span><button class="btn small primary" data-do="run" data-hint="Ausführen: Zeichnet das Bild neu (Strg + Enter).">${icon("play")}Ausführen</button></div><div id="lEditor"></div><div id="lConsole" role="log" aria-label="Ausgaben und Fehler" hidden></div></section>`}
      <section class="ergebnis" aria-label="Bild"><div class="buehne"><div id="lBild"></div><div id="lStatus" role="status" hidden></div></div>
        <div id="lRegler" class="regler"></div>
        <div class="projekt"><button class="btn small ghost icon" data-do="seed" aria-label="Würfeln" data-hint="Würfeln: Derselbe Code mit anderen Zufallswerten.">${icon("dices")}</button><span class="grow"></span>
          <button class="btn small" data-do="own" data-hint="Eigenes Projekt: Übernimmt deinen Stand ins Studio. Dort kannst du speichern, exportieren und weiterbauen. Die Übung bleibt, wie sie ist.">${icon("file-plus")}Eigenes Projekt</button>
          <button class="btn small" data-do="plot" data-hint="Plotter-Projekt: Legt dein Bild in Millimetern auf ein A4-Blatt mit Rand und öffnet es im Plotter-Bereich.">${icon("pen-tool")}Plotter-Projekt</button></div>
        ${l.nocode ? '<div id="lConsole" role="log" hidden></div>' : ""}</section></div>`));
    for (const b of page.querySelectorAll("[data-do]")) b.onclick = () => ACTIONS[b.dataset.do](b);
    if (!l.nocode) {
      cm = CodeMirror($("lEditor"), { value: memo.code[lesson.key] || l.code, mode: mode(c.lang), lineNumbers: true, indentUnit: c.lang === "python" ? 4 : 2, matchBrackets: true, autoCloseBrackets: true, viewportMargin: 30,
        extraKeys: { "Ctrl-Enter": () => start(0), "Cmd-Enter": () => start(0), Tab: (m) => m.somethingSelected() ? m.indentSelection("add") : m.replaceSelection(" ".repeat(m.getOption("indentUnit")), "end"), "Shift-Tab": (m) => m.indentSelection("subtract"),
          Esc: () => { page.querySelector('[data-do="run"]').focus(); } } });
      cm.getInputField().setAttribute("aria-label", "Code der Übung. Mit Escape verlässt du den Editor.");
      const mine = lesson.key;
      cm.on("change", () => { if (lesson?.key !== mine) return; memo.code[mine] = cm.getValue(); remember(); if (!slow) start(c.lang === "r" ? 1100 : 420); });
    } else cm = null;
    page.scrollTop = 0; page.querySelector("h1").tabIndex = -1; page.querySelector("h1").focus({ preventScroll: true });
    start(0);
  }

  const ACTIONS = {
    run: () => start(0), seed: () => { seed = 1 + Math.floor(Math.random() * 9999); start(0); },
    own: () => project("werk"), plot: () => project("plotter"),
    again() { const { l, key } = lesson; delete memo.code[key]; delete memo.params[key]; params = {}; remember(); if (cm) cm.setValue(l.code); $("lMore").replaceChildren(); start(0); say("Die Übung beginnt wieder von vorne."); },
    hint(b) { more(b, () => `<h2>Tipp</h2>${rich(lesson.l.hint)}`); },
    solution(b) {
      const { l } = lesson, dict = typeof l.solution === "object";
      more(b, () => `<h2>Eine mögliche Lösung</h2>${dict ? `<ul>${Object.entries(l.solution).map(([k, v]) => `<li>${esc(k)}: <b>${esc(v === true ? "ein" : v === false ? "aus" : typeof v === "number" ? v.toLocaleString("de-AT") : v)}</b></li>`).join("")}</ul>` : `<pre>${esc(l.solution)}</pre>`}<button class="btn small" id="lTake">${dict ? "Regler so einstellen" : "In den Editor übernehmen"}</button>`);
      const t = $("lTake"); if (t) t.onclick = () => { if (dict) { params = { ...l.solution }; keepParams(); shown = null; start(0); } else cm.setValue(l.solution); };
    },
  };
  function more(b, html) {
    const open = b.getAttribute("aria-expanded") === "true"; for (const x of page.querySelectorAll("[aria-expanded]")) x.setAttribute("aria-expanded", "false");
    $("lMore").innerHTML = open ? "" : html(); b.setAttribute("aria-expanded", String(!open)); if (!open) $("lMore").scrollIntoView({ block: "nearest", behavior: "smooth" });
  }
  const keepParams = () => { memo.params[lesson.key] = { ...params }; remember(); };

  // ------------------------------------------------------------------ ausführen
  function start(delay) { clearTimeout(timer); timer = setTimeout(execute, delay); }
  async function execute() {
    if (!lesson) return;
    const { c, l, key, run: how } = lesson;
    if (how === "python" || how === "server") {             // hier rechnet das Programm: nie zwei Läufe zugleich, der neueste zählt
      if (busy) { again = true; return; }
      const mine = ++run, alive = () => mine === run && lesson?.key === key; busy = true; play = null;
      const slow = setTimeout(() => { if (alive()) status(c.lang === "kotlin" ? "Kotlin übersetzt. Beim ersten Mal dauert das länger." : "rechnet …"); }, 350);
      try {
        const b = await backend();
        if (how === "server" && b.standalone) { status(""); fail({ message: `${data.languages[c.lang].name} läuft in den Kursen nur in der Desktop-Version.${c.lang === "r" ? " Mit „Eigenes Projekt“ kannst du den Code im Studio ausprobieren." : ""}` }, "", "sketch"); return; }
        if (how === "server") await server(c, alive);
        else {
          const source = code(), r = await call("learn_run", { course: c.key, lesson: l.key, source, params, seed });
          if (!alive()) return;
          clean(r.log); buildParams(r.params || []);
          if (r.sketch_error) { fail(r.sketch_error, "python"); return; }
          await paint(r.svg); goals(r);
          if (r.animated) animate(r.python || source, alive);
        }
      } catch (e) { if (alive()) { clean(); fail({ message: e.message }, "", "learn_run"); } }
      finally { clearTimeout(slow); busy = false; if (lesson) { if (alive()) status(""); if (again) { again = false; start(0); } } else again = false; }
      return;
    }
    const mine = ++run, alive = () => mine === run && lesson?.key === key;
    runner?.stop(); runner = null; clean(); let bad = false, lastReport = "";
    const r = await Lauf.start($("lBild"), { lang: c.lang, source: code(), params: { ...params }, seed,
      onParams: (s) => alive() && buildParams(s), onLog: (t) => alive() && log(t),
      onTypes: (list) => { if (alive() && !bad) for (const d of list.slice(0, 4)) fail({ message: `${d.message} (TS${d.code})`, line: d.line }, c.lang, "", true); },
      onError: (e) => { if (!alive() || bad) return; bad = true; fail(e, c.lang); },
      onReport: async (report) => {
        if (!alive() || bad || JSON.stringify(report) === lastReport) return; lastReport = JSON.stringify(report);
        const n = ++checkId; try { const g = await call("learn_check", { course: c.key, lesson: l.key, source: code(), report }); if (alive() && n === checkId) goals(g); } catch (e) { if (alive()) log(e.message, "err"); }
      } }, alive);
    if (alive()) runner = r; else r?.stop();
  }
  async function server(c, alive) {
    const source = code(), r = await call(c.lang + "_run", { source, params, seed, frames: 1 });
    if (!alive()) return;
    clean(r.log); buildParams(r.params || []);
    if (r.sketch_error) { fail(r.sketch_error, "", c.lang + "_run"); return; }
    await paint((r.frames || []).at(-1)?.svg ?? (r.frames || []).at(-1));
    const g = await call("learn_check", { course: lesson.c.key, lesson: lesson.l.key, source, report: { frames: r.frames.length, params: (r.params || []).length } });
    if (alive()) goals(g);
  }
  /** SVG als Bild, nie als Teil der Seite: So kann eine Skizze hier nichts ausführen */
  async function paint(svg) {
    const url = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" })), img = new Image(); img.alt = "Bild der Übung"; img.src = url;
    try { await img.decode(); } catch (e) { /* sehr große Bilder erscheinen trotzdem */ }
    if (!lesson) { URL.revokeObjectURL(url); return; }
    $("lBild").replaceChildren(img); if (picture) URL.revokeObjectURL(picture); picture = url;
  }
  /** Bewegte Python-Skizzen: Bilder in kleinen Portionen holen und im Takt zeigen */
  async function animate(source, alive) {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const me = play = {}, on = () => alive() && play === me, canvas = document.createElement("canvas"), g = canvas.getContext("2d"); canvas.setAttribute("role", "img"); canvas.setAttribute("aria-label", "Bild der Übung, bewegt");
    let queue = [], at = 0, fps = 30, end = false, fetching = false;
    const fetchMore = async () => {
      if (fetching || end) return; fetching = true;
      try { const r = await call("anim_frames", { source, params, seed, start: at, count: 24, budget_ms: 500 }); if (!on()) return;
        fps = Math.min(60, r.fps || 30); at = r.next; queue.push(...r.frames.map((f, i) => ({ ...f, first: r.start + i === 0 }))); if (r.sketch_error) { fail(r.sketch_error, "python"); end = true; } else if (r.done || !r.frames.length || at > 3600) end = true; }
      catch (e) { end = true; } finally { fetching = false; } };
    while (on()) {
      if (queue.length < 30) fetchMore();
      const f = queue.shift(); if (!f) { if (end) return; await new Promise((ok) => setTimeout(ok, 60)); continue; }
      const t0 = performance.now(), url = URL.createObjectURL(new Blob([f.svg], { type: "image/svg+xml" })), img = new Image(); img.src = url;
      try { await img.decode(); } catch (e) { URL.revokeObjectURL(url); continue; }
      if (!on()) { URL.revokeObjectURL(url); return; }
      const k = Math.min(2, 900 / Math.max(img.naturalWidth, img.naturalHeight, 1)), w = Math.round(img.naturalWidth * k), h = Math.round(img.naturalHeight * k);
      if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
      if (f.clears || f.first) g.clearRect(0, 0, w, h);
      g.drawImage(img, 0, 0, w, h); URL.revokeObjectURL(url);
      if (!canvas.isConnected) $("lBild").replaceChildren(canvas);
      await new Promise((ok) => setTimeout(ok, Math.max(0, 1000 / fps - (performance.now() - t0))));
    }
  }

  // ------------------------------------------------------------------ Ziele, Meldungen, Regler
  function goals(r) {
    if (!r.checks) return;
    [...page.querySelectorAll(".ziele li")].forEach((li, i) => { const ok = r.checks[i].ok; li.classList.toggle("ok", ok); li.querySelector("use").setAttribute("href", "icons.svg#" + (ok ? "check" : "circle")); li.setAttribute("aria-label", `${r.checks[i].text}: ${ok ? "erreicht" : "noch offen"}`); });
    $("lDone").hidden = !r.done;
    if (r.done && !memo.done[lesson.key]) { memo.done[lesson.key] = Date.now(); remember(); say(`Lektion „${lesson.l.title}“ geschafft`); }
  }
  function clean(text) { const k = $("lConsole"); k.replaceChildren(); k.hidden = true; hadError = false; cm?.eachLine((h) => cm.removeLineClass(h, "background", "fehlerzeile")); if (text?.trim()) log(text.trim()); }
  function log(text, cls = "") { const k = $("lConsole"); if (k.childElementCount > 200) return; k.hidden = false; const d = document.createElement("div"); d.className = cls; d.textContent = text; k.append(d); k.scrollTop = k.scrollHeight; return d; }
  /** Meldung mit Nummer, und gleich darunter: was sie bedeutet und was hilft */
  function fail(err, lang, command = "", soft = false) {
    const nr = err.code || (command === "sketch" ? "L108" : Fehler.codeFor(err.message, lang, command)), e = Fehler.find(nr), d = log("", "err"); if (!d) return;
    d.append(Fehler.chip(nr, (x) => go("fehler/" + x)), ` ${err.line ? `Zeile ${err.line}: ` : ""}${err.message}`);
    const help = Fehler.setup(nr, err.message); if (help) d.append(" ", help);
    if (e && !hadError) d.after(el(`<div class="hilfe">${e.code !== "A999" && !e.code.endsWith("199") ? `<p>${esc(e.meaning)}</p>` : ""}<ul>${e.fix.map((f) => `<li>${esc(f)}</li>`).join("")}</ul></div>`));
    hadError = true;
    if (err.line && cm && err.line <= cm.lineCount()) cm.addLineClass(err.line - 1, "background", "fehlerzeile");
    if (!soft) { checkId++; $("lDone").hidden = true; }
    $("lConsole").scrollTop = 0;
  }
  function buildParams(list) {
    specs = list.filter((s) => !String(s.name).startsWith("__")); const sig = JSON.stringify(specs.map((s) => [s.name, s.kind, s.min, s.max, s.choices])), box = $("lRegler");
    if (sig === shown) return; shown = sig; box.replaceChildren();
    for (const s of specs) {
      const v = params[s.name] ?? s.default, num = s.kind === "int" || s.kind === "float", fmt = (x) => Number(x).toLocaleString("de-AT", { maximumFractionDigits: 3 });
      const row = el(`<label class="r"><span>${esc(s.label || s.name)}</span></label>`); let f;
      if (s.choices) { f = el(`<select>${s.choices.map(([k, t]) => `<option value="${esc(k)}">${esc(t)}</option>`).join("")}</select>`); f.value = String(v); f.onchange = () => set(s, f.value); }
      else if (s.kind === "bool") { f = el('<input type="checkbox">'); f.checked = !!v; f.onchange = () => set(s, f.checked); }
      else if (num) {
        f = el(`<input type="range" min="${s.min}" max="${s.max}" step="${s.step || "any"}">`); f.value = v; const out = el(`<output>${fmt(v)}</output>`), fill = () => f.style.setProperty("--p", `${100 * (f.value - s.min) / ((s.max - s.min) || 1)}%`); fill();
        f.oninput = () => { fill(); out.textContent = fmt(f.value); set(s, s.kind === "int" ? Math.round(+f.value) : +f.value); }; row.append(f, out); }
      else { f = el(`<input type="${s.kind === "color" ? "color" : "text"}">`); f.value = v; f.oninput = () => set(s, f.value); }
      if (!num) row.append(f); row.dataset.hint = `${s.label || s.name}: ${s.help || "Regler aus dem Code. Das Bild folgt sofort."}`; box.append(row);
    }
  }
  function set(s, value) {
    params[s.name] = value; keepParams();
    if (runner && lesson.run !== "python" && lesson.run !== "server") { if (!runner.set(s.name, value)) start(120); return; }
    start(lesson.c.lang === "python" || lesson.c.lang === "processing" ? 40 : 500);
  }

  // ------------------------------------------------------------------ Übung → eigenes Projekt
  async function project(kind) {
    const { c, l } = lesson, body = { course: c.key, lesson: l.key, source: code(), kind, params, seed };
    status(kind === "plotter" ? "Das Blatt wird vorbereitet …" : "Wird übernommen …");
    try {
      if (kind === "plotter" && c.lang !== "three") {
        if (runner) body.paths = await runner.paths();
        if (!body.paths) body.grid = runner ? await runner.grid() : picture ? await Lauf.gridOf(picture) : null;
      }
      const r = await call("learn_project", body);
      const hand = () => { if (!store("plotart.uebergabe", { lang: r.lang, source: r.source, title: r.title, panel: r.panel, seed })) { say("Das Bild hat zu viele Linien für die Übergabe. Mach es etwas einfacher, zum Beispiel mit weniger Formen.", 7000); return; } studio("arbeiten"); };
      if (r.note && kind === "plotter") confirmBox(r, hand); else hand();
    } catch (e) { fail({ message: e.message }, "", "learn_project"); }
    finally { if (lesson) status(""); }
  }
  /** Vor dem Wechsel sagen, was dabei entsteht. Eine Näherung steht als solche in der Überschrift. */
  function confirmBox(r, ok) {
    const d = el(`<dialog class="frage"><h2>${r.approx ? "Näherung für den Plotter" : "Plotter-Projekt"}</h2><p>${esc(r.note)}</p><p class="muted">Deine Übung bleibt unverändert. Gezeichnet wird erst, wenn du es im Plotter-Bereich startest.</p><form method="dialog"><button class="btn" value="">Abbrechen</button><button class="btn strong" value="ok">Im Studio öffnen</button></form></dialog>`);
    document.body.append(d); d.onclose = () => { d.remove(); if (d.returnValue === "ok") ok(); }; d.showModal(); d.querySelector(".strong").focus();
  }

  // ================================================================== Fehlernummern
  function errorsView(nr) {
    const e = nr && Fehler.find(nr.toUpperCase());
    document.title = (e ? `${e.code} ${e.title}` : "Fehlernummern") + " – plotart";
    if (!page.querySelector(".fehler")) {
      page.replaceChildren(el(`<div class="fehler"><section class="liste"><a class="zurueck" href="#">${icon("chevron-left")}Alle Kurse</a><h1>Fehlernummern</h1><label class="suche">${icon("search")}<input type="search" id="fSuche" placeholder="Nummer, Wort oder ganze Meldung" aria-label="Fehler suchen" autocomplete="off" spellcheck="false"></label><div id="fListe"></div></section><section class="eintrag" id="fEintrag" aria-live="polite" tabindex="-1"></section></div>`));
      $("fSuche").oninput = () => errorList($("fSuche").value); errorList("");
    }
    const box = $("fEintrag");
    if (nr && !e) box.innerHTML = `<h2>${esc(nr)}</h2><p>Diese Nummer gibt es nicht. Such links nach einem Wort aus der Meldung.</p>`;
    else if (!e) box.innerHTML = '<div class="leer"><h2>Was bedeutet diese Meldung?</h2><p>Jede Fehlermeldung in plotart beginnt mit einer Nummer, zum Beispiel <b>P201</b>. Gib sie links ein, oder füg die ganze Meldung ein. Der Buchstabe steht für den Bereich, die Nummer bleibt immer gleich.</p></div>';
    else {
      const sketch = e.bad && "PSGJ".includes(e.code[0]);
      box.innerHTML = `<small>${esc(Fehler.areas[e.code[0]].name)}</small><h2><span class="nummer">${e.code}</span>${esc(e.title)}</h2><h3>Was ist passiert?</h3><p>${esc(e.meaning)}</p><h3>Was hilft?</h3><ol>${e.fix.map((f) => `<li>${esc(f)}</li>`).join("")}</ol>${sketch ? `<div class="paar"><div><h3>${icon("x")}So entsteht der Fehler</h3><pre>${esc(e.bad)}</pre></div>${e.good ? `<div><h3>${icon("check")}So geht es</h3><pre>${esc(e.good)}</pre></div>` : ""}</div>` : ""}`;
      if (lastLesson) box.append(el(`<p><a class="btn" href="#${lastLesson}">Zurück zur Übung</a></p>`));
      else if (EMBEDDED) { const b = el('<p><button class="btn" type="button">Zurück zum Werk</button></p>'); b.firstChild.onclick = () => studio("arbeiten"); box.append(b); }
    }
    for (const a of page.querySelectorAll("#fListe a")) a.toggleAttribute("aria-current", a.hash === "#fehler/" + e?.code);
    page.querySelector("#fListe a[aria-current]")?.scrollIntoView({ block: "nearest" });
    page.querySelector(".fehler").classList.toggle("offen", !!nr);
    if (nr && !matchMedia("(min-width: 800px)").matches) box.focus();
  }
  function errorList(q) {
    q = q.trim(); const low = q.toLowerCase(), words = low.split(/\s+/).filter((w) => w.length > 1);
    let hits = Fehler.list;
    if (q) {
      const direct = q.length > 8 ? ["python", "", "p5", "glsl"].map((l) => Fehler.codeFor(q, l)).filter((x) => x && x !== "A999" && !x.endsWith("199")) : [];
      hits = Fehler.list.map((e) => { const t = `${e.title} ${e.meaning} ${e.fix.join(" ")}`.toLowerCase(); return [e, (e.code.toLowerCase().startsWith(low) ? 100 : 0) + (direct.includes(e.code) ? 50 - direct.indexOf(e.code) : 0) + words.reduce((n, w) => n + (e.title.toLowerCase().includes(w) ? 3 : t.includes(w) ? 1 : 0), 0) / (words.length || 1)]; }).filter(([, n]) => n >= 1).sort((a, b) => b[1] - a[1]).map(([e]) => e);
    }
    const item = (e) => `<li><a href="#fehler/${e.code}"><b>${e.code}</b>${esc(e.title)}</a></li>`;
    $("fListe").innerHTML = !hits.length ? '<p class="leer">Nichts gefunden. Versuch es mit einem einzelnen Wort aus der Meldung.</p>' : q ? `<ul>${hits.slice(0, 40).map(item).join("")}</ul>`
      : Object.entries(Fehler.areas).map(([k, a]) => { const l = hits.filter((e) => e.code[0] === k); return l.length ? `<h2>${esc(a.name)}</h2><p>${esc(a.about)}</p><ul>${l.map(item).join("")}</ul>` : ""; }).join("");
  }

  // ================================================================== Adresse → Ansicht
  let lastLesson = null;
  function route() {
    if (lesson) lastLesson = lesson.key;
    leave();
    const [a, b] = decodeURIComponent(location.hash.slice(1)).split("/");
    if (a === "fehler") { errorsView(b); return; }
    const c = a && course(a), l = c && b && c.lessons.find((x) => x.key === b);
    if (l) lessonView(c, l); else { page.scrollTop = 0; c ? courseView(c) : overview(); }
  }
  addEventListener("hashchange", route); addEventListener("pagehide", () => { if (lesson) remember(); });
  Promise.all([fetch("kurse.json").then((r) => { if (!r.ok) throw new Error("kurse.json fehlt"); return r.json(); }), Fehler.load()]).then(([d]) => { data = d; migrate(); route(); })
    .catch((e) => { page.innerHTML = `<p class="ladend">Die Kurse konnten nicht geladen werden (${esc(e.message)}). Lade die Seite neu.</p>`; });
})();
