// Eingebauter Kurs: Lektionen aus plotart/course.py, Fortschritt und eigener Code je Lektion bleiben im Browser gespeichert.
"use strict";
window.Course = (() => {
  const { $, esc, icon, toast } = UI;
  let list = null, open = null, memo = { done: {}, code: {} }, gen = 0;
  const remember = () => Extras.store("plotart-kurs", memo);
  // kleine Auszeichnung der Texte: ``` Code ```, `Code`, **fett**, Leerzeile oder Zeilenende = Absatz
  function rich(text) {
    return text.split("```").map((part, i) => i % 2 ? `<pre>${esc(part.trim())}</pre>` :
      part.trim().split("\n").filter(Boolean).map(l => `<p>${esc(l).replace(/`([^`]+)`/g, "<code>$1</code>").replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>")}</p>`).join("")).join("");
  }
  async function show() {
    if (!list) {
      try { list = (await backend.call("course_lessons", {})).lessons; } catch (e) { $("courseBody").textContent = e.message; return; }
    }
    open ||= list.find(l => l.key === memo.last) || null;             // nach dem Neuladen geht es dort weiter
    open ? drawLesson() : drawList();
  }
  function drawList() {
    open = null; gen++;
    $("courseHead").textContent = "Kurs"; $("courseList").hidden = true;
    const done = list.filter(l => memo.done[l.key]).length, next = list.find(l => !memo.done[l.key]);
    $("courseBody").innerHTML = `<p class="empty">Von der ersten Form bis zum eigenen Werk, in ${list.length} kurzen Lektionen. Vorkenntnisse brauchst du keine.</p>` +
      `<div class="coursebar" role="progressbar" aria-valuenow="${done}" aria-valuemax="${list.length}" aria-label="${done} von ${list.length} Lektionen geschafft"><i style="width:${100 * done / list.length}%"></i></div><ol class="lessons"></ol>`;
    const ol = $("courseBody").querySelector("ol");
    list.forEach((l, i) => {
      const li = document.createElement("li");
      li.innerHTML = `<button class="${l === next ? "next" : ""}"><i>${i + 1}</i><b>${esc(l.title)}</b><small>${esc(l.about)}</small>${memo.done[l.key] ? icon("check") : ""}</button>`;
      li.firstChild.onclick = () => start(l); ol.appendChild(li);
    });
  }
  const inLesson = () => memo.last && state.lang === "python" && !state.file;                // im Editor liegt eine Lektion
  function keep() { if (inLesson()) { memo.code[memo.last] = getCode(); remember(); } }      // eigener Stand der Lektion
  function left() {                                          // aus resetUndo(): eine andere Skizze wurde geladen
    if (memo.last && memo.code[memo.last] !== getCode()) { memo.last = null; remember(); }
  }
  async function start(l, fresh = false) {
    if (inLesson()) keep(); else if (!await confirmDiscard()) return;
    const source = !fresh && memo.code[l.key] || l.code;
    open = l;
    await Extras.openDoc({ lang: "python", source, seed: 1 }, false);
    memo.last = l.key; memo.code[l.key] = source; remember();
    if (NodeEditor.isActive()) NodeEditor.toggle();
    if (document.body.classList.contains("no-editor")) UI.toggleEditor(true);
    drawLesson();
  }
  function drawLesson() {
    const i = list.indexOf(open), next = list[i + 1];
    $("courseHead").textContent = `${i + 1}. ${open.title}`; $("courseList").hidden = false;
    $("courseBody").innerHTML = `<div class="lesson">${rich(open.text)}
      <div class="task"><h3>Aufgabe</h3>${rich(open.task)}<ul class="checks">${open.checks.map(c => `<li>${icon("circle")}<span>${esc(c)}</span></li>`).join("")}</ul></div>
      <div id="lessonDone" hidden><p class="done">Geschafft!</p>${next ? `<button class="btn primary wide" data-do="next">Weiter: ${esc(next.title)}</button>` : "<p>Das war die letzte Lektion. Stöbere jetzt in den Beispielen (Taste B): Jedes davon kannst du verändern.</p>"}</div>
      <div class="acts"><button class="btn small" data-do="hint">${icon("lightbulb")}Tipp</button><button class="btn small" data-do="solution">Lösung zeigen</button><button class="btn small" data-do="again">Neu beginnen</button></div>
      <div id="lessonExtra"></div></div>`;
    for (const b of $("courseBody").querySelectorAll("[data-do]")) b.onclick = () => ({
      next: () => start(next), again: () => start(open, true),
      hint: () => { $("courseBody").querySelector("#lessonExtra").innerHTML = `<h3>Tipp</h3>${rich(open.hint)}`; },
      solution: () => {
        const box = $("courseBody").querySelector("#lessonExtra");
        box.innerHTML = `<h3>Eine mögliche Lösung</h3><pre>${esc(open.solution)}</pre><button class="btn small">In den Editor übernehmen</button>`;
        box.querySelector("button").onclick = () => { if (cm) { cm.setValue(open.solution); if (!state.live) run(0); } };
      } })[b.dataset.do]();
    $("panel-course").scrollTop = 0;
    check();
  }
  async function check() {                                   // nach jedem Bild: welche Ziele sind erreicht?
    if (!inLesson() || !open || memo.last !== open.key) return;
    const id = ++gen, l = open;
    let r;
    try { r = await backend.call("course_check", { key: l.key, source: getCode(), params: state.params, seed: state.seed }); } catch (e) { return; }
    if (id !== gen || open !== l || !r.checks) return;
    [...$("courseBody").querySelectorAll(".checks li")].forEach((li, i) => {
      li.classList.toggle("ok", r.checks[i].ok); li.querySelector("use").setAttribute("href", "icons.svg#" + (r.checks[i].ok ? "check" : "circle"));
    });
    $("courseBody").querySelector("#lessonDone").hidden = !r.done;
    if (r.done && !memo.done[l.key]) { memo.done[l.key] = Date.now(); remember(); toast(`Lektion „${l.title}“ geschafft`); }
  }
  function pictured() { keep(); check(); }
  function init() {
    memo = { done: {}, code: {}, ...(Extras.store("plotart-kurs") || {}) };
    $("courseList").onclick = () => { keep(); drawList(); };
    new MutationObserver(() => { if ($("panel-course").classList.contains("on") && !$("courseBody").firstChild) show(); }).observe($("panel-course"), { attributes: true, attributeFilter: ["class"] });
    if ($("panel-course").classList.contains("on")) setTimeout(show, 0);
  }
  const commands = () => [{ label: "Kurs: Generative Kunst lernen", icon: "graduation-cap", fn: () => UI.panel("course"), words: "lernen anfänger einstieg lektion tutorial" }];
  return { init, pictured, left, commands };
})();
