/* plotart Studio – Kunstdruck: ein Fenster für Labor, Druckerei und eigenen Drucker.
   Vorschau und Prüfung rechnet plotart/prints/job.py (print_preview), die Dateien entstehen als Export-Auftrag „print“. */
const Druck = (() => {
  const LEVEL = { fehler: "triangle-alert", warnung: "triangle-alert", hinweis: "lightbulb", ok: "check" };
  // Feld → [id, Art]; dieselben Namen wie in prints/job.py
  const FIELDS = { width: ["prWidth", "n"], border: ["prBorder", "n"], bleed: ["prBleed", "n"], edge: ["prEdge"], mat: ["prMat"], frame: ["prFrame"],
    profile: ["prProfile"], brightness: ["prBright", "n"], format: ["prFormat"], dpi: ["prDpi", "n"], space: ["prSpace"], number: ["prNumber"], ap: ["prAp", "n"],
    title: ["prTitle"], artist: ["prArtist"], stock: ["prStock"], year: ["prYear"], technique: ["prTechnique"], caption: ["prCaption"],
    proof: ["prProof", "b"], register: ["prRegister", "b"], certificate: ["prCert"], intent: ["prIntent"], ink_limit: ["prInk", "n"], marks: ["prMarks", "b"], vector: ["prVector", "b"] };
  const PRESETS = { edge: "auto", mat: "kein", frame: "", brightness: 0, dpi: 300, caption: "keine", certificate: "", intent: "relativ", ink_limit: 300, vector: true, paper: "motiv" };
  const PERSONAL = ["artist", "stock", "technique"];           // gilt für alle Werke
  const PER_WORK = ["title", "number", "year", "ap"];          // gehört zu einem Werk, wird nicht gemerkt
  let info = null, target = "labor", view = "normal", gen = 0, timer = null, last = null, work = null, busy = false;
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem("plotart-druck")) || {}; } catch (e) {}
  const keep = () => { try { localStorage.setItem("plotart-druck", JSON.stringify(saved)); } catch (e) {} };
  const field = (k) => $(FIELDS[k][0]);
  const fill = (sel, pairs) => { sel.innerHTML = pairs.map(([v, t]) => `<option value="${esc(v)}">${esc(t)}</option>`).join(""); };

  // ---------------------------------------------------------------- Einstellungen
  function read() {
    const o = { target };
    for (const [k, [id, kind]] of Object.entries(FIELDS)) {
      const el = $(id);
      o[k] = kind === "b" ? el.checked : kind === "n" ? (el.value === "" ? null : parseFloat(el.value)) : el.value;
    }
    o.paper = $("prPaper").value === "eigenes" ? $("prCustom").value : $("prPaper").value;
    if (!o.bleed && target !== "druckerei") o.bleed = 0;
    return o;
  }
  function remember() {
    const o = read();
    saved.target = target;
    for (const k of PERSONAL) saved[k] = o[k];
    for (const k of [...PERSONAL, ...PER_WORK, "target"]) delete o[k];
    (saved.settings ||= {})[target] = { ...o, paper: $("prPaper").value, custom: $("prCustom").value };
    keep();
  }
  function setTarget(t, fresh = false) {
    if (!fresh) remember();
    target = t;
    const spec = info.targets[t], own = { ...PRESETS, ...spec.defaults, ...saved.settings?.[t] };
    for (const b of $("prTarget").children) b.setAttribute("aria-pressed", b.dataset.target === t);
    $("prHelp").textContent = spec.help + ".";
    fill($("prFormat"), spec.formats);
    fillProfiles();
    $("prPaper").value = own.paper; if (!$("prPaper").value) $("prPaper").value = "motiv";
    $("prCustom").value = own.custom || "";
    for (const [k, [id, kind]] of Object.entries(FIELDS)) {
      if (PERSONAL.includes(k) || PER_WORK.includes(k)) continue;
      if (kind === "b") $(id).checked = !!own[k];
      else { $(id).value = own[k] ?? ""; if (!$(id).value && $(id).tagName === "SELECT") $(id).selectedIndex = 0; }
    }
    if (state.unit !== "mm" && $("prPaper").value === "motiv" && !$("prWidth").value) $("prWidth").value = 200;
    shown(); changed();
  }
  function fillProfiles() {
    const press = target === "druckerei", list = info.profiles.filter(p => !press || p.space === "CMYK"), now = $("prProfile").value;
    fill($("prProfile"), [...(press ? [] : [["", "Keines, Farben wie am Bildschirm"]]), ...list.map(p => [p.id, p.title + (p.ready ? "" : ", noch nicht geladen")])]);
    if ([...$("prProfile").options].some(o => o.value === now)) $("prProfile").value = now;
    $("prProfileLabel").textContent = press ? "Papier der Druckerei" : "Farbvorschau für";
    $("prProfileHelp").textContent = press ? "Muss zum bestellten Papier passen." : "Nur für die Vorschau, die Datei bleibt in RGB. Labore und Papierhersteller bieten das Profil zu ihrem Papier an.";
  }
  function shown() {                                // nur zeigen, was gerade etwas bewirkt
    const format = $("prFormat").value, pdf = ["x4", "x1a", "rgb"].includes(format), motiv = $("prPaper").value === "motiv";
    $("prCustomRow").hidden = $("prPaper").value !== "eigenes";
    $("prEdgeRow").hidden = !(parseFloat($("prBleed").value) > 0) || parseFloat($("prBorder").value) > 0;
    $("prFrameRow").hidden = $("prMat").value === "kein";
    $("prSpaceRow").hidden = pdf;
    $("prPdfMore").hidden = !pdf;
    $("prWidth").placeholder = motiv ? (state.unit === "mm" ? fmtNum(state.width) : "bitte angeben") : "passend";
    $("prBrightV").textContent = `${fmtNum($("prBright").value)} %`;
    $("prBright").style.setProperty("--p", (100 * (+$("prBright").value + 10) / 40) + "%");
    for (const b of $("prView").children) { b.setAttribute("aria-pressed", b.dataset.view === view); b.disabled = b.dataset.view !== "normal" && !$("prProfile").value; }
  }

  // ---------------------------------------------------------------- Vorschau
  const note = (text, err = false) => { $("prNote").textContent = text; $("prNote").classList.toggle("err", err); };
  function changed() { clearTimeout(timer); $("prStart").disabled = true; timer = setTimeout(update, 300); }
  async function update() {
    const mine = ++gen;
    if (view !== "normal" && !$("prProfile").value) { view = "normal"; shown(); }
    $("prSheet").classList.add("old"); note("rechnet …");
    try {
      const r = await backend.call("print_preview", { ...work, settings: read(), view, size: 1100 });
      if (mine !== gen) return;
      last = r; note(""); draw(); checks(r.checks);
      $("prTitle").placeholder = r.title;
      $("prStart").disabled = busy || r.checks.some(c => c.fetch && target === "druckerei");
    } catch (e) { if (mine === gen) { note(e.message, true); $("prChecks").innerHTML = '<span class="empty">Erst wenn die Einstellungen passen.</span>'; $("prAlert").innerHTML = ""; } }
  }
  function draw() {
    if (!last) return;
    const L = last.layout, el = $("prSheet"), img = $("prImg"), trim = $("prTrim"), [pw, ph] = L.page, b = L.bleed, mat = L.mat;
    const outer = mat ? mat.frame : [pw + 2 * b, ph + 2 * b], stage = $("prStage");
    const k = Math.min((stage.clientWidth - 90) / outer[0], (stage.clientHeight - 120) / outer[1]);
    const box = (n, x, y, w, h) => Object.assign(n.style, { left: x * k + "px", top: y * k + "px", width: w * k + "px", height: h * k + "px" });
    el.hidden = false; el.classList.remove("old"); el.classList.toggle("framed", !!mat); el.classList.toggle("cut", !mat && b > 0);
    Object.assign(el.style, { width: outer[0] * k + "px", height: outer[1] * k + "px" });
    img.src = "data:image/png;base64," + last.png_base64;
    let win = el.querySelector(".win");
    if (mat) {
      if (!win) { win = document.createElement("div"); win.className = "win"; el.prepend(win); }
      win.append(img);
      box(win, mat.sides, mat.top, mat.opening[2], mat.opening[3]);
      box(img, -mat.opening[0] - b, -mat.opening[1] - b, pw + 2 * b, ph + 2 * b);
    } else { el.prepend(img); win?.remove(); box(img, 0, 0, pw + 2 * b, ph + 2 * b); }
    box(trim, b, b, pw, ph); trim.hidden = !b || !!mat;
    const cm = (w, h) => `${fmtNum(w / 10)} × ${fmtNum(h / 10)} cm`;
    $("prSize").textContent = [L.full ? cm(pw, ph) : `Bild ${cm(L.picture[2], L.picture[3])} auf ${cm(pw, ph)}`, mat && `Rahmen ${cm(...mat.frame)}`,
      last.vector ? "Vektoren" : `${last.pixels.map(v => v.toLocaleString("de-AT")).join(" × ")} Pixel`, last.megabytes && `ca. ${fmtNum(last.megabytes, 0)} MB`].filter(Boolean).join(" · ");
  }
  function checks(list) {                           // Fehler stehen zusätzlich über dem Knopf
    const row = (c) => `<div class="${esc(c.level)}">${icon(LEVEL[c.level])}<div><b>${esc(c.title)}</b><span>${esc(c.text)}</span>` +
      (c.fetch && info.profiles.some(p => p.id === c.fetch && p.fetch) ? `<br><button class="btn small" data-fetch="${esc(c.fetch)}">Profil von der ICC-Seite holen</button>` : "") + "</div></div>";
    const errors = list.filter(c => c.level === "fehler"), rest = list.filter(c => ["warnung", "hinweis"].includes(c.level)).length;
    $("prChecks").innerHTML = list.map(row).join("");
    $("prAlert").innerHTML = errors.map(row).join("") + (rest ? `<button type="button" class="link">${rest === 1 ? "Ein Hinweis" : rest + " Hinweise"} zum Druck ansehen</button>` : "");
  }

  // ---------------------------------------------------------------- Farbprofile
  $("prChecks").onclick = $("prAlert").onclick = async (e) => {
    if (e.target.closest(".link")) { $("prCheckHead").scrollIntoView({ block: "start", behavior: "smooth" }); return; }
    const b = e.target.closest("[data-fetch]");
    if (!b) return;
    b.disabled = true; b.textContent = "lädt …";
    try { const r = await backend.call("print_profile_fetch", { id: b.dataset.fetch }); info.profiles = r.profiles; fillProfiles(); toast("Profil geladen"); }
    catch (err) { toast(err.message, 9000); }
    changed();
  };
  $("prAdd").onclick = () => $("prFile").click();
  $("prFile").onchange = async () => {
    const f = $("prFile").files[0];
    $("prFile").value = "";
    if (!f) return;
    try {
      const url = await new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = () => no(new Error("Die Datei ließ sich nicht lesen")); r.readAsDataURL(f); });
      const r = await backend.call("print_profile_add", { name: f.name, data: url.slice(url.indexOf(",") + 1) });
      info.profiles = r.profiles; fillProfiles(); $("prProfile").value = r.id;
      if ($("prProfile").value !== r.id) { fillProfiles(); toast("Aufgenommen. Für Druckerei-PDFs braucht es aber ein CMYK-Profil."); } else if (view === "normal") view = "druck";
      shown(); remember(); changed();
    } catch (err) { toast(err.message, 9000); }
  };

  // ---------------------------------------------------------------- Dateien
  $("prStart").onclick = async () => {
    const out = $("prMsg"), button = $("prStart");
    remember(); busy = true; button.disabled = true; out.className = "vidmsg"; out.textContent = "rechnet …";
    let st;
    try {
      const job = st = await backend.call("export_start", { ...work, format: "print", name: fileStem(), settings: read() });
      while (st.state === "running") {
        await new Promise(r => setTimeout(r, 350)); st = await backend.call("export_status", { id: job.id });
        if (st.total > 1) out.textContent = `rechnet … ${Math.round(100 * st.progress / st.total)} %`;
      }
    } catch (e) { st = { state: "error", error: e.message }; }
    busy = false; button.disabled = false;
    if (st.state === "done") {
      out.innerHTML = `✓ Fertig in ${fmtNum(st.seconds)} s · ${fileLink(st)}, entpackt auch im Ordner output/<ul>${st.files.map(f => `<li>${esc(f)}</li>`).join("")}</ul>` +
        (st.reason && target === "druckerei" ? `Als Pixelbild enthalten: ${esc(st.reason)}.` : "");
      out.querySelector("a").click();
    } else { out.className = "vidmsg err"; out.textContent = st.error || "Fehlgeschlagen"; }
  };

  // ---------------------------------------------------------------- Fenster
  async function open(t) {
    try { info = await backend.call("print_options", {}); }
    catch (e) { toast(e.message, 9000); return; }
    if (!$("prTarget").children.length) {
      $("prTarget").innerHTML = Object.entries(info.targets).map(([k, v]) => `<button type="button" class="btn" data-target="${k}">${esc(v.title)}</button>`).join("");
      const papers = info.papers.map(([k, w, h]) => [k, k.endsWith("cm") ? k : `${k} (${fmtNum(w)} × ${fmtNum(h)} cm)`]);
      fill($("prPaper"), [["motiv", "Bild plus Rand"], ...papers, ["eigenes", "Eigenes Format"]]);
      fill($("prFrame"), [["", "Passend wählen"], ...papers.filter(([k]) => !["A6", "A5", "A3+"].includes(k))]);
      for (const [id, table] of [["prMat", info.mats], ["prCaption", info.captions], ["prEdge", info.edges], ["prSpace", info.spaces]]) fill($(id), Object.entries(table));
      for (const k of PERSONAL) field(k).value = saved[k] || (k === "technique" ? "Pigmentdruck" : "");
      $("prYear").value = new Date().getFullYear();
    }
    // Stand der Skizze festhalten: bei Animationen das gerade gezeigte Bild
    const frame = state.animated && !live.on && anim.cur > 0 ? anim.cur : 0;
    const next = { ...sketchPayload(), frame };
    if (!work || work.source !== next.source) { $("prTitle").value = $("prNumber").value = $("prAp").value = $("prMsg").textContent = ""; $("prCert").value = ""; $("prRegister").checked = false; }
    work = next; last = null; view = "normal"; $("prSheet").hidden = true; $("prSize").textContent = "";
    if (state.animated) setPlaying(false);
    $("printOverlay").classList.add("on"); $("printOverlay").querySelector(".plotside").scrollTop = 0;
    setTarget(info.targets[t] ? t : saved.target || "labor", true);
    if (state.animated && live.on) toast("Live-Bilder lassen sich nicht nachrechnen, gedruckt wird das erste Bild der Animation.", 7000);
  }
  function close() { $("printOverlay").classList.remove("on"); gen++; clearTimeout(timer); }

  $("prForm").onsubmit = (e) => e.preventDefault();
  $("prForm").oninput = (e) => {
    if (e.target.id === "prFile") return;
    if (e.target.id === "prPaper" && e.target.value !== "motiv") $("prWidth").value = "";          // das Bild füllt das neue Blatt
    if (e.target.id === "prProfile" && e.target.value && view === "normal") view = "druck";       // wer ein Papier wählt, will es sehen
    shown(); remember(); changed();
  };
  $("prTarget").onclick = (e) => { const b = e.target.closest("[data-target]"); if (b) setTarget(b.dataset.target); };
  $("prView").onclick = (e) => { const b = e.target.closest("[data-view]"); if (b) { view = b.dataset.view; shown(); update(); } };
  $("prClose").onclick = close;
  for (const b of document.querySelectorAll("[data-print]")) b.onclick = () => open(b.dataset.print);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !document.querySelector("dialog[open]")) close(); });
  new ResizeObserver(() => { if ($("printOverlay").classList.contains("on")) draw(); }).observe($("prStage"));

  return { open, close };
})();
