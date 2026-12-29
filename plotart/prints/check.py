"""What could go wrong in print: resolution, thin lines, colours, ink, safety margin. Texts are for people without print knowledge."""
from __future__ import annotations

import io
import math

import numpy as np

from ..sketch.color import Color, Gradient
from ..sketch.core import IDENTITY
from ..sketch.flatten import _scale_of
from .color import ToCmyk, lost_colours
from .compose import Sheet

THIN = 0.09                              # mm (0.25 pt), the usual lower limit of print shops
SMALL_TEXT = 6 * 25.4 / 72               # mm (6 pt)
SAFETY = 2.0                             # mm, common in German-speaking print shops (offset); more is better


def _entry(level: str, title: str, text: str) -> dict:
    return {"level": level, "title": title, "text": text}


def picture_ppi(sheet: Sheet) -> list[float]:
    """Pixels per inch on paper of every embedded picture."""
    from PIL import Image
    out = []
    for it in sheet.items:
        if it.kind == "image" and it.data["w"] and it.data["h"]:
            size = Image.open(io.BytesIO(it.data["png"])).size
            m = it.matrix or IDENTITY
            w = abs(it.data["w"]) * math.hypot(m[0], m[1]) * sheet.magnification
            h = abs(it.data["h"]) * math.hypot(m[2], m[3]) * sheet.magnification
            out.append(min(size[0] / max(w, 1e-6), size[1] / max(h, 1e-6)) * 25.4)
    return out


def _de(v: float, digits: int = 1) -> str:
    return f"{v:.{digits}f}".rstrip("0").rstrip(".").replace(".", ",") if digits else f"{v:.0f}"


def check(sheet: Sheet, target: str, dpi: float, profile=None, small=None, vector: bool = False) -> list[dict]:
    """small: the picture without border as a small PIL image. Worst entries first."""
    out, lay = [], sheet.lay
    ppis = picture_ppi(sheet)
    big = max(lay.w, lay.h) >= 594
    good, least = (150, 100) if big else (250, 150)
    if ppis:
        worst = min(ppis)
        if worst < least:
            out.append(_entry("fehler" if worst < least / 2 else "warnung", "Bilder zu grob",
                              f"Ein eingebettetes Bild kommt nur auf {worst:.0f} Bildpunkte pro Zoll, scharf wirkt es ab etwa {good}. "
                              "Kleiner drucken oder das Bild in der Skizze größer berechnen."))
        elif worst < good:
            out.append(_entry("hinweis", "Bilder etwas grob", f"Ein eingebettetes Bild hat {worst:.0f} Bildpunkte pro Zoll. Aus etwas Abstand "
                                                              "reicht das, aus der Nähe ist es leicht weich."))
        else:
            out.append(_entry("ok", "Auflösung", f"Eingebettete Bilder haben mindestens {worst:.0f} Bildpunkte pro Zoll."))
    elif vector:
        out.append(_entry("ok", "Auflösung", "Das Bild bleibt aus Linien und Flächen, scharf in jeder Größe."))
    elif dpi < (150 if big else 240):
        out.append(_entry("warnung", "Auflösung niedrig", f"{dpi:.0f} dpi ist für dieses Format wenig, üblich sind {'150 bis 300' if big else '300'}."))
    else:
        out.append(_entry("ok", "Auflösung", f"Linien und Flächen werden mit {dpi:.0f} dpi neu berechnet, nicht vergrößert."))

    thin = lines = small_text = 0
    least_w = 1e9
    for it in sheet.items:
        st = it.style
        k = _scale_of(it.matrix or IDENTITY) * sheet.magnification
        if it.data.get("text") and st.text_size * k < SMALL_TEXT:
            small_text += 1
        if it.kind not in ("background", "image") and st.stroke is not None and st.weight > 0 and not it.data.get("from3d"):
            lines += 1
            if st.weight * k < THIN:
                thin += 1
                least_w = min(least_w, st.weight * k)
    if thin:
        out.append(_entry("warnung" if thin > lines * 0.02 else "hinweis", "Sehr dünne Linien",
                          f"{thin} von {lines} Linien sind dünner als {_de(THIN, 2)} mm (die dünnste {_de(least_w, 3)} mm). Im Druck können sie "
                          "blass werden oder ausbrechen. stroke_weight() erhöhen oder größer drucken."))
    if small_text:
        out.append(_entry("warnung", "Sehr kleine Schrift", "Ein Text ist kleiner als 6 Punkt und wird schwer lesbar."))

    if small is not None and profile is not None:
        _mask, share = lost_colours(small, profile)
        if share > 0.005:
            out.append(_entry("warnung" if share > 0.1 else "hinweis", "Nicht druckbare Farben",
                              f"Etwa {_de(share * 100, 0 if share > 0.02 else 1)} % der Bildfläche ändern sich im Druck sichtbar, meist werden leuchtende Farben "
                              "matter. „Farbwarnung“ zeigt die Stellen."))
        else:
            out.append(_entry("ok", "Farben", "Alle Farben sind mit diesem Profil gut druckbar."))
        if profile.space == "CMYK" and target == "druckerei":
            raw = ToCmyk(profile)(np.asarray(small.convert("RGB")), limited=False)
            top = float(np.percentile(raw.astype(np.float32).sum(-1), 99.9)) / 2.55
            if top > 301:
                out.append(_entry("ok", "Farbauftrag", f"Dunkle Stellen hätten bis zu {top:.0f} % Farbe, sie werden auf 300 % begrenzt."))
            else:
                out.append(_entry("ok", "Farbauftrag", f"Höchstens {top:.0f} % Farbe, erlaubt sind 300 %."))
    if small is not None:
        light = float(np.asarray(small.convert("L"), np.float32).mean()) / 255
        if light < 0.2 and not sheet.brightness:
            out.append(_entry("hinweis", "Dunkles Bild", "Auf Papier wirkt ein Bild dunkler als am leuchtenden Bildschirm. Ein Probedruck mit den "
                                                         "Helligkeitsstufen zeigt, ob 5 bis 15 % Aufhellung guttun."))

    if target == "druckerei" and lay.full and lay.bleed < 2:
        out.append(_entry("fehler", "Beschnitt fehlt", "Das Bild geht bis zum Rand. Druckereien brauchen dafür meist 2 bis 3 mm Beschnitt, "
                                                       "sonst bleiben beim Schneiden weiße Blitzer."))
    if 0 < lay.border < 5:
        out.append(_entry("warnung", "Schmaler Rand", "Bei weniger als 5 mm Rand sieht man jede kleine Abweichung beim Schneiden. "
                                                      "Besser mehr Rand oder randlos."))
    elif target != "druckerei" and lay.border < 15 and lay.border:
        out.append(_entry("hinweis", "Wenig Rand", "Ab etwa 2 cm Rand lässt sich ein Druck gut angreifen und rahmen, ohne das Bild zu berühren."))
    if lay.full and target == "drucker":
        out.append(_entry("hinweis", "Randlos", "Viele Drucker können nicht bis zum Papierrand drucken. Randlosdruck im Treiber einschalten oder einen Rand wählen."))
    if lay.full and _busy_edge(sheet):
        out.append(_entry("hinweis", "Schrift nahe am Rand", f"Text sollte mindestens {SAFETY:g} mm, besser 5 mm vom Schnitt entfernt sein."))
    if sheet.edge == "zoom":
        out.append(_entry("ok", "Beschnitt", "Das Bild wird um "
                          f"{_de((sheet.magnification / sheet.unit - 1) * 100)} % vergrößert, damit es über den Schnitt hinausreicht."))
    elif sheet.edge == "weiter":
        out.append(_entry("ok", "Beschnitt", "Die Zeichnung läuft über den Schnitt hinaus weiter, nichts wird vergrößert."))
    order = {"fehler": 0, "warnung": 1, "hinweis": 2, "ok": 3}
    return sorted(out, key=lambda e: order[e["level"]])


def _busy_edge(sheet: Sheet) -> bool:
    W, H = sheet.canvas
    near = SAFETY / sheet.magnification
    from ..sketch.core import mat_apply
    for it in sheet.items:
        if it.data.get("text"):
            pts = [mat_apply(it.matrix or IDENTITY, *c[1:3]) for sub in it.data["subpaths"] for c in sub]
            if min(p[0] for p in pts) < near or min(p[1] for p in pts) < near or \
                    max(p[0] for p in pts) > W - near or max(p[1] for p in pts) > H - near:
                return True
    return False


def has_colour(items) -> bool:
    """Is there anything on the sheet at all?"""
    return any(isinstance(it.style.fill, (Color, Gradient)) or it.style.stroke is not None or it.kind == "image" for it in items)
