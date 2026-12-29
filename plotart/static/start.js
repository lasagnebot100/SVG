/* plotart Studio – Startseite: arbeiten oder lernen. Zeigt das offene Werk, die letzten Werke und den Stand der Kurse. */
const Start = (() => {
  const $ = (id) => document.getElementById(id), { esc, icon } = UI;
  let began = false;

  const work = (fn) => () => { Areas.go("arbeiten"); fn(); };
  $("startWork").onclick = () => Areas.go("arbeiten");
  $("startNew").onclick = work(() => newSketch("bild"));
  $("startAnim").onclick = work(() => newSketch("animation"));
  $("startNodes").onclick = work(newFromNodes);
  $("startGallery").onclick = work(() => $("galleryBtn").click());
  $("startOpen").onclick = work(() => $("fileIn").click());
  $("startCourse").onclick = () => Areas.go("kurse");
  $("startAlways").onchange = (e) => Extras.store("plotart-startseite", e.target.checked);
  $("startAll").onclick = work(() => Extras.openShelf());

  // Ein paar Zeilen Code und das Bild, das sie zeichnen: Darum geht es in den Kursen
  $("startSpiral").innerHTML = `<pre>for i in range(<b>260</b>):
    w, r = i * <b>2.4</b>, sqrt(i)
    circle(r * cos(w), r * sin(w), <b>0.9</b>)</pre><svg viewBox="-17 -17 34 34" fill="none" stroke="currentColor" stroke-width=".14">` +
    Array.from({ length: 260 }, (_, i) => `<circle cx="${(Math.cos(i * 2.4) * Math.sqrt(i)).toFixed(2)}" cy="${(Math.sin(i * 2.4) * Math.sqrt(i)).toFixed(2)}" r=".45"/>`).join("") + "</svg>";

  /** Das Bild des offenen Werks: so, wie es zuletzt gerechnet wurde */
  function picture() {
    const box = $("startPic");
    if (!state.svg || state.lang === "p5" && !state.svg) { box.innerHTML = icon("image"); return; }
    const url = URL.createObjectURL(new Blob([state.svg.replace(/^<\?xml[^>]*>\s*/, "")], { type: "image/svg+xml" })), img = new Image();
    img.alt = ""; img.onload = () => { box.replaceChildren(img); URL.revokeObjectURL(url); }; img.src = url;
  }
  function current() {
    $("startTitle").textContent = state.file ? state.file.replace(/\.py$/, "") : Werke.titleOf(getCode());
    $("startInfo").textContent = Werke.label();
    picture();
  }
  function course() {
    let last = null;
    try { last = JSON.parse(localStorage.getItem("plotart.lernen") || "null")?.last; } catch (e) { /* noch nie gelernt */ }
    last ||= Extras.store("plotart-kurs")?.last;
    $("startCourse").textContent = last ? "Weiterlernen" : "Kurs beginnen";
  }
  async function recent() {
    const box = $("startRecent"); $("startRecentBox").hidden = !DESKTOP;
    if (!DESKTOP) return;
    try {
      const files = (await backend.call("sketch_files", {})).files.slice(0, 6);
      if (!files.length) { box.innerHTML = '<p class="empty">Hier erscheinen deine gespeicherten Werke.</p>'; return; }
      const { thumbs } = await backend.call("sketch_thumbs", { names: files.map(f => f.name) });
      box.replaceChildren(...files.map((f) => {
        const b = document.createElement("button"); b.type = "button"; b.className = "tile"; b.dataset.hint = `${f.name}: Dieses Werk öffnen und daran weiterarbeiten.`;
        b.innerHTML = `<div class="img">${thumbs[f.name] ? `<img src="data:image/jpeg;base64,${thumbs[f.name]}" alt="">` : icon("file")}</div>` +
          `<div class="t"><b>${esc(f.name.split("/").pop().replace(/\.py$/, ""))}</b><small>${f.nr ? "Nr. " + f.nr : ""}</small></div>`;
        b.onclick = async () => { if (await openFile(f.name)) Areas.go("arbeiten"); };
        return b;
      }));
    } catch (e) { box.textContent = e.message; }
  }
  function open() {
    $("startAlways").checked = Extras.store("plotart-startseite") !== false;
    if (began) { current(); course(); recent(); }
  }
  /** aus Areas.begin(): Werke und Regler sind geladen */
  function ready() { began = true; if (Areas.current === "start") open(); }
  Areas.register("start", { open });
  return { ready, pictured: () => { if (began && Areas.current === "start") current(); } };
})();
