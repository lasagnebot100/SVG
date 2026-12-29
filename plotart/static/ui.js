// Bedienoberfläche des Studios: Symbole, Farbschema, Hinweise, Menüs, Dialoge, Befehlssuche, Galerie, Aufteilung, Lineale.
// Kennt die Skizzen nicht selbst; studio.html übergibt, was angezeigt werden soll.
"use strict";
window.UI = (() => {
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const icon = (name) => `<svg class="ic" aria-hidden="true"><use href="icons.svg#${name}"/></svg>`;
  const setIcon = (btn, name) => btn.querySelector("use").setAttribute("href", "icons.svg#" + name);

  // ---------------------------------------------------------------- gemerkte Aufteilung und Farbschema
  const KEY = "plotart-ui";
  let prefs = {};
  try { prefs = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) {}
  function remember(patch) {
    Object.assign(prefs, patch);
    try { localStorage.setItem(KEY, JSON.stringify(prefs)); } catch (e) {}
  }
  const darkQuery = matchMedia("(prefers-color-scheme: dark)");
  function applyTheme() {
    const t = prefs.theme || "auto";
    document.documentElement.dataset.theme = t === "auto" ? (darkQuery.matches ? "dark" : "light") : t;
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = getComputedStyle(document.documentElement).getPropertyValue("--bg").trim();
    window.dispatchEvent(new Event("plotart-theme"));
  }
  darkQuery.addEventListener("change", applyTheme);
  function setTheme(t) { remember({ theme: t }); applyTheme(); }

  // ---------------------------------------------------------------- Hinweise (title-Texte im Aussehen des Studios)
  let tip = null, tipTimer = null, tipFor = null;
  function hideTip() { clearTimeout(tipTimer); if (tip) tip.remove(); tip = null; tipFor = null; }
  function tipText(el) {
    if (el.title) {                                     // title wandert nach data-tip, sonst zeigt der Browser seinen eigenen
      el.dataset.tip = el.title;
      if (!el.textContent.trim() && !el.getAttribute("aria-label")) el.setAttribute("aria-label", el.title);
      el.removeAttribute("title");
    }
    return el.dataset.tip;
  }
  function showTip(el, wait) {
    const text = tipText(el);
    if (!text || el === tipFor) return;
    hideTip(); tipFor = el;
    tipTimer = setTimeout(() => {
      if (!el.isConnected) return;
      tip = document.createElement("div"); tip.className = "tip"; tip.textContent = text;
      document.body.appendChild(tip);
      const r = el.getBoundingClientRect(), b = tip.getBoundingClientRect();
      const below = r.bottom + 8 + b.height < innerHeight;
      tip.style.left = Math.max(8, Math.min(innerWidth - b.width - 8, r.left + r.width / 2 - b.width / 2)) + "px";
      tip.style.top = (below ? r.bottom + 8 : r.top - b.height - 8) + "px";
    }, wait);
  }
  document.addEventListener("pointerover", (e) => {
    if (e.pointerType === "touch") return;
    const el = e.target.closest?.("[title], [data-tip]");
    if (el) showTip(el, 450); else hideTip();
  });
  document.addEventListener("focusin", (e) => {
    const el = e.target.closest?.("[title], [data-tip]");
    if (el && el.matches(":focus-visible") && el.tagName === "BUTTON") showTip(el, 250); else hideTip();
  });
  for (const ev of ["pointerdown", "keydown", "wheel"]) document.addEventListener(ev, hideTip, { capture: true, passive: true });
  // Vorlese-Programme brauchen den Namen reiner Symbol-Knöpfe von Anfang an
  function nameButtons(root = document) {
    for (const b of root.querySelectorAll("button[title]")) if (!b.textContent.trim() && !b.getAttribute("aria-label")) b.setAttribute("aria-label", b.title);
  }

  // ---------------------------------------------------------------- Meldung am unteren Rand, auf Wunsch mit einer Aktion
  let toastTimer = null;
  function toast(msg, ms = 2600, action = null) {
    const t = $("toast"); t.textContent = "";
    const s = document.createElement("span"); s.textContent = msg; t.appendChild(s);
    t.classList.toggle("act", !!action);
    if (action) {
      const b = document.createElement("button"); b.textContent = action.label;
      b.onclick = () => { t.classList.remove("on", "act"); action.fn(); }; t.appendChild(b);
      ms = Math.max(ms, 6000);
    }
    t.classList.add("on");
    clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove("on", "act"), ms);
  }

  // ---------------------------------------------------------------- Rückfrage oder Eingabe; liefert true/Text oder null
  function ask({ title, text = "", ok = "OK", cancel = "Abbrechen", input = null, placeholder = "", word = null }) {
    // word: Start eines Geräts. OK geht erst, wenn das Wort getippt ist (word: "" = Vorauswahl auf Abbrechen)
    if (word) input = "";
    hideTip();
    return new Promise((resolve) => {
      const d = document.createElement("dialog"), id = "ask" + Date.now();
      d.setAttribute("aria-labelledby", id);
      d.innerHTML = `<form method="dialog"><h2 id="${id}">${esc(title)}</h2>${text ? `<p>${esc(text)}</p>` : ""}` +
        (input !== null ? `<input type="text" aria-labelledby="${id}" placeholder="${esc(placeholder)}">` : "") +
        `<div class="acts"><button type="button" class="btn">${esc(cancel)}</button><button class="btn primary" value="ok">${esc(ok)}</button></div></form>`;
      document.body.appendChild(d);
      const field = d.querySelector("input");
      if (field) field.value = input;
      const go = d.querySelector(".primary");
      if (word) { go.disabled = true; field.oninput = () => { go.disabled = field.value.trim().toLowerCase() !== word; }; }
      d.querySelector("button[type=button]").onclick = () => d.close("");
      d.onclick = (e) => {                               // Klick daneben schließt
        const r = d.getBoundingClientRect();
        if (e.target === d && (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)) d.close("");
      };
      d.addEventListener("keydown", (e) => e.stopPropagation());
      d.onclose = () => { const yes = d.returnValue === "ok"; d.remove(); resolve(yes ? (field ? field.value.trim() : true) : null); };
      d.showModal();
      if (field) { field.focus(); const dot = field.value.lastIndexOf("."); field.setSelectionRange(0, dot > 0 ? dot : field.value.length); }
      else (word === "" ? d.querySelector("button[type=button]") : go).focus();
    });
  }

  /** Eine Auswahl mit Erklärungen: options = [{ key, icon, label, text }]. Ergebnis: key oder null (abgebrochen). */
  function choose({ title, text = "", options }) {
    closeMenu(); hideTip();
    return new Promise((resolve) => {
      const d = document.createElement("dialog"); d.className = "choose";
      d.innerHTML = `<form method="dialog"><h2>${esc(title)}</h2>${text ? `<p>${esc(text)}</p>` : ""}<div class="choices">` +
        options.map(o => `<button value="${esc(o.key)}">${icon(o.icon)}<span><b>${esc(o.label)}</b><small>${esc(o.text || "")}</small></span></button>`).join("") +
        `</div><div class="acts"><button class="btn" value="">Abbrechen</button></div></form>`;
      document.body.appendChild(d);
      d.addEventListener("keydown", (e) => e.stopPropagation());
      d.onclick = (e) => { if (e.target === d) { const r = d.getBoundingClientRect(); if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) d.close(""); } };
      d.oncancel = () => { d.returnValue = ""; };
      d.onclose = () => { const key = d.returnValue; d.remove(); resolve(key || null); };
      d.showModal(); d.querySelector(".choices button").focus();
    });
  }

  // ---------------------------------------------------------------- Menüs
  // Einträge: { label, icon, info, kbd, fn, href, sel, disabled } · { head: "…" } · "-"
  let menuEl = null, menuAnchor = null;
  function closeMenu(focus = false) {
    if (!menuEl) return;
    menuEl.remove(); menuEl = null;
    menuAnchor.setAttribute("aria-expanded", "false");
    if (focus) menuAnchor.focus();
  }
  function itemButton(it) {
    const b = document.createElement(it.href ? "a" : "button");
    b.className = "item" + (it.sel ? " sel" : "");
    if (it.href) b.href = it.href; else b.type = "button";
    if (it.disabled) b.disabled = true;
    if (it.hint) b.dataset.hint = `${it.label}: ${it.hint}`;                   // für die Erklärzeile
    b.innerHTML = (it.icon ? icon(it.icon) : "") + `<span>${esc(it.label)}</span>` + (it.info ? `<small>${esc(it.info)}</small>` : "") +
      (it.kbd ? `<kbd>${esc(it.kbd)}</kbd>` : "");
    return b;
  }
  function menu(anchor, items) {
    const again = menuEl && menuAnchor === anchor;
    closeMenu(); hideTip();
    if (again) return;
    menuAnchor = anchor; anchor.setAttribute("aria-expanded", "true");
    menuEl = document.createElement("div"); menuEl.className = "menu"; menuEl.setAttribute("role", "menu");
    for (const it of items) {
      if (it === "-") { menuEl.appendChild(document.createElement("hr")); continue; }
      if (it.head) { const h = document.createElement("div"); h.className = "head"; h.textContent = it.head; menuEl.appendChild(h); continue; }
      const b = itemButton(it); b.setAttribute("role", "menuitem");
      if (it.fn) b.onclick = () => { closeMenu(); it.fn(); };
      menuEl.appendChild(b);
    }
    document.body.appendChild(menuEl);
    const r = anchor.getBoundingClientRect(), m = menuEl.getBoundingClientRect();
    menuEl.style.left = Math.max(8, Math.min(r.left, innerWidth - m.width - 8)) + "px";
    menuEl.style.top = r.bottom + 6 + "px";
    menuEl.querySelector(".item:not(:disabled)")?.focus({ preventScroll: true });
    menuEl.addEventListener("keydown", (e) => {
      const list = [...menuEl.querySelectorAll(".item:not(:disabled)")], i = list.indexOf(document.activeElement);
      if (e.key === "Escape" || e.key === "Tab") { e.preventDefault(); e.stopPropagation(); closeMenu(true); return; }
      const to = { ArrowDown: i + 1, ArrowUp: i - 1 + list.length, Home: 0, End: list.length - 1 }[e.key];
      if (to !== undefined) { e.preventDefault(); list[to % list.length].focus(); }
      if (!e.ctrlKey && !e.metaKey) e.stopPropagation();
    });
  }
  document.addEventListener("pointerdown", (e) => { if (menuEl && !menuEl.contains(e.target) && !menuAnchor.contains(e.target)) closeMenu(); }, true);
  window.addEventListener("blur", () => closeMenu());

  // ---------------------------------------------------------------- Befehlssuche (Strg/⌘ + K)
  const norm = (s) => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ß/g, "ss");
  function matches(text, query) { const t = norm(text); return norm(query).split(/\s+/).every(w => t.includes(w)); }
  function palette(groups) {                               // [{ head, items, more }]: „more“ nur bei einer Suche zeigen
    closeMenu(); hideTip();
    if ($("palette").open) return;
    const d = $("palette"), field = $("palInput"), list = $("palList");
    let cur = 0, shown = [];
    const mark = (i) => {
      cur = Math.max(0, Math.min(shown.length - 1, i));
      shown.forEach(([b], j) => { b.classList.toggle("cur", j === cur); b.setAttribute("aria-selected", j === cur); });
      shown[cur]?.[0].scrollIntoView({ block: "nearest" });
    };
    const go = (it) => { d.close(); it.fn(); };
    const fill = () => {
      const q = field.value.trim(); list.innerHTML = ""; shown = [];
      for (const g of groups) {
        if (g.more && !q) continue;
        const hits = g.items.filter(it => !q || matches(it.label + " " + (it.words || ""), q)).slice(0, g.more ? 12 : 40);
        if (!hits.length) continue;
        const h = document.createElement("div"); h.className = "head"; h.textContent = g.head; list.appendChild(h);
        for (const it of hits) {
          const b = itemButton(it); b.tabIndex = -1; b.setAttribute("role", "option");
          b.onclick = () => go(it); list.appendChild(b); shown.push([b, it]);
        }
      }
      if (!shown.length) list.innerHTML = '<p class="empty" style="padding:0 10px">Nichts gefunden. Suche zum Beispiel nach „Export“, „Wellen“ oder „Textil“.</p>';
      mark(0);
    };
    field.value = ""; field.oninput = fill;
    d.onkeydown = (e) => {
      e.stopPropagation();
      if (e.key === "ArrowDown") { e.preventDefault(); mark(cur + 1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); mark(cur - 1); }
      else if (e.key === "Enter") { e.preventDefault(); if (shown[cur]) go(shown[cur][1]); }
      else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); d.close(); }
    };
    d.onclick = (e) => { if (e.target === d) d.close(); };
    fill(); d.showModal(); field.focus();
  }

  // ---------------------------------------------------------------- Beispiel-Galerie
  // Rubriken nach dem Wort vor dem Doppelpunkt im Titel; unbekannte Wörter landen in „Weitere“.
  const CATS = [
    ["Grundlagen", []], ["Animation und Live", ["Animation", "Live", "Live-Coding", "Interaktiv", "OSC", "Ton", "Shader-Animation"]],
    ["Muster und Ornament", ["Muster", "Ornament", "Textil"]], ["Natur und Simulation", ["Wachstum", "Simulation", "Leben"]],
    ["Mathematik", ["Mathe"]], ["Farbe und Material", ["Material"]], ["Bild und Glitch", ["Bild", "Pixel", "Glitch"]],
    ["Räumlich", ["3D", "3D-Animation", "3D interaktiv", "3D für den Plotter"]], ["Grafikkarte", ["Shader", "GPU"]],
    ["Plakat, Karte, Edition", ["Plakat", "Karte", "Großformat", "Edition", "Daten"]], ["Bausteine", ["Bausteine"]],
  ];
  function category(ex) {
    const m = /^([^:–]{2,24}):/.exec(ex.title);
    if (!m) return "Grundlagen";
    const hit = CATS.find(([, words]) => words.includes(m[1].trim()));
    return hit ? hit[0] : "Weitere";
  }
  const gal = { lang: "python", cat: "Alle", list: {}, open: null, thumb: null, queue: [], busy: false, made: new Map() };
  const LANGS = { python: "Python", p5: "p5.js", processing: "Processing", r: "R", kotlin: "Kotlin", hydra: "Hydra", openscad: "OpenSCAD", openframeworks: "openFrameworks", typescript: "TypeScript", three: "Three.js" };
  const nr = (ex) => parseInt(/\d+/.exec(ex.name)?.[0] ?? 0, 10);
  const seen = "IntersectionObserver" in window && new IntersectionObserver((entries) => {
    for (const e of entries) if (e.isIntersecting) { seen.unobserve(e.target); gal.queue.push(e.target); makeThumbs(); }
  }, { rootMargin: "100px" });

  async function makeThumbs() {                            // fehlende Vorschaubilder der Reihe nach rechnen
    if (gal.busy) return;
    gal.busy = true;
    while (gal.queue.length && $("gallery").classList.contains("on")) {
      const box = gal.queue.shift();
      if (!box.isConnected) continue;
      try { const html = await gal.thumb(box._ex); gal.made.set(box._ex.name, html); if (box.isConnected && html) box.innerHTML = html; }
      catch (e) { /* das Symbol bleibt stehen */ }
    }
    gal.queue = []; gal.busy = false;
  }
  function thumbBox(box, ex) {
    const symbol = () => { box.innerHTML = icon(gal.lang === "python" ? "image" : "code-xml"); };
    if (gal.lang !== "python") { symbol(); return; }
    if (gal.made.has(ex.name)) { box.innerHTML = gal.made.get(ex.name); return; }
    const img = new Image(); img.loading = "lazy"; img.alt = "";
    img.onerror = () => { symbol(); box._ex = ex; if (gal.thumb && seen) seen.observe(box); };
    img.src = `thumbs/${encodeURIComponent(ex.name)}.webp`;
    box.appendChild(img);
  }
  function drawCats() {
    const box = $("galCats"); box.innerHTML = "";
    const all = gal.list.python || [], count = {};
    for (const ex of all) count[category(ex)] = (count[category(ex)] || 0) + 1;
    const add = (label, n, on, fn) => {
      const b = itemButton({ label, info: String(n) }); b.setAttribute("aria-pressed", on);
      b.onclick = () => { fn(); drawCats(); drawTiles(); $("galGrid").scrollTop = 0; }; box.appendChild(b);
    };
    const py = gal.lang === "python";
    add("Alle", all.length, py && gal.cat === "Alle", () => { gal.lang = "python"; gal.cat = "Alle"; });
    for (const [c] of [...CATS, ["Weitere"]]) if (count[c]) add(c, count[c], py && gal.cat === c, () => { gal.lang = "python"; gal.cat = c; });
    const h = document.createElement("div"); h.className = "head"; h.textContent = "Andere Sprachen"; box.appendChild(h);
    for (const [l, name] of Object.entries(LANGS)) {
      if (l !== "python" && (gal.list[l] || []).length) add(name, gal.list[l].length, gal.lang === l, () => { gal.lang = l; gal.cat = "Alle"; });
    }
  }
  function drawTiles() {
    const grid = $("galGrid"), q = $("galSearch").value.trim(); grid.innerHTML = ""; gal.queue = [];
    const asked = Number(q.replace(/^nr\.?\s*/i, "")) || 0;          // die gesuchte Nummer steht vor allen anderen Treffern
    const list = [...(gal.list[gal.lang] || [])].sort((a, b) => (nr(b) === asked) - (nr(a) === asked) || nr(a) - nr(b))
      .filter(ex => (q || gal.cat === "Alle" || gal.lang !== "python" || category(ex) === gal.cat) &&
                    (!q || nr(ex) === asked || matches(ex.title + " " + ex.name + " " + ex.source.slice(0, 700), q)));
    for (const ex of list) {
      const b = document.createElement("button"); b.className = "tile"; b.type = "button";
      const m = /^([^:–]{2,24}):\s*(.+)$/.exec(ex.title), rest = m ? m[2] : ex.title;
      const [name, ...sub] = rest.split(/\s+–\s+/);
      b.innerHTML = `<div class="img"></div><div class="t"><b>${esc(name)}</b><small><i class="nr">Nr. ${nr(ex)}</i>${esc(sub.join(" – ") || (m ? m[1] : ""))}</small></div>`;
      b.dataset.hint = `Beispiel Nr. ${nr(ex)}, ${name}: Öffnet dieses Werk mit seinem Code und seinen Reglern. Das Beispiel selbst bleibt, wie es ist.`;
      thumbBox(b.firstChild, ex);
      b.onclick = () => gal.open(ex, gal.lang);
      grid.appendChild(b);
    }
    if (!list.length) grid.innerHTML = `<p class="none">Kein Beispiel passt zu „${esc(q)}“. Ein kürzeres Wort findet meist mehr.</p>`;
  }
  function openGallery(lists, lang, open, thumb) {
    Object.assign(gal, { list: lists, open, thumb });
    if (gal.lang !== lang) { gal.lang = lang; gal.cat = "Alle"; }
    $("galSearch").value = ""; $("galSearch").oninput = drawTiles;
    $("gallery").classList.add("on"); drawCats(); drawTiles();
    $("galSearch").focus({ preventScroll: true });
  }
  const closeGallery = () => { $("gallery").classList.remove("on"); };

  // ---------------------------------------------------------------- Regler: Füllstand als CSS-Variable
  function fillRange(i) {
    const lo = +i.min || 0, hi = i.max === "" ? 100 : +i.max;
    i.style.setProperty("--p", (hi > lo ? 100 * (i.value - lo) / (hi - lo) : 0) + "%");
  }
  document.addEventListener("input", (e) => { if (e.target.type === "range") fillRange(e.target); }, true);

  // ---------------------------------------------------------------- Aufteilung: Bereiche rechts, Spaltenbreiten, Konsole
  const body = document.body, relayout = () => window.dispatchEvent(new Event("resize"));
  const phone = matchMedia("(max-width: 760px)"), narrow = matchMedia("(max-width: 1150px)");
  function panel(name, toggle = false) {
    const buttons = [...document.querySelectorAll(".rail button[data-panel]")];
    const usable = (b) => getComputedStyle(b).display !== "none";
    let b = buttons.find(x => x.dataset.panel === name);
    if (!b || !usable(b)) { b = buttons[0]; name = b.dataset.panel; }
    const wasCode = body.classList.contains("phone-code");
    body.classList.remove("phone-code");
    const closed = body.classList.contains("no-side");
    const hide = toggle && !phone.matches && !closed && !wasCode && prefs.panel === name;
    body.classList.toggle("no-side", hide);
    for (const p of document.querySelectorAll(".panel")) p.classList.toggle("on", p.id === "panel-" + name);
    for (const x of buttons) x.setAttribute("aria-pressed", x === b && !hide);
    $("railCode").setAttribute("aria-pressed", "false");
    remember({ panel: name, side: !hide });
    if (hide !== closed) relayout();
  }
  function checkPanel() {                                  // andere Sprache: Bereiche, die es dort nicht gibt, verlassen
    const b = document.querySelector('.rail button[aria-pressed="true"][data-panel]');
    if (b && getComputedStyle(b).display === "none") panel("params");
  }
  function showCode() {                                    // nur am Telefon: Code statt eines Bereichs
    body.classList.add("phone-code"); $("railCode").setAttribute("aria-pressed", "true"); relayout();
  }
  function toggleEditor(on = body.classList.contains("no-editor")) {
    body.classList.toggle("no-editor", !on); remember({ editor: on });
    $("editorBtn").classList.toggle("on", !on); relayout();
  }
  function soloImage() {                                   // „Nur Bild“: beide Seiten weg, nochmals: beide zurück
    const solo = body.classList.contains("no-editor") && body.classList.contains("no-side");
    toggleEditor(solo);
    if (solo) panel(prefs.panel); else if (!body.classList.contains("no-side")) panel(prefs.panel, true);
  }
  function toggleConsole(open = body.classList.contains("no-console"), keep = true) {
    body.classList.toggle("no-console", !open); $("consoleHead").setAttribute("aria-expanded", open);
    if (keep) remember({ console: open });
    if (cmRefresh) cmRefresh();
  }
  let cmRefresh = null;
  // offen nur, wenn eine Skizze etwas ausgibt; wer sie selbst auf- oder zuklappt, behält seine Wahl
  function consoleOutput(any) { if (prefs.console === undefined && any === body.classList.contains("no-console")) toggleConsole(any, false); }
  function splitter(el, axis, varName, sizeOf, sign, min, max) {
    const root = document.documentElement;
    const name = () => typeof varName === "function" ? varName() : varName;
    const set = (px) => {
      px = Math.round(Math.max(min, Math.min(max(), px)));
      root.style.setProperty(name(), px + "px"); remember({ [name()]: px }); relayout();
    };
    el.tabIndex = 0; el.setAttribute("role", "separator"); el.setAttribute("aria-orientation", axis === "x" ? "vertical" : "horizontal");
    el.onpointerdown = (e) => {
      e.preventDefault(); el.setPointerCapture(e.pointerId); el.classList.add("drag");
      const start = axis === "x" ? e.clientX : e.clientY, size = sizeOf();
      el.onpointermove = (m) => set(size + sign * ((axis === "x" ? m.clientX : m.clientY) - start));
      el.onpointerup = el.onpointercancel = () => { el.onpointermove = null; el.classList.remove("drag"); };
    };
    el.ondblclick = () => { root.style.removeProperty(name()); remember({ [name()]: undefined }); relayout(); };
    el.onkeydown = (e) => {
      const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
      if (d) { e.preventDefault(); e.stopPropagation(); set(sizeOf() + sign * d * 24); }
    };
  }
  function initLayout(refresh) {
    cmRefresh = refresh;
    for (const k of Object.keys(prefs)) if (k.startsWith("--") && prefs[k]) document.documentElement.style.setProperty(k, prefs[k] + "px");
    const col = document.querySelector(".editor-col"), side = document.querySelector(".side"), con = document.querySelector(".consolebox");
    splitter($("splitEdit"), "x", () => body.classList.contains("nodes") ? "--w-nodes" : "--w-edit", () => col.offsetWidth, 1, 300,
             () => innerWidth - (body.classList.contains("no-side") ? 0 : side.offsetWidth) - 68 - 320);
    splitter($("splitSide"), "x", "--w-side", () => side.offsetWidth, -1, 270, () => Math.min(560, innerWidth - 700));
    splitter($("splitConsole"), "y", "--h-console", () => con.offsetHeight, -1, 64, () => innerHeight * .6);
    for (const b of document.querySelectorAll(".rail button[data-panel]")) b.onclick = () => panel(b.dataset.panel, true);
    $("railCode").onclick = showCode;
    $("editorBtn").onclick = () => toggleEditor();
    $("consoleHead").onclick = () => toggleConsole();
    if (prefs.editor === false && !phone.matches) toggleEditor(false);
    toggleConsole(prefs.console === true, false);
    panel(prefs.panel || "params");
    if ((prefs.side === false || (narrow.matches && prefs.side === undefined)) && !phone.matches) panel(prefs.panel, true);
    nameButtons();
  }

  // Aufteilung merken und wiederherstellen (Arbeitsbereiche, werkbank.js)
  const WIDTHS = ["--w-edit", "--w-nodes", "--w-side", "--h-console"];
  const layout = () => ({ editor: !body.classList.contains("no-editor"), side: !body.classList.contains("no-side"), panel: prefs.panel || "params",
    console: !body.classList.contains("no-console"), sizes: Object.fromEntries(WIDTHS.filter(k => prefs[k]).map(k => [k, prefs[k]])) });
  function applyLayout(l) {
    for (const k of WIDTHS) {
      const px = Number(l.sizes?.[k]);
      if (px > 0) document.documentElement.style.setProperty(k, Math.round(px) + "px"); else document.documentElement.style.removeProperty(k);
      remember({ [k]: px > 0 ? Math.round(px) : undefined });
    }
    toggleEditor(l.editor !== false);
    panel(l.panel || "params");
    if (l.side === false) panel(prefs.panel, true);
    toggleConsole(!!l.console);
    relayout();
  }

  // ---------------------------------------------------------------- Lineale: echte Einheiten der Leinwand, Marken folgen der Maus
  const mouse = { x: null, y: null };
  function rulers(sheet, stage, width, height) {
    if (phone.matches || !width) return;
    const s = stage.getBoundingClientRect(), r = sheet.getBoundingClientRect(), css = getComputedStyle(document.documentElement);
    const muted = css.getPropertyValue("--muted").trim(), line = css.getPropertyValue("--line2").trim(), hot = css.getPropertyValue("--mark").trim();
    const dpr = devicePixelRatio || 1, k = r.width / width;
    const raw = 75 / k, p10 = 10 ** Math.floor(Math.log10(raw)), step = p10 * [1, 2, 5, 10].find(f => f * p10 >= raw - 1e-9);   // runde Schritte
    for (const [c, across] of [[$("rulerX"), true], [$("rulerY"), false]]) {
      const len = across ? s.width : s.height, off = across ? r.left - s.left : r.top - s.top, total = across ? width : height;
      const W = across ? len : 20, H = across ? 20 : len;
      if (c.width !== Math.round(W * dpr) || c.height !== Math.round(H * dpr)) { c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); }
      const g = c.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H);
      g.font = '500 9.5px "Instrument Sans", sans-serif'; g.textBaseline = "alphabetic";
      const sub = step / 5;
      for (let i = Math.max(0, Math.floor((20 - off) / k / sub)); i * sub <= total + 1e-9; i++) {
        const p = Math.round(off + i * sub * k) + .5, major = i % 5 === 0;
        if (p < 20) continue; if (p > len) break;
        g.strokeStyle = major ? muted : line; g.beginPath();
        if (across) { g.moveTo(p, major ? 7 : 14); g.lineTo(p, 20); } else { g.moveTo(major ? 7 : 14, p); g.lineTo(20, p); }
        g.stroke();
        if (!major) continue;
        const label = (+(i * sub).toFixed(4)).toLocaleString("de-AT", { useGrouping: false }); g.fillStyle = muted;
        if (across) g.fillText(label, p + 3, 11);
        else { g.save(); g.translate(11, p + 3); g.rotate(-Math.PI / 2); g.textAlign = "right"; g.fillText(label, -6, 0); g.restore(); }
      }
      const m = across ? mouse.x : mouse.y;
      if (m !== null && m > 20) { g.fillStyle = hot; if (across) g.fillRect(m - .75, 0, 1.5, 20); else g.fillRect(0, m - .75, 20, 1.5); }
    }
  }

  applyTheme();
  return { $, esc, icon, nr, setIcon, toast, ask, choose, menu, closeMenu, palette, openGallery, closeGallery, category, fillRange, panel, checkPanel, showCode,
           toggleEditor, soloImage, toggleConsole, consoleOutput, initLayout, layout, applyLayout, rulers, mouse, setTheme, theme: () => prefs.theme || "auto", nameButtons };
})();
