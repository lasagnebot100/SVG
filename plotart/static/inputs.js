// Eingänge des Studios: Webcam, Sensoren über USB (Web Serial) und Aufnahme der Leinwand.
// Nichts davon verlässt das Gerät: Bild und Messwerte gehen nur an die Skizze (plotart/sketch/live_inputs.py).
"use strict";
window.Inputs = (() => {
  const { $, esc, toast } = UI;
  const W = 320, H = 240;

  // ================================================================== Webcam
  const cam = { stream: null, jpg: null, motion: [.5, .5, 0], last: null, timer: null };
  const big = Object.assign(document.createElement("canvas"), { width: W, height: H });
  const tiny = Object.assign(document.createElement("canvas"), { width: 40, height: 30 });
  function showCam() {
    const on = !!cam.stream;
    $("camOn").classList.toggle("on", on); $("camOn").setAttribute("aria-checked", on); $("camBox").hidden = !on;
  }
  async function startCam(deviceId) {
    stopCam();
    if (!navigator.mediaDevices?.getUserMedia) {
      toast("Die Kamera geht nur auf localhost oder über https. Öffne das Studio direkt an diesem Computer.", 6000); return;
    }
    try {
      cam.stream = await navigator.mediaDevices.getUserMedia({ audio: false,
        video: { width: { ideal: 640 }, height: { ideal: 480 }, ...(deviceId ? { deviceId: { exact: deviceId } } : { facingMode: "user" }) } });
    } catch (e) {
      const why = { NotAllowedError: "Der Zugriff auf die Kamera wurde nicht erlaubt. Du kannst ihn über das Symbol in der Adressleiste freigeben.",
        NotFoundError: "Keine Kamera gefunden.", NotReadableError: "Die Kamera wird schon von einem anderen Programm benutzt." }[e.name];
      toast(why || "Kamera: " + e.message, 6000); showCam(); return;
    }
    $("camView").srcObject = cam.stream;
    cam.stream.getVideoTracks()[0].onended = stopCam;           // Kamera abgesteckt
    const list = (await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === "videoinput");
    const now = cam.stream?.getVideoTracks()[0].getSettings().deviceId;
    $("camDevice").innerHTML = ""; list.forEach((d, i) => $("camDevice").add(new Option(d.label || "Kamera " + (i + 1), d.deviceId, false, d.deviceId === now)));
    $("camDevice").hidden = list.length < 2;
    showCam();
    $("camView").onloadeddata = () => { grab(); if (/\bwebcam/.test(getCode()) && !live.on) { run(0); offerLive(); } };
    cam.timer = setInterval(grab, 60);
  }
  function stopCam() {
    clearInterval(cam.timer);
    if (cam.stream) for (const t of cam.stream.getTracks()) { t.onended = null; t.stop(); }
    Object.assign(cam, { stream: null, jpg: null, motion: [.5, .5, 0], last: null }); $("camView").srcObject = null; showCam();
  }
  function grab() {                                           // Bild als JPEG und Bewegung aus dem Vergleich mit dem Bild davor
    const v = $("camView"); if (!cam.stream || !v.videoWidth) return;
    const k = Math.max(W / v.videoWidth, H / v.videoHeight), w = v.videoWidth * k, h = v.videoHeight * k;
    big.getContext("2d").drawImage(v, (W - w) / 2, (H - h) / 2, w, h);
    cam.jpg = big.toDataURL("image/jpeg", .8).split(",")[1];
    const g = tiny.getContext("2d", { willReadFrequently: true }); g.drawImage(big, 0, 0, 40, 30);
    const px = g.getImageData(0, 0, 40, 30).data, gray = new Float32Array(1200);
    for (let i = 0; i < 1200; i++) gray[i] = .3 * px[4 * i] + .59 * px[4 * i + 1] + .11 * px[4 * i + 2];
    if (cam.last) {
      let sum = 0, sx = 0, sy = 0;
      for (let i = 0; i < 1200; i++) { const d = Math.abs(gray[i] - cam.last[i]); if (d > 14) { sum += d; sx += d * (i % 40 + .5); sy += d * (Math.floor(i / 40) + .5); } }
      const amount = Math.min(1, sum / 1200 / 18), [x, y, a] = cam.motion;
      const nx = sum ? sx / sum / 40 : x, ny = sum ? sy / sum / 30 : y, f = Math.min(.5, amount * 2);
      cam.motion = [x + (nx - x) * f, y + (ny - y) * f, a + (amount - a) * .4];       // geglättet, sonst springt der Punkt
      $("camMotion").style.width = 100 * cam.motion[2] + "%";
    }
    cam.last = gray;
  }

  // ================================================================== Sensoren
  const sen = { values: {}, span: {}, port: null, reader: null, test: null, drawn: 0, order: "" };
  function take(name, value) {
    name = String(name).trim().slice(0, 40) || "wert"; value = Number(value);
    if (!Number.isFinite(value)) return;
    sen.values[name] = value;
    const s = sen.span[name] ||= [value, value]; s[0] = Math.min(s[0], value); s[1] = Math.max(s[1], value);
  }
  // „licht:512, temp:21.4“ · „licht=512“ · {"licht": 512} · „512, 21.4“ (dann heißen sie 0, 1, …)
  function parseLine(line) {
    line = line.trim(); if (!line) return;
    if (line[0] === "{") {
      try { for (const [k, v] of Object.entries(JSON.parse(line))) take(k, v); } catch (e) { /* halbe Zeile */ }
    } else if (/[:=]/.test(line)) {
      for (const m of line.matchAll(/([^\s:=,;][^:=,;]*)\s*[:=]\s*(-?\d+(?:\.\d+)?(?:e[-+]?\d+)?)/gi)) take(m[1], m[2]);
    } else line.split(/[\s,;]+/).forEach((v, i) => { if (/^-?[\d.]+(e[-+]?\d+)?$/i.test(v)) take(i, v); });
    drawSensors();
  }
  function drawSensors() {
    const t = performance.now(); if (t - sen.drawn < 80) return; sen.drawn = t;
    const names = Object.keys(sen.values), order = names.join("\0"), box = $("senList");
    if (order !== sen.order) {
      sen.order = order;
      box.innerHTML = names.map(n => `<div class="meter sensor"><span title="${esc(n)}">${esc(n)}</span><b><i></i></b><output></output></div>`).join("");
    }
    names.forEach((n, i) => {
      const v = sen.values[n], [lo, hi] = sen.span[n], row = box.children[i];
      row.querySelector("i").style.width = (hi > lo ? 100 * (v - lo) / (hi - lo) : 0) + "%";
      row.lastChild.textContent = v.toLocaleString("de-AT", { maximumFractionDigits: 2 });
      row.title = `bisher ${lo.toLocaleString("de-AT")} bis ${hi.toLocaleString("de-AT")}`;
    });
  }
  function clearSensors() { Object.assign(sen, { values: {}, span: {}, order: "x", drawn: 0 }); drawSensors(); }
  async function toggleBoard() {
    if (sen.port) { await closeBoard(); return; }
    if (!("serial" in navigator)) { toast("Boards über USB gehen in Chrome und Edge am Computer. In Firefox und Safari fehlt diese Möglichkeit.", 6000); return; }
    let port;
    try { port = await navigator.serial.requestPort(); } catch (e) { return; }              // nichts ausgewählt
    try { await port.open({ baudRate: parseInt($("serBaud").value) }); }
    catch (e) { toast("Das Board antwortet nicht. Ist der serielle Monitor der Arduino IDE noch offen? Er belegt den Anschluss.", 6000); return; }
    stopTest(); clearSensors(); sen.port = port;
    $("serOpen").lastChild.textContent = "Board trennen"; $("serOpen").classList.add("on"); $("serBaud").disabled = true;
    offerLive();
    let rest = "", any = false; const dec = new TextDecoder(), t0 = performance.now();
    try {
      while (sen.port === port && port.readable) {
        sen.reader = port.readable.getReader();
        try {
          for (;;) {
            const { value, done } = await sen.reader.read(); if (done) break;
            rest += dec.decode(value, { stream: true });
            const lines = rest.split(/\r?\n/); rest = lines.pop().slice(-2000);
            for (const l of lines) parseLine(l);
            if (!any && lines.length && Object.keys(sen.values).length) any = true;
            if (!any && performance.now() - t0 > 4000) { any = true; toast("Es kommen Daten an, aber keine Messwerte. Stimmt die Geschwindigkeit (Baudrate)?", 6000); }
          }
        } finally { sen.reader.releaseLock(); }
        break;
      }
    } catch (e) { if (sen.port === port) toast("Die Verbindung zum Board ist abgebrochen", 4000); }
    if (sen.port === port) closeBoard();
  }
  async function closeBoard() {
    const p = sen.port; sen.port = null;
    try { await sen.reader?.cancel(); } catch (e) {}
    try { await p?.close(); } catch (e) {}
    $("serOpen").lastChild.textContent = "Board verbinden"; $("serOpen").classList.remove("on"); $("serBaud").disabled = false;
  }
  function stopTest() { clearInterval(sen.test); sen.test = null; $("senTest").checked = false; }
  function startTest() {                                      // drei erfundene Werte, um eine Skizze ohne Hardware auszuprobieren
    if (sen.port) closeBoard();
    clearSensors(); $("senTest").checked = true;
    const t0 = performance.now();
    const tick = () => {
      const t = (performance.now() - t0) / 1000;
      take("licht", Math.round(512 + 480 * Math.sin(t * .8))); take("drehung", +(.5 + .5 * Math.sin(t * .37 + 1)).toFixed(3)); take("taste", Math.sin(t * 1.7) > .8 ? 1 : 0);
      drawSensors();
    };
    tick(); sen.test = setInterval(tick, 50); offerLive();
  }

  // ================================================================== Aufnahme der Leinwand
  let rec = null;
  function toggleRec() {
    if (rec) { rec.stop(); return; }
    if (!live.on) { toast("Zuerst „Interaktiv“ unter dem Bild einschalten (Taste I)", 4000); return; }
    const type = ["video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm", "video/mp4"].find(t => window.MediaRecorder?.isTypeSupported(t));
    if (!type) { toast("Dieser Browser kann die Leinwand nicht aufnehmen"); return; }
    const parts = [], r = new MediaRecorder(canvas.captureStream(30), { mimeType: type, videoBitsPerSecond: 12e6 }), name = fileStem();
    r.ondataavailable = (e) => { if (e.data.size) parts.push(e.data); };
    r.onstop = () => { rec = null; showRec(); r.stream.getTracks().forEach(t => t.stop());
      deliver(new Blob(parts, { type: type.split(";")[0] }), `${name}_live.${type.includes("mp4") ? "mp4" : "webm"}`); toast("Aufnahme gespeichert"); };
    r.start(1000); rec = r; showRec();
  }
  function showRec() { $("camRec").classList.toggle("rec", !!rec); $("camRec").querySelector("span").textContent = rec ? "Aufnahme beenden" : "Leinwand aufnehmen"; }

  // ==================================================================
  function offerLive() {                                      // Animation mit Kamera oder Sensor: „Interaktiv“ vorschlagen
    if (!/\b(webcam|sensor)/.test(getCode())) return;
    setTimeout(() => { if (state.animated && !live.on) toast("Diese Skizze kann laufend reagieren", 7000, { label: "Interaktiv einschalten", fn: () => { if (!live.on) $("tlLive").click(); } }); }, 900);
  }
  function payload(source) {                                  // geht mit jedem Lauf mit (extras.js), aber nur, wenn die Skizze es braucht
    const out = {};
    if (/\bwebcam/i.test(source)) out.camera = cam.jpg ? { jpg: cam.jpg, motion: cam.motion } : null;
    if (/\bsensor\s*\(/.test(source)) out.sensors = { ...sen.values };
    return out;
  }
  function init() {
    $("camOn").onclick = () => cam.stream ? stopCam() : startCam();
    $("camDevice").onchange = () => startCam($("camDevice").value);
    $("serOpen").onclick = toggleBoard;
    $("senTest").onchange = () => { if ($("senTest").checked) startTest(); else { stopTest(); clearSensors(); } };
    $("camRec").onclick = toggleRec;
    for (const b of document.querySelectorAll("#panel-inputs .snip")) {
      b.title = "In den Code einfügen";
      b.onclick = () => { if (cm && !NodeEditor.isActive()) { cm.replaceSelection(b.dataset.snip); cm.focus(); } else toast(b.dataset.snip); };
    }
  }
  const commands = () => state.lang === "python" ? [
    { label: cam.stream ? "Webcam ausschalten" : "Webcam einschalten", icon: "camera", fn: () => { UI.panel("inputs"); $("camOn").click(); }, words: "kamera video" },
    { label: "Sensoren und Boards", icon: "plug", fn: () => UI.panel("inputs"), words: "arduino esp32 seriell usb eingänge" }] : [];
  return { init, payload, commands, parseLine, values: () => ({ ...sen.values }) };
})();
