"use client"; // für Next.js: Diese Komponente läuft im Browser
// <PlotartWerk> bettet ein interaktives plotart-Werk ein. Braucht nur React (ab Version 18).
//
//   <PlotartWerk src="/werk.html" title="Säulenstadt" ratio="1 / 1" seed={7} params={{ Raster: 9 }} controls />
//
// src      Adresse der Seite werk.html (aus „plotart sketch … --embed“ oder dem Web-Seiten-Export)
// seed     Variante; ändert sich der Wert, zeichnet das Werk neu, ohne Python neu zu laden
// params   Regler-Werte, z. B. { Raster: 9 }; nicht genannte Regler behalten ihren Startwert
// ratio    Seitenverhältnis als CSS-Wert, z. B. "4 / 3"; hält den Platz frei, bis das Werk geladen ist
// controls Knöpfe „Pause“ und „Neue Variante“ im Werk zeigen
// start    "auto" (sobald das Werk in Sicht kommt) oder "click" (Python erst nach einem Klick laden)
// onReady, onChange, onError   siehe PlotartWerk.d.ts
//
// Mit ref={werk}: werk.current.random(), .reset(), .play(), .pause(), await werk.current.toImage()
import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from "react";

const IMAGE_TIMEOUT = 15000;

function address(src, { seed, params, controls, start }) {
  const [path, hash] = src.split("#");
  const query = new URLSearchParams({ embed: "1" });
  if (seed != null) query.set("seed", String(seed));
  if (params && Object.keys(params).length) query.set("params", JSON.stringify(params));
  if (controls) query.set("controls", "1");
  if (start === "click") query.set("start", "click");
  return path + (path.includes("?") ? "&" : "?") + query + (hash ? "#" + hash : "");
}

const PlotartWerk = forwardRef(function PlotartWerk(
  { src, title = "Generatives Werk", seed, params, ratio, controls = false, start = "auto",
    onReady, onChange, onError, className, style, ...rest }, ref) {
  const frame = useRef(null);
  const images = useRef(new Map());                 // offene toImage()-Anfragen
  const [size, setSize] = useState(null);

  // Die Adresse bleibt gleich, wenn sich nur seed oder params ändern: Sonst würde Python jedes Mal neu geladen.
  const frameKey = JSON.stringify([src, controls, start]);
  const [page, setPage] = useState(() => ({ key: frameKey, url: address(src, { seed, params, controls, start }) }));
  if (page.key !== frameKey) setPage({ key: frameKey, url: address(src, { seed, params, controls, start }) });

  const latest = useRef({});
  useEffect(() => { latest.current = { seed, params, onReady, onChange, onError }; });

  const send = (plotart, data) => frame.current?.contentWindow?.postMessage({ plotart, ...data }, "*");

  useEffect(() => {
    const listen = (event) => {
      if (!frame.current || event.source !== frame.current.contentWindow) return;   // nur Nachrichten aus diesem Werk
      const { plotart: kind, ...data } = event.data ?? {};
      const now = latest.current;
      if (kind === "hello") send("set", { seed: now.seed, params: now.params });    // Werte, die sich beim Laden geändert haben
      else if (kind === "ready") { setSize(`${data.width} / ${data.height}`); now.onReady?.(data); }
      else if (kind === "change") now.onChange?.(data);
      else if (kind === "error") now.onError?.(new Error(data.message));
      else if (kind === "image") { images.current.get(data.id)?.(data.url); images.current.delete(data.id); }
    };
    window.addEventListener("message", listen);
    return () => window.removeEventListener("message", listen);
  }, []);

  // Inhalt statt Objekt vergleichen, damit params={{ … }} nicht bei jedem Rendern neu zeichnet
  const wanted = JSON.stringify([seed ?? null, params ?? null]);
  useEffect(() => {
    const [s, p] = JSON.parse(wanted);
    if (s != null || p) send("set", { seed: s, params: p });
  }, [wanted]);

  useImperativeHandle(ref, () => ({
    random: () => send("random"),
    reset: () => send("reset"),
    play: () => send("play"),
    pause: () => send("pause"),
    /** Aktuelles Bild als PNG (Data-URL) oder null, wenn noch nichts gezeichnet ist. */
    toImage: () => new Promise((resolve) => {
      const id = Math.random().toString(36).slice(2);
      const timer = setTimeout(() => { images.current.delete(id); resolve(null); }, IMAGE_TIMEOUT);
      images.current.set(id, (url) => { clearTimeout(timer); resolve(url); });
      send("image", { id });
    }),
  }), []);

  return (
    <iframe ref={frame} key={page.key} src={page.url} title={title} loading="lazy" sandbox="allow-scripts"
            className={className} style={{ display: "block", width: "100%", aspectRatio: ratio ?? size ?? "1 / 1", border: 0, ...style }}
            {...rest} />
  );
});

export default PlotartWerk;
