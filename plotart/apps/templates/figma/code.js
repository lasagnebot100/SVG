// plotart für Figma: setzt die offene Skizze als Vektoren ein und schickt Änderungen zurück.
// Die Verbindung zu plotart hält ui.html, hier passiert alles, was das Figma-Dokument betrifft.
figma.showUI(__html__, { width: 300, height: 460, themeColors: true });

const KEY = "plotart";                          // Kennzeichen am Rahmen: Titel der Skizze

function findFrame(title) {
  return figma.currentPage.findOne((n) => n.type === "FRAME" && n.getPluginData(KEY) === title);
}

/** Einsetzen oder an derselben Stelle erneuern. */
function place(svg, title) {
  const old = findFrame(title), frame = figma.createNodeFromSvg(svg);
  frame.name = title || "plotart";
  frame.setPluginData(KEY, title);
  frame.clipsContent = true;
  if (old) {
    const parent = old.parent, index = parent.children.indexOf(old);
    parent.insertChild(index, frame);
    frame.x = old.x; frame.y = old.y;
    old.remove();
  } else {
    frame.x = Math.round(figma.viewport.center.x - frame.width / 2);
    frame.y = Math.round(figma.viewport.center.y - frame.height / 2);
    figma.currentPage.selection = [frame];
    figma.viewport.scrollAndZoomIntoView([frame]);
  }
  return !!old;
}

/** Der Rahmen einer Skizze (auch wenn etwas darin markiert ist) oder die Auswahl. */
function chosen() {
  const node = figma.currentPage.selection[0];
  for (let n = node; n && n.type !== "PAGE"; n = n.parent) if (n.getPluginData(KEY)) return n;
  return node || null;
}

figma.ui.onmessage = async (msg) => {
  try {
    if (msg.type === "place") {
      const renewed = place(msg.svg, msg.title);
      figma.ui.postMessage({ type: "note", text: renewed ? "Aktualisiert." : "Eingesetzt." });
    } else if (msg.type === "send") {
      const node = chosen();
      if (!node) { figma.ui.postMessage({ type: "note", text: "Zuerst etwas auswählen." }); return; }
      const svg = await node.exportAsync({ format: "SVG_STRING", svgIdAttribute: true, svgOutlineText: false });
      figma.ui.postMessage({ type: "svg", svg, title: node.getPluginData(KEY) || node.name });
    }
  } catch (e) {
    figma.ui.postMessage({ type: "note", text: "Fehler: " + (e && e.message ? e.message : e) });
  }
};
