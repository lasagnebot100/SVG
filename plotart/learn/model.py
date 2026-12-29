"""Aufbau der Kurse. Eine Lektion besteht aus Erklärung, lauffähigem Startcode, Aufgabe, Tipp, Lösung und Zielen.

Regel für jede Lektion (tests/test_learn.py prüft sie): Der Startcode läuft, erfüllt die Aufgabe aber noch nicht.
Die Lösung läuft und erfüllt sie.
"""
from __future__ import annotations

import importlib
import pkgutil
from dataclasses import dataclass, field
from functools import cache
from typing import Callable

LEVELS = [
    {"key": 0, "name": "Ohne Code", "about": "Bilder mit Reglern gestalten. Du brauchst keine Vorkenntnisse."},
    {"key": 1, "name": "Grundlagen", "about": "Die ersten eigenen Zeilen, Schritt für Schritt."},
    {"key": 2, "name": "Aufbau", "about": "Muster, Simulationen und Bewegung. Du kennst Schleifen und Funktionen."},
    {"key": 3, "name": "Profi", "about": "Eigene Algorithmen, Mathematik und Feinschliff."},
]
# run: "python" = rechnet plotart, "p5"/"ts"/"three"/"glsl" = im Browser, "server" = braucht das Programm am Computer
LANGUAGES = {
    "python": {"name": "Python", "run": "python", "about": "Die Sprache von plotart. Damit stehen alle Funktionen offen."},
    "p5": {"name": "p5.js", "run": "p5", "about": "JavaScript für bewegte und interaktive Bilder im Browser."},
    "processing": {"name": "Processing", "run": "python", "about": "Der Klassiker des Creative Coding, verwandt mit Java."},
    "typescript": {"name": "TypeScript", "run": "ts", "about": "JavaScript mit Typen, die Fehler früh finden."},
    "three": {"name": "Three.js", "run": "three", "about": "3D-Szenen mit Kamera, Licht und Körpern."},
    "glsl": {"name": "GLSL", "run": "glsl", "about": "Shader: Die Grafikkarte berechnet jeden Bildpunkt gleichzeitig."},
    "r": {"name": "R", "run": "server", "about": "Statistik-Sprache, stark bei Daten und Diagrammen."},
    "kotlin": {"name": "Kotlin", "run": "server", "about": "Moderne Sprache für Java-Kundige, zeichnet mit gȧrt."},
}


@dataclass
class Lesson:
    course: "Course"
    key: str
    title: str
    about: str
    text: str
    code: str
    task: str
    hint: str
    solution: str | dict                    # dict: Einstellung der Regler in Lektionen ohne Code
    checks: list[tuple[str, Callable]]
    nocode: bool = False

    def to_json(self) -> dict:
        return {"key": self.key, "title": self.title, "about": self.about, "text": self.text, "code": self.code,
                "task": self.task, "hint": self.hint, "solution": self.solution, "nocode": self.nocode,
                "checks": [t for t, _ in self.checks]}


@dataclass
class Course:
    key: str
    title: str
    lang: str
    level: int
    about: str
    goal: str = ""                          # was man danach kann
    order: int = 50
    after: str = ""                         # Kurs, der sich danach anbietet
    plotter: bool = False                   # eigener Schwerpunkt Plotter
    lessons: list[Lesson] = field(default_factory=list)

    def lesson(self, key, title, about, text, code, task, hint, solution, checks, nocode=False):
        self.lessons.append(Lesson(self, key, title, about, text.strip(), code.strip() + "\n", task.strip(), hint.strip(),
                                   solution if isinstance(solution, dict) else solution.strip() + "\n", checks, nocode))

    def to_json(self) -> dict:
        return {"key": self.key, "title": self.title, "lang": self.lang, "level": self.level, "about": self.about,
                "goal": self.goal, "after": self.after, "plotter": self.plotter,
                "lessons": [x.to_json() for x in self.lessons]}


@cache
def all_courses() -> list[Course]:
    """Every file in courses/ holds one course in the variable COURSE."""
    from . import courses
    found = [importlib.import_module(f"{courses.__name__}.{m.name}").COURSE for m in pkgutil.iter_modules(courses.__path__)]
    return sorted(found, key=lambda c: (c.level, c.order, c.key))


def find(course: str, lesson: str) -> Lesson | None:
    return next((x for c in all_courses() if c.key == course for x in c.lessons if x.key == lesson), None)


@cache
def pages() -> dict[str, dict]:
    """The files the page lernen.html reads. Nothing has to run for them; tools/build_web.py writes them to disk."""
    from ..sketch.errorcodes import catalog
    return {"kurse.json": {"levels": LEVELS, "languages": LANGUAGES, "courses": [c.to_json() for c in all_courses()]},
            "fehler.json": catalog()}
