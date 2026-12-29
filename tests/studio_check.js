// Bedienprobe im echten Browser, gestartet von test_studio_browser.py: node studio_check.js <adresse>
const { chromium } = require("playwright");
let bad = 0;
const ok = (name, fine, got = "") => { if (!fine) { bad++; console.log("FEHLER " + name + " " + JSON.stringify(got)); } };
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  page.on("pageerror", (e) => ok("Skriptfehler", false, e.message));
  await page.goto(process.argv[2]);
  await page.waitForFunction(() => document.body.dataset.area && state.shown);
  const area = () => page.evaluate(() => Areas.current);
  const now = () => page.evaluate(() => ({ code: getCode().split("\n")[0], params: state.specs.map((s) => s.name).join(), name: $("fileName").textContent,
    greyed: $("nodesBtn").getAttribute("aria-disabled"), nodes: NodeEditor.isActive(), lang: state.lang }));
  const example = async (nr) => { await page.click("#galleryBtn"); await page.fill("#galSearch", String(nr)); await page.click("#galGrid .tile"); await page.waitForFunction(() => state.specSig !== null && !$("busy").classList.contains("on")); };

  ok("beginnt mit der Startseite", await area() === "start");
  await page.click("#startWork");
  ok("Weiterarbeiten", await area() === "arbeiten");
  await example(6);
  let r = await now();
  ok("Beispiel: Code, Regler, Nummer", /Voronoi/.test(r.code) && /Zellgröße/.test(r.params) && /Nr\. 6/.test(r.name), r);
  ok("Bausteine ausgegraut", r.greyed === "true", r);
  await page.click("#nodesBtn", { force: true });
  r = await now();
  ok("Bausteine laden nichts Fremdes", /Voronoi/.test(r.code) && !r.nodes, r);
  await example(133);
  r = await now();
  ok("Baustein-Werk zeigt Bausteine", r.nodes && r.greyed === "false", r);
  await example(6);
  await page.selectOption("#lang", "r");
  await page.waitForSelector(".choices");
  ok("Sprachwechsel fragt vorher", (await now()).lang === "python");
  await page.keyboard.press("Escape");
  await page.hover("#dice");
  ok("Erklärzeile", /Fassung/.test(await page.textContent("#hintline")), await page.textContent("#hintline"));
  await page.click("#gearBtn");
  ok("Zahnrad", await area() === "einstellungen");
  const sections = await page.$$eval("#setNav .item", (all) => all.length);
  for (let i = 0; i < sections; i++) {
    await page.click(`#setNav .item >> nth=${i}`);
    const full = await page.waitForFunction(() => document.querySelector("#setMain .setbody").textContent.length > 20, null, { timeout: 20000 }).catch(() => null);
    ok("Abschnitt " + i, full);                                       // „Einrichtung“ und „Pakete“ sehen erst am Computer nach
  }
  await page.keyboard.press("v");
  ok("Tasten von „Arbeiten“ ruhen", !await page.isVisible("#vOverlay"));
  await page.click("#gearBtn");
  ok("zurück", await area() === "arbeiten");
  await browser.close();
  console.log(bad ? `${bad} Fehler` : "alles in Ordnung");
  process.exit(bad ? 1 : 0);
})().catch((e) => { console.log("FEHLER " + e.message); process.exit(1); });
