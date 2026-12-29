"""Lernsystem: Kurse, Prüfung der Aufgaben und der Weg von der Übung zum eigenen Projekt.

Getrennt vom Studio: Die Seite static/lernen.html holt sich alles über content() und die Befehle learn_run,
learn_check und learn_project (siehe bridge.py). Das Studio bekommt nur fertigen Code übergeben.

model.py    Course, Lesson: Aufbau eines Kurses
look.py     was eine Prüfung über Code und Bild fragen darf, je Sprache
courses/    die Kurse, eine Datei je Kurs
project.py  Übung → eigenes Werk oder Plotter-Projekt
"""
from __future__ import annotations

from .model import LANGUAGES, LEVELS, Course, Lesson, all_courses, content, find

__all__ = ["LANGUAGES", "LEVELS", "Course", "Lesson", "all_courses", "content", "find", "check", "run"]


def check(course: str, lesson: str, look) -> dict:
    """Which goals the exercise reaches: {"checks": [{"text", "ok"}], "done"}."""
    item = find(course, lesson)
    if item is None:
        return {"error": f"Die Lektion {course}/{lesson} gibt es nicht"}
    done = []
    for text, test in item.checks:
        try:
            ok = bool(test(look))
        except Exception:                       # noqa: BLE001 – ungewöhnlicher Code: Ziel gilt als offen
            ok = False
        done.append({"text": text, "ok": ok})
    return {"checks": done, "done": all(c["ok"] for c in done)}


def run(req: dict) -> dict:
    """Run an exercise in Python or Processing once: picture, sliders, messages and goals (executes user code)."""
    from ..sketch.runner import execute, sketch_result
    from .look import PyLook
    item = find(str(req.get("course")), str(req.get("lesson")))
    if item is None:
        return {"error": "Diese Lektion gibt es nicht"}
    source, notes = str(req.get("source") or ""), []
    shown = source
    if item.course.lang == "processing":
        from ..languages.pde_convert import convert_pde
        r = convert_pde(source, "")
        source, notes = r["source"], r["warnings"]
    params = req.get("params") or {}
    sk, log, err, ms = execute(source, params, int(req.get("seed") or 1))
    out = sketch_result(sk, log, err, ms, source, params)
    out["sketch_error"] = out.pop("error")
    if item.course.lang == "processing":
        out.update(python=source, notes=notes)
        if err:                                  # die Zeile gehört zum übertragenen Python-Code
            out["sketch_error"] = {**err, "line": None}
    if not err:
        out.update(check(item.course.key, item.key, PyLook(shown, sk, python=source, params=params)))
    return out
