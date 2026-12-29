"""Ebenen: layer("Name") sammelt Formen, die sich gemeinsam ausblenden, mischen und umordnen lassen.

`Item.layer` ist None (ohne Ebene) oder ein `Layer`: ein Text (der Name) mit .opacity und .blend.
Ausgeblendete Ebenen erreichen die Liste der Formen gar nicht, der Code läuft aber ganz normal weiter; Zufall und
Bild der übrigen Ebenen bleiben daher gleich. Nach dem Zeichnen ordnet arrange() gleichnamige Ebenen zusammen.

Das Studio schickt seine Einstellungen als params["__layers__"] mit:
    {"order": ["unten", …, "oben"], "set": {"Name": {"hidden": true, "opacity": 0.5, "blend": "multiply"}}}
"""
from __future__ import annotations

from itertools import groupby

PARAM = "__layers__"
BLENDS = {"normal": "Normal", "multiply": "Multiplizieren", "screen": "Negativ multiplizieren", "overlay": "Überlagern",
          "darken": "Abdunkeln", "lighten": "Aufhellen", "soft-light": "Weiches Licht", "hard-light": "Hartes Licht",
          "difference": "Differenz", "plus-lighter": "Addieren"}


class Layer(str):
    """Name einer Ebene mit Deckkraft und Mischmodus."""

    def __new__(cls, name):
        self = super().__new__(cls, name)
        self.opacity, self.blend, self.visible = 1.0, "normal", True
        self.own = {}                            # Werte aus dem Code, ohne die Einstellungen im Studio
        return self

    @property
    def plain(self) -> bool:
        """True, wenn die Ebene nichts mischt: dann lässt sie sich Form für Form zeichnen."""
        return self.opacity >= 0.999 and self.blend == "normal"


class LayerContext:
    """with layer("Name"): … – danach gilt wieder die vorige Ebene."""

    def __init__(self, sketch, before):
        self.sketch, self.before = sketch, before

    def __enter__(self):
        return self.sketch

    def __exit__(self, *exc):
        self.sketch._flush3d()
        self.sketch._layer = self.before
        return False


def _unit(value, default):
    try:
        return min(1.0, max(0.0, float(value)))
    except (TypeError, ValueError):
        return default


def clean(data) -> dict:
    """Settings from outside (Studio, project file) with the expected types only."""
    data = data if isinstance(data, dict) else {}
    out = {"order": [str(n) for n in data["order"]] if isinstance(data.get("order"), list) else [], "set": {}}
    for name, v in (data["set"] if isinstance(data.get("set"), dict) else {}).items():
        if not isinstance(v, dict):
            continue
        s = {}
        if v.get("hidden"):
            s["hidden"] = True
        if v.get("opacity") is not None:
            s["opacity"] = _unit(v["opacity"], 1.0)
        if v.get("blend") in BLENDS:
            s["blend"] = v["blend"]
        if s:
            out["set"][str(name)] = s
    return out


def arrange(items: list, names, order=()) -> list:
    """Collect the shapes of each layer at the place where it first appears; shapes without a layer keep their place.

    `order` (bottom to top) swaps the layers among these places."""
    if not names or all(it.layer is None for it in items):
        return items
    slots, seen = [], {}
    for it in items:
        if it.layer is None:
            if not slots or isinstance(slots[-1], str):
                slots.append([])
            slots[-1].append(it)
        elif it.layer in seen:
            seen[it.layer].append(it)
        else:
            seen[it.layer] = [it]
            slots.append(it.layer)
    queue = iter(ordered(seen, order))
    out = []
    for s in slots:
        out.extend(seen[next(queue)] if isinstance(s, str) else s)
    return out


def ordered(names, order) -> list:
    """Names (bottom to top) with the wanted order; names that are missing in `order` keep their place."""
    names = list(names)
    wanted = iter([n for n in dict.fromkeys(order) if n in names])
    known = set(order)
    return [next(wanted) if n in known else n for n in names]


def runs(items):
    """(layer or None, items) for neighbouring shapes of the same layer."""
    for layer, group in groupby(items, key=lambda it: it.layer):
        yield layer, list(group)
