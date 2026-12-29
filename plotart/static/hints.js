/* Erklärzeile ganz unten: sagt zu allem unter der Maus oder unter dem Tastaturfokus, was es ist und was es macht.
   Text: Attribut data-hint="Name: Erklärung", sonst die Liste TEXTS (nach Element), sonst title und Beschriftung.
   Eigene Quellen: Hints.source(fn), fn(ziel, ereignis) → Text oder null. Keine Abhängigkeiten, auch in lernen.html verwendbar. */
const Hints = (() => {
  const line = document.getElementById("hintline");
  const TEXTS = {}, sources = [];
  let on = true, shown = "";
  try { on = localStorage.getItem("plotart-erklaerzeile") !== "false"; } catch (e) { /* privater Modus */ }

  const label = (el) => (el.getAttribute("aria-label") || el.textContent || "").replace(/\s+/g, " ").trim().slice(0, 60);
  /** Der Text eines Elements oder des nächsten, das einen hat */
  function textOf(start, event) {
    for (const fn of sources) { const t = fn(start, event); if (t) return t; }
    const box = start.closest("label"), field = box && (box.control || box.querySelector("input, select"));
    if (field && !box.dataset.hint && field.id && TEXTS["#" + field.id]) return TEXTS["#" + field.id];      // Beschriftung zählt wie ihr Feld
    for (let el = start; el && el !== document.body; el = el.parentElement) {
      if (el.dataset?.hint) return el.dataset.hint;
      if (el.id && TEXTS["#" + el.id]) return TEXTS["#" + el.id];
      for (const key in TEXTS) if (/[ .[]/.test(key) && el.matches(key)) return TEXTS[key];
      const tip = el.dataset?.tip || el.title;
      if (tip) { const name = label(el), text = tip.split("\n")[0]; return name && !text.startsWith(name) && name !== text ? `${name}: ${text}` : text; }
      if (el.matches("label") && el.querySelector("input, select")) return label(el);
    }
    return "";
  }
  function show(text) {
    if (!line || text === shown) return;
    shown = text; line.textContent = "";
    const cut = text.indexOf(": ");
    if (cut > 0 && cut < 70) { const b = document.createElement("b"); b.textContent = text.slice(0, cut); line.append(b, text.slice(cut + 1)); }
    else line.textContent = text;
    line.parentElement.classList.toggle("hinting", !!text);
  }
  const update = (e) => { if (on && e.target instanceof Element) show(textOf(e.target, e)); };
  document.addEventListener("pointerover", update, { passive: true });
  document.addEventListener("focusin", (e) => { if (e.target.matches?.(":focus-visible") && !e.target.closest(".CodeMirror")) update(e); });
  document.addEventListener("pointerleave", () => show(""));
  function toggle(v) { on = v; try { localStorage.setItem("plotart-erklaerzeile", String(v)); } catch (e) { /* nur für jetzt */ } if (!v) show(""); }
  return { add: (more) => Object.assign(TEXTS, more), source: (fn) => sources.unshift(fn), show, toggle, textOf, get on() { return on; } };
})();
