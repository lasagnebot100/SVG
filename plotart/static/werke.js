/* plotart Studio – ein Werk ist offen: alles, was dazugehört, wechselt gemeinsam.
   fresh() räumt bei jedem anderen Werk sofort auf (Titel, Regler, Ebenen, Bild, laufender Interaktiv-Modus),
   changeLang() fragt beim Wechsel der Sprache nach (übersetzen, neu beginnen, letztes Werk), nodes() hält den Knopf „Bausteine“ aktuell. */
const Werke = (() => {
  const $ = (id) => document.getElementById(id);
  let pending = null;                                       // Titel des Werks, das noch nie fertig gezeichnet wurde

  // ---------------------------------------------------------------- ein anderes Werk
  function fresh(src, keep = false) {
    nodes(src);
    if (keep) return;
    pending = titleOf(src); Areas.opened();
    if (live.on) stopLive(true);
    stopAnimation(true);
    updateConcept(src); showFeatures({}); Werkbank.cleared();
    state.specs = []; state.specSig = null; state.features = {};
    $("params").innerHTML = '<p class="empty">Die Regler erscheinen, sobald das Werk gerechnet ist.</p>';
    $("svgView").replaceChildren(); $("sheet").classList.add("stale");
    $("console").innerHTML = "";
    $("status").innerHTML = "";
  }
  /** Bis das Bild gerechnet ist, steht das Vorschaubild des Beispiels da */
  function preview(ex, lang) {
    if (lang !== "python" || !pending || !ex.name) return;
    const img = new Image(); img.alt = ""; img.className = "pre";
    img.onload = () => { if (pending && getCode() === ex.source) $("svgView").replaceChildren(img); };
    img.src = `thumbs/${encodeURIComponent(ex.name)}.webp`;
  }
  /** Ergebnis eines Laufs: Ein neues Werk mit Fehler bekommt eine klare Ansage statt der Reste des vorigen */
  function done(error) {
    if (!pending) return;
    pending = null;
    if (!error) return;
    $("svgView").replaceChildren();
    $("params").innerHTML = '<p class="empty">Dieses Werk hat noch einen Fehler. Die Regler erscheinen, sobald es läuft.</p>';
    state.specSig = null;
  }
  const titleOf = (src) => ((/^\s*(?:"""|'''|\/\/|#)\s*(.+?)\s*(?:"""|''')?\s*$/m.exec(src.split("\n", 1)[0]) || [])[1] || "Unbenanntes Werk").slice(0, 80);

  /** Nummer und Art des offenen Werks: „Beispiel Nr. 44 in Python“, „Werk Nr. 7“ */
  function label(src = getCode()) {
    const lang = names()[state.lang] || state.lang, ex = !state.file && (exampleLists()[state.lang] || []).find(e => e.source === src);
    if (ex) return `Beispiel Nr. ${UI.nr(ex)} in ${lang}`;
    const nr = state.file && state.numbers?.[state.file];
    return (nr ? `Werk Nr. ${nr}` : state.file ? "Gespeichert" : "Noch nicht gespeichert") + ", " + lang;
  }

  // ---------------------------------------------------------------- Bausteine: nur, wenn dieses Werk welche hat
  const hasNodes = (src = getCode()) => state.lang === "python" && src.includes("\n# plotart-bausteine ");
  function nodes(src = getCode()) {
    const ok = hasNodes(src), b = $("nodesBtn");
    b.setAttribute("aria-disabled", !ok); b.classList.toggle("na", !ok);
    b.title = ok ? "Dieses Werk als verbundene Bausteine zeigen" : "Dieses Werk ist als Code geschrieben, Bausteine gibt es dafür nicht";
    b.dataset.hint = ok ? "Bausteine: Zeigt dieses Werk als verbundene Kästchen. Du veränderst es ohne Code, der Code wird mitgeschrieben."
      : "Bausteine: Dieses Werk ist direkt als Code geschrieben und hat keine Bausteine. Ein neues Baustein-Werk beginnst du im Menü des Werks.";
    delete b.dataset.tip;
  }
  $("nodesBtn").onclick = () => {
    if (NodeEditor.isActive()) return;
    if (hasNodes()) NodeEditor.toggle();
    else toast("Dieses Werk ist als Code geschrieben, Bausteine gibt es dafür nicht.", 6000, { label: "Neues Baustein-Werk", fn: newFromNodes });
  };

  // ---------------------------------------------------------------- Sprachen
  const names = () => Object.fromEntries([...$("lang").options].map(o => [o.value, o.text.replace(/ \(.*/, "")]));
  const NEEDS = { processing: "Processing", r: "R", kotlin: "Java 21 oder neuer", openframeworks: "openFrameworks" };
  const SETUP = { processing: "processing", r: "r", kotlin: "java", openframeworks: "openframeworks" };      // Zeilen in der Einrichtung (setup.js)
  /** Was sich übersetzen lässt: von → nach → Funktion, die { source, warnings } liefert */
  const CONVERT = {
    processing: { python: () => backend.call("pde_convert", { source: getCode(), title: "" }) },
    p5: { python: () => backend.call("p5_convert", { source: getCode(), title: "" }) },
  };
  const BUTTON = { openscad: "scadConvert", three: "threeConvert" };      // Modelle: das laufende Bild gibt den Körper heraus
  const converter = (from, to) => to === "python" && BUTTON[from] ? BUTTON[from] : CONVERT[from]?.[to];
  if (names().typescript) CONVERT.p5.typescript = async () => ({ source: getCode(), warnings: [] });      // JavaScript ist gültiges TypeScript

  /** Zustand je Sprache: Wer zurückwechselt, findet sein Werk mit Reglern, Seed und Datei wieder */
  const KEEP = ["params", "keys", "seed", "file", "fileMtime", "savedSource"];
  function swap(to, code = null) {
    const works = state.works ||= {};
    works[state.lang] = Object.fromEntries(KEEP.map(k => [k, state[k]]));
    const back = code === null && state.sources[to] != null ? works[to] || {} : {};
    Object.assign(state, { params: back.params || {}, keys: back.keys || {}, seed: back.seed || state.seed, file: back.file || null,
      fileMtime: back.fileMtime || 0, savedSource: back.savedSource ?? null, specSig: null });
    view.scale = null;
    setLang(to, code);
    updateFileLabel(); persist(); run(0); loadFavorites(); refreshHistory();
  }
  async function translate(to) {
    const from = state.lang, c = converter(from, to), name = names();
    if (typeof c === "string") { $(c).click(); return; }
    let r;
    try { r = await c(); } catch (e) { toast("Übersetzen ging nicht: " + e.message, 6000); return; }
    swap(to, r.source);
    const n = r.warnings.length;
    toast(r.ok === false ? `Übersetzt, aber noch nicht lauffähig. Was fehlt, steht oben im Code. Dein ${name[from]}-Werk ist unverändert.`
      : n ? `Übersetzt. ${n === 1 ? "Ein Hinweis steht" : n + " Hinweise stehen"} oben im Code.` : `Nach ${name[to]} übersetzt. Dein ${name[from]}-Werk ist unverändert.`, 7000);
  }
  /** Auswahl der Sprache: nie still ein anderes Werk zeigen, sondern sagen, was geht */
  async function changeLang(to) {
    const from = state.lang, name = names();
    $("lang").value = from;
    if (to === from) return;
    const can = converter(from, to), last = state.sources[to];
    const pick = await UI.choose({
      title: `Von ${name[from]} zu ${name[to]}`,
      text: (can ? `Dieses Werk lässt sich nach ${name[to]} übersetzen. ` : `Dieses Werk lässt sich nicht nach ${name[to]} übersetzen, die beiden Sprachen bauen Bilder zu verschieden auf. `) +
        `Es bleibt erhalten und ist wieder da, wenn du zu ${name[from]} zurückwechselst.` +
        (NEEDS[to] ? ` ${name[to]} braucht ${NEEDS[to]} auf diesem Computer.` : ""),
      options: [
        can && { key: "translate", icon: "arrow-left-right", label: "Dieses Werk übersetzen", text: "Was sich nicht übertragen lässt, steht als Hinweis im Code." },
        last && { key: "last", icon: "history", label: "Letztes Werk in " + name[to], text: titleOf(last) },
        { key: "new", icon: "file-plus", label: `Neues ${name[to]}-Werk`, text: "Beginnt mit einer kurzen Vorlage." },
        { key: "gallery", icon: "layout-grid", label: `Beispiele in ${name[to]} ansehen`, text: "Eines aussuchen und verändern." },
        DESKTOP && SETUP[to] && { key: "setup", icon: "check", label: `Ist ${NEEDS[to].split(" ")[0]} schon da?`, text: "Öffnet die Einrichtung: nachsehen und bei Bedarf installieren." },
      ].filter(Boolean),
    });
    if (pick === "translate") await translate(to);
    else if (pick === "last") swap(to);
    else if (pick === "new") swap(to, starter(to));
    else if (pick === "gallery") UI.openGallery(exampleLists(), to, loadExample, exampleThumb);
    else if (pick === "setup") Setup.open("einrichtung", SETUP[to]);
  }
  $("lang").onchange = () => changeLang($("lang").value);
  $("convertPde").onclick = () => translate("python");

  return { fresh, preview, done, nodes, hasNodes, changeLang, titleOf, label, names };
})();
