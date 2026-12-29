// Titelbilder der Kurse: rechnet je Kurs die Lösung einer Lektion auf der Lernseite und legt sie als WebP ab.
//   python -m plotart web --port 8799 --no-browser
//   node tools/build_course_covers.js [kurs …]        → plotart/static/kurse/<kurs>.webp  (braucht Playwright)
const { chromium } = require("playwright"), fs = require("fs"), path = require("path");
const PICK = { "ohne-code": "wellen", "python-grundlagen": "drehen", "plotter": "linienband", "p5-grundlagen": "werk", "processing-grundlagen": "werk", "r-grundlagen": "matrix", "python-aufbau": "stroemung",
  "p5-aufbau": "raum", "shader": "verzerren", "typescript": "auswahl", "kotlin-grundlagen": "funktionen", "python-profi": "hoehenlinien", "three": "bewegung" };
(async () => {
  const out = path.join(__dirname, "../plotart/static/kurse"), base = process.env.PLOTART_URL || "http://localhost:8799/lernen.html"; fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ args: ["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"] }), page = await browser.newPage({ viewport: { width: 1900, height: 1100 } });
  for (const [course, lesson] of Object.entries(PICK)) {
    if (process.argv.length > 2 && !process.argv.includes(course)) continue;
    await page.goto("about:blank"); await page.goto(`${base}#${course}/${lesson}`); await page.waitForSelector("[data-do=solution]");
    await page.waitForTimeout(1500); await page.click("[data-do=solution]"); await page.click("#lTake"); await page.click("[data-do=run]").catch(() => {});
    await page.waitForSelector("#lDone:not([hidden])", { timeout: 180000 }); await page.waitForTimeout(3500);
    // mittiges Quadrat aus dem Bild selbst, ohne Bühne rundherum
    const box = await page.evaluate(() => { const e = document.querySelector("#lBild").firstElementChild, r = e.getBoundingClientRect(); let w = r.width, h = r.height, a = 1;
      if (e.naturalWidth) a = e.naturalWidth / e.naturalHeight; if (e.tagName === "IFRAME") a = 0;
      return { x: r.x, y: r.y, w, h, a }; });
    let { x, y, w, h, a } = box; if (a) { const nw = Math.min(w, h * a), nh = nw / a; x += (w - nw) / 2; y += (h - nh) / 2; w = nw; h = nh; }
    const s = Math.floor(Math.min(w, h)) - 4, png = await page.screenshot({ clip: { x: x + (w - s) / 2, y: y + (h - s) / 2, width: s, height: s } });
    const webp = await page.evaluate(async (b64) => { const img = new Image(); img.src = "data:image/png;base64," + b64; await img.decode(); const c = document.createElement("canvas"); c.width = c.height = 480; c.getContext("2d").drawImage(img, 0, 0, 480, 480); return c.toDataURL("image/webp", 0.82).split(",")[1]; }, png.toString("base64"));
    fs.writeFileSync(path.join(out, course + ".webp"), Buffer.from(webp, "base64")); console.log("✓", course, s);
  }
  await browser.close();
})();
