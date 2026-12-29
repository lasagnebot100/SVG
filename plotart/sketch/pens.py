"""Pens one can buy: how wide they draw, and roughly in which colours.

Widths come from the makers or shops (sources in README.md, „Stifte“). The colours are approximations for the
screen, chosen by eye; ink on paper always looks a little different. Example 259 draws a chart of the real ones.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

from .tools import tool

_FINELINER = (("Schwarz", "#1d1d1f"), ("Blau", "#1c5fb0"), ("Rot", "#d9303a"), ("Grün", "#1f9a50"), ("Gelb", "#f7cf1b"),
              ("Orange", "#f3872a"), ("Hellblau", "#2fabdc"), ("Pink", "#e2407f"), ("Violett", "#6c3f98"),
              ("Türkis", "#1c9c9c"), ("Braun", "#7a4a2c"), ("Hellgrün", "#7fbf3b"), ("Grau", "#8a8d91"),
              ("Dunkelblau", "#22336e"), ("Lila", "#a765ad"), ("Ocker", "#c9912f"))
_PIGMENT = (("Schwarz", "#1a1a1b"), ("Blau", "#234f9e"), ("Rot", "#c22b35"), ("Grün", "#20784a"), ("Braun", "#6b4028"),
            ("Violett", "#5b3a86"), ("Sepia", "#4b3529"))
_GEL = (("Schwarz", "#161617"), ("Blau", "#1d4fb5"), ("Rot", "#d3273a"), ("Grün", "#128a57"), ("Violett", "#6d3fa0"),
        ("Türkis", "#0fa3b1"), ("Pink", "#e5488f"), ("Orange", "#f07a24"))
_PAINT = (("Schwarz", "#111112"), ("Weiß", "#ffffff"), ("Gelb", "#ffd52b"), ("Rot", "#e2272e"), ("Blau", "#1f59b8"),
          ("Hellblau", "#5cc0e8"), ("Grün", "#169b57"), ("Rosa", "#f4a0b9"), ("Orange", "#f5842b"), ("Violett", "#6d4a9c"))


@dataclass(frozen=True)
class PenSet:
    key: str
    title: str
    width: float                     # mm
    colors: tuple                    # ((name, "#rrggbb"), …)
    hint: str = ""

    def to_json(self) -> dict:
        return {**asdict(self), "colors": [list(c) for c in self.colors]}


_MICRON = "Feine Spitze: langsam zeichnen und wenig drücken. Pigmenttinte, wasserfest."
PEN_SETS: dict[str, PenSet] = {p.key: p for p in (
    PenSet("stabilo-88", "STABILO point 88 (0,4 mm)", 0.4, _FINELINER, "Farben mischen sich beim Übereinanderzeichnen. "
           "Nicht lichtecht, fertige Blätter vor Sonne schützen."),
    PenSet("micron-005", "Sakura Pigma Micron 005 (0,2 mm)", 0.2, _PIGMENT, _MICRON),
    PenSet("micron-01", "Sakura Pigma Micron 01 (0,25 mm)", 0.25, _PIGMENT, _MICRON),
    PenSet("micron-03", "Sakura Pigma Micron 03 (0,35 mm)", 0.35, _PIGMENT, _MICRON),
    PenSet("micron-05", "Sakura Pigma Micron 05 (0,45 mm)", 0.45, _PIGMENT, _MICRON),
    PenSet("micron-08", "Sakura Pigma Micron 08 (0,5 mm)", 0.5, _PIGMENT, _MICRON),
    PenSet("gelstift", "Gelstift, z. B. Pilot G2 (0,5 mm)", 0.5, _GEL, "Zwei Durchgänge (hin und zurück) decken gleichmäßiger."),
    PenSet("lackstift", "Lackmalstift, z. B. POSCA PC-1M (0,7 mm)", 0.7, _PAINT, "Deckt auch auf dunklem Papier. "
           "Vorher schütteln und auf Schmierpapier anpumpen, bis die Farbe gleichmäßig läuft."),
)}


def pen_set(key: str) -> PenSet:
    if key not in PEN_SETS:
        raise ValueError(f"Unbekanntes Stift-Set {key!r}. Möglich: {', '.join(PEN_SETS)}")
    return PEN_SETS[key]


@tool("Stiftlinien")
def pen_sets():
    """Namen der bekannten Stift-Sets → Liste, z. B. für param("Stifte", "stabilo-88", options=pen_sets())."""
    return list(PEN_SETS)


@tool("Stiftlinien")
def pen_colors(name="stabilo-88", count=None):
    """Ungefähre Farben eines Stift-Sets → Liste von Farben ("#rrggbb"); count: nur die ersten."""
    colors = [c for _n, c in pen_set(name).colors]
    return colors if count is None else colors[:max(1, int(count))]
