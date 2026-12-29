/* plotart Studio – Dateien für Maschinen: Laser- und Schneide-SVG, STL, Einbetten.
   Zeichnen und Lasern mit einem Gerät: plotter.js */
const Machines = (() => {
  const num = (id) => { const v = parseFloat($(id).value); return Number.isFinite(v) ? v : null; };
  const zip = (b64, type) => new Blob([Uint8Array.from(atob(b64), c => c.charCodeAt(0))], { type });
  const failed = (r) => { if (r.sketch_error) throw new Error(`Fehler in der Skizze: ${r.sketch_error.message || r.sketch_error}`); return r; };

  // ---------------------------------------------------------------- Dateien
  /** Knopf sperren, Ergebnis oder Fehler darunter anzeigen. */
  function saving(button, message, work) {
    $(button).onclick = async () => {
      const out = $(message);
      $(button).disabled = true; out.className = "vidmsg"; out.textContent = "rechnet …";
      try { out.textContent = await work(); }
      catch (e) { out.className = "vidmsg err"; out.textContent = e.message; }
      $(button).disabled = false;
    };
  }
  $("cutKind").onchange = () => { const foil = $("cutKind").value === "cutter"; $("cutFoil").hidden = !foil; $("cutLaser").hidden = $("laserOpen").hidden = foil; };
  saving("cutSave", "cutMsg", async () => {
    const cutter = $("cutKind").value === "cutter";
    const options = cutter ? { mirror: $("cutMirror").checked } : { cut_all: $("cutAll").checked, kerf: num("cutKerf") || 0 };
    const r = failed(await backend.call("sketch_laser", { ...sketchPayload(), cutter, options, title: fileStem() }));
    await deliver(new Blob([r.svg], { type: "image/svg+xml" }), fileName("svg").replace(/\.svg$/, cutter ? "_schneideplotter.svg" : "_laser.svg"));
    return cutter ? `Gespeichert: ${r.stats.colors.length} Farben, ${r.stats.paths} Konturen`
      : `Gespeichert: ${r.stats.areas} Flächen gravieren, ${fmtNum(r.stats.mark_mm / 1000)} m ritzen, ${fmtNum(r.stats.cut_mm / 1000)} m schneiden`;
  });
  $("stlKind").onchange = () => { const mesh = $("stlKind").value === "mesh"; $("stlRelief").hidden = mesh; $("stlSizeLabel").textContent = mesh ? "Längste Seite (mm)" : "Breite (mm)"; };
  saving("stlSave", "stlMsg", async () => {
    const kind = $("stlKind").value, relief = kind !== "mesh", size = num("stlSize") || 100;
    const options = relief ? { width_mm: size, height_mm: num("stlHeight") || 3, base_mm: num("stlBase") || 1, invert: kind === "litho" } : { size_mm: size };
    const r = failed(await backend.call("sketch_stl", { ...sketchPayload(), relief, options }));
    await deliver(zip(r.stl_base64, "model/stl"), fileName("stl"));
    return `Gespeichert: ${r.info.size.map(v => fmtNum(v)).join(" × ")} mm, ${r.info.triangles.toLocaleString("de-AT")} Dreiecke. ${(r.info.warnings || []).join(" ")}`;
  });
  const embed = (react) => async () => {
    const params = { ...paramsWithKeys() }; delete params.__keys__; delete params.__input__;
    const r = failed(await backend.call("embed_package", { source: getCode(), seed: state.seed, params, react }));
    await deliver(zip(r.zip_base64, "application/zip"), r.name + ".zip");
    return react ? "Gespeichert. Entpacken, dann im Ordner npm install und npm run dev ausführen." : "Gespeichert. Entpacken und einbetten.html öffnen.";
  };
  saving("embedZip", "embedMsg", embed(false));
  saving("embedReact", "embedMsg", embed(true));

  // Zeichnen und Lasern haben einen eigenen Bereich (plotter.js)
  $("plotOpen").onclick = () => open("stift");
  $("laserOpen").onclick = () => open("laser", { cutAll: $("cutAll").checked });
  const open = (kind = "stift", wish) => Plotter.show(kind, wish);
  return { open };
})();
