"""Verständliche Fehlermeldungen: Python-Fehler einer Skizze auf Deutsch, mit Vorschlag und richtigem Aufruf.

explain(exc, ns) liefert einen Satz oder None. None heißt: keine bessere Erklärung, die Meldung von Python bleibt.
Die ursprüngliche Meldung steht immer zusätzlich im „trace“ der Konsole.
"""
from __future__ import annotations

import builtins
import difflib
import inspect
import os
import re

_TYPES = {"int": "eine ganze Zahl", "float": "eine Kommazahl", "str": "ein Text", "list": "eine Liste",
          "tuple": "ein Tupel", "dict": "ein Wörterbuch (dict)", "bool": "ein Wahrheitswert (True/False)",
          "NoneType": "nichts (None)", "function": "eine Funktion", "method": "eine Funktion", "Color": "eine Farbe",
          "range": "ein Zahlenbereich (range)", "set": "eine Menge (set)", "Img": "ein Bild",
          "builtin_function_or_method": "eine Funktion", "module": "ein Modul"}

# Wörter anderer Sprachen, die nur ein klein wenig anders heißen
_FOREIGN = {"true": "True", "false": "False", "null": "None", "nil": "None", "none": "None", "undefined": "None",
            "console": "print", "println": "print", "var": None, "let": None, "const": None, "Math": "math"}


def _kind(type_name: str) -> str:
    return _TYPES.get(type_name, f"„{type_name}“")


def suggest(name: str, candidates) -> str | None:
    """The most similar name; exact matches apart from upper/lower case and underscores win."""
    names = [c for c in candidates if isinstance(c, str) and not c.startswith("_") and c != name]
    if not names or not name:
        return None
    flat = name.lower().replace("_", "")
    same = [c for c in names if c.lower().replace("_", "") == flat]
    if same:
        return min(same, key=lambda c: (c != c.lower(), c))      # snake_case vor camelCase
    if len(name) < 3:
        return None                                              # bei „x“ und „n“ wäre jeder Vorschlag geraten
    names = [c for c in names if abs(len(c) - len(name)) <= 2]
    hits = difflib.get_close_matches(name, names, n=4, cutoff=0.78)
    if not hits:
        return None
    best = difflib.SequenceMatcher(None, name, hits[0]).ratio()
    close = [h for h in hits if difflib.SequenceMatcher(None, name, h).ratio() > best - 0.02]
    return min(close, key=lambda c: (c != c.lower(), abs(len(c) - len(name))))


def _find(ns: dict, name: str):
    """Function by the name Python prints: circle, Sketch.circle, Turtle.__init__, <lambda>."""
    parts = [p for p in name.split(".") if p != "<locals>"]
    if parts[-1] == "__init__" and len(parts) > 1:
        parts.pop()
    fn = ns.get(parts[-1])
    if fn is None and len(parts) > 1 and inspect.isclass(ns.get(parts[-2])):
        fn = getattr(ns[parts[-2]], parts[-1], None)
    return parts[-1], fn


def signature(name: str, fn) -> str:
    """circle(x, y, d) – without rng, self and type hints; optional values with their default."""
    try:
        ps = list(inspect.signature(fn).parameters.values())
    except (TypeError, ValueError):
        return f"{name}(…)"
    out, star = [], False
    for p in ps:
        if p.name in ("rng", "self"):
            continue
        if p.kind is p.VAR_POSITIONAL:
            out.append("*" + p.name)
            star = True
        elif p.kind is p.VAR_KEYWORD:
            out.append("**" + p.name)
        else:
            if p.kind is p.KEYWORD_ONLY and not star:
                out.append("*")
                star = True
            out.append(p.name if p.default is p.empty else f"{p.name}={p.default!r}")
    return f"{name}({', '.join(out)})"


def _listing(text: str) -> str:
    """'y' and 'd' → „y“ und „d“"""
    names = [f"„{n}“" for n in re.findall(r"'([^']+)'", text)]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " und " + names[-1]


# ------------------------------------------------------------------------------------------ einzelne Fehlerarten
def _name_error(exc, ns):
    name = getattr(exc, "name", None) or (re.findall(r"'([^']+)'", str(exc)) or [""])[0]
    if isinstance(exc, UnboundLocalError):
        return (f"„{name}“ wird in dieser Funktion verändert, ist dort aber noch nicht angelegt. "
                f"Schreib am Anfang der Funktion „global {name}“, wenn die Variable von außerhalb gemeint ist.")
    if name in _FOREIGN:
        other = _FOREIGN[name]
        if other is None:
            return f"„{name}“ braucht man in Python nicht. Schreib einfach „x = 5“."
        return f"„{name}“ gibt es in Python nicht. Meinst du „{other}“?"
    hit = suggest(name, {*ns, *dir(builtins)})
    if hit:
        return f"„{name}“ gibt es nicht. Meinst du „{hit}“?"
    return (f"„{name}“ gibt es nicht. Eine Variable braucht zuerst einen Wert (z. B. {name} = 10), "
            f"ein Text steht in Anführungszeichen („\"{name}\"“).")


def _attribute_error(exc, ns):
    m = re.match(r"(?:module|type object)? ?'([^']+)'(?: object)? has no attribute '([^']+)'", str(exc))
    if not m:
        return None
    owner, name = m.groups()
    if owner == "NoneType":
        return (f"Hier steht nichts (None), deshalb gibt es auch kein „.{name}“. "
                f"Meist hat eine Funktion davor nichts zurückgegeben.")
    obj = getattr(exc, "obj", None)
    hit = suggest(name, dir(obj)) if obj is not None else None
    return f"„{owner}“ hat kein „.{name}“." + (f" Meinst du „.{hit}“?" if hit else "")


def _type_error(exc, ns):
    s = str(exc)
    m = re.match(r"([\w.<>]+)\(\) missing \d+ required (?:positional|keyword-only) arguments?: (.+)", s)
    if m:
        name, fn = _find(ns, m[1])
        missing = _listing(m[2])
        verb = "fehlt die Angabe" if " und " not in missing else "fehlen die Angaben"
        return f"{name}(): Es {verb} {missing}." + (f" Richtig ist {signature(name, fn)}." if fn else "")
    m = re.match(r"([\w.<>]+)\(\) takes (.+?) positional arguments? but (\d+) (?:was|were) given", s)
    if m:
        name, fn = _find(ns, m[1])
        return f"{name}() hat zu viele Angaben bekommen." + (f" Richtig ist {signature(name, fn)}." if fn else "")
    m = re.match(r"([\w.<>]+)\(\) got an unexpected keyword argument '([^']+)'", s)
    if m:
        name, fn = _find(ns, m[1])
        hit = None
        if fn:
            try:
                hit = suggest(m[2], inspect.signature(fn).parameters)
            except (TypeError, ValueError):
                pass
        return (f"{name}() kennt die Angabe „{m[2]}“ nicht." + (f" Meinst du „{hit}“?" if hit else "")
                + (f" Richtig ist {signature(name, fn)}." if fn else ""))
    m = re.match(r"([\w.<>]+)\(\) got multiple values for argument '([^']+)'", s)
    if m:
        name, fn = _find(ns, m[1])
        return f"{name}(): „{m[2]}“ ist doppelt angegeben." + (f" Richtig ist {signature(name, fn)}." if fn else "")
    m = re.match(r"unsupported operand type\(s\) for (\S+)(?: or [\w()]+)?: '([^']+)' and '([^']+)'", s)
    if m:
        a, b = _kind(m[2]), _kind(m[3])
        tip = " Eine Zahl wird mit str(…) zum Text, ein Text mit float(…) zur Zahl." if "str" in m.groups() else ""
        return f"„{m[1].rstrip(':')}“ geht hier nicht: Links steht {a}, rechts {b}.{tip}"
    m = re.match(r"can only concatenate str \(not \"([^\"]+)\"\) to str", s)
    if m:
        return f"Ein Text lässt sich nur mit einem Text verbinden, hier folgt {_kind(m[1])}. Mit str(…) wird ein Text daraus."
    m = re.match(r"'([^']+)' object is not (callable|iterable|subscriptable)", s)
    if m:
        what = _kind(m[1])
        if m[2] == "callable":
            return (f"Das ist {what}, keine Funktion, und lässt sich nicht mit Klammern aufrufen. Vielleicht heißt eine "
                    f"Variable wie eine Funktion, oder es fehlt ein Rechenzeichen, z. B. 2 * (a + b).")
        if m[2] == "iterable":
            return (f"Hier wird eine Liste erwartet, das ist aber {what}."
                    + (" Zum Zählen: for i in range(10):" if m[1] in ("int", "float") else ""))
        return f"Eckige Klammern gehen nur bei Listen und Texten, das ist aber {what}."
    if re.match(r"'float' object cannot be interpreted as an integer", s):
        return "Hier ist nur eine ganze Zahl erlaubt. int(…) schneidet die Kommastellen ab, z. B. range(int(n))."
    m = re.match(r"'(\S+)' not supported between instances of '([^']+)' and '([^']+)'", s)
    if m:
        return f"„{m[1]}“ kann das nicht vergleichen: Links steht {_kind(m[2])}, rechts {_kind(m[3])}."
    m = re.match(r"(?:list|tuple|string) indices must be integers.*?(?:not '?(\w+)'?)?$", s)
    if m:
        return "In den eckigen Klammern muss eine ganze Zahl stehen, z. B. farben[0] oder farben[int(i)]."
    if re.match(r"cannot unpack non-iterable|cannot unpack", s):
        return "Links stehen mehrere Variablen, rechts steht aber nur ein einzelner Wert."
    return None


def _value_error(exc, ns):
    s = str(exc)
    if re.search(r"math domain error|expected a (?:non-negative|positive) input|expected a number in range", s):
        return "Diese Rechnung ist nicht möglich, z. B. die Wurzel oder der Logarithmus einer negativen Zahl."
    m = re.match(r"could not convert string to float: (.+)|invalid literal for int\(\) with base 10: (.+)", s)
    if m:
        return f"Der Text {m[1] or m[2]} ist keine Zahl."
    if s.startswith("not enough values to unpack") or s.startswith("too many values to unpack"):
        return "Links stehen nicht gleich viele Variablen wie rechts Werte."
    if type(exc) is ValueError and re.search(r"[äöüß]|Unbekannt|Ungültig", s):
        return s
    return None


def _import_error(exc, ns):
    name = (getattr(exc, "name", None) or "").split(".")[0]
    if isinstance(exc, ModuleNotFoundError) and name:
        # Der Name eines Imports ist nicht immer der Name des Pakets, deshalb kein fertiger Befehl zum Abtippen
        if os.environ.get("PLOTART_APP") == "1":     # Windows-Programm: hier gibt es keine Kommandozeile
            return (f"Das Paket „{name}“ ist nicht installiert. Du kannst es im Datei-Menü unter „Python-Paket hinzufügen“ "
                    f"laden; prüf vorher, ob das Paket wirklich so heißt.")
        return (f"Das Paket „{name}“ ist nicht installiert. Meist hilft „pip install {name}“; "
                f"prüf vorher, ob das Paket wirklich so heißt.")
    return None


def _syntax_error(exc, ns):
    s, line = exc.msg or "", (exc.text or "").strip()
    if isinstance(exc, TabError):
        return "Einrückung: In dieser Datei sind Tabulatoren und Leerzeichen gemischt. Nimm überall vier Leerzeichen."
    m = re.match(r"expected an indented block after (.+?) on line (\d+)", s)
    if m:
        return f"Einrückung fehlt: Nach Zeile {m[2]} muss mindestens eine Zeile um vier Leerzeichen eingerückt sein."
    if s.startswith("unexpected indent"):
        return "Diese Zeile ist zu weit eingerückt. Sie gehört an dieselbe Stelle wie die Zeile darüber."
    if s.startswith("unindent does not match"):
        return "Die Einrückung passt zu keiner Zeile darüber. Nimm immer vier Leerzeichen je Stufe."
    if s.startswith("expected ':'"):
        return "Am Ende der Zeile fehlt ein Doppelpunkt (nach for, if, else, while und def)."
    m = re.match(r"'(.)' was never closed", s)
    if m:
        return f"Die Klammer „{m[1]}“ wird nie geschlossen."
    m = re.match(r"unmatched '(.)'", s)
    if m:
        return f"Die Klammer „{m[1]}“ ist zu viel oder die passende davor fehlt."
    m = re.match(r"closing parenthesis '(.)' does not match opening parenthesis '(.)'", s)
    if m:
        return f"Die Klammern passen nicht zusammen: „{m[2]}“ geöffnet, „{m[1]}“ geschlossen."
    if s.startswith("unterminated triple-quoted"):
        return "Der Text mit drei Anführungszeichen (\"\"\") wird nie beendet."
    if s.startswith("unterminated"):
        return "Beim Text fehlt das schließende Anführungszeichen."
    if "forgot a comma" in s:
        return "Hier fehlt vermutlich ein Beistrich zwischen zwei Angaben."
    if "Maybe you meant '=='" in s and (not s.startswith("cannot assign") or re.match(r"(if|elif|while)\b", line)):
        return "Zum Vergleichen braucht es zwei Gleichheitszeichen: if a == b:"
    if s.startswith("cannot assign to"):
        return "Links vom Gleichheitszeichen muss ein Variablenname stehen."
    if "Missing parentheses in call to 'print'" in s:
        return "print braucht Klammern: print(\"Hallo\")"
    if s.startswith("invalid character"):
        return ("Hier steht ein Zeichen, das Python nicht kennt, z. B. ein typografisches Anführungszeichen (“) "
                "oder ein langer Strich (–). Tipp es neu mit der Tastatur.")
    if s.startswith("invalid decimal literal"):
        return "Ein Name darf nicht mit einer Ziffer beginnen, und Einheiten wie 10px gehören nicht zur Zahl."
    if s.startswith("'return' outside"):
        return "„return“ geht nur innerhalb einer Funktion (def)."
    if re.match(r"'(break|continue)' ", s):
        return "„break“ und „continue“ gehen nur innerhalb einer Schleife."
    if s.startswith("invalid syntax"):
        if re.search(r"\+\+|--", line):
            return "„i++“ gibt es in Python nicht. Schreib i += 1."
        if re.search(r"&&|\|\|", line):
            return "In Python heißt es „and“ und „or“ statt && und ||."
        if line.rstrip().endswith("{") or line.startswith("}"):
            return "Python verwendet Doppelpunkt und Einrückung statt geschwungener Klammern."
        if re.match(r"(let|var|const)\s", line):
            return "„let“, „var“ und „const“ braucht man in Python nicht. Schreib einfach x = 5."
        return "Diese Zeile versteht Python nicht. Prüf Klammern, Beistriche und Anführungszeichen, auch in der Zeile darüber."
    return None


_RULES = [(SyntaxError, _syntax_error), (NameError, _name_error), (AttributeError, _attribute_error),
          (TypeError, _type_error), (ImportError, _import_error), (ValueError, _value_error)]


def explain(exc: BaseException, ns: dict | None = None) -> str | None:
    """A German sentence for the error, or None. Never raises."""
    ns = ns or {}
    if type(exc).__module__.startswith("plotart."):         # eigene Fehler sind schon verständlich geschrieben
        return str(exc) or None
    try:
        for kind, rule in _RULES:
            if isinstance(exc, kind):
                return rule(exc, ns)
        if isinstance(exc, ZeroDivisionError):
            return "Division durch 0. Prüf den Wert unter dem Bruchstrich, z. B. mit max(1, n)."
        if isinstance(exc, IndexError):
            return ("Diese Stelle gibt es in der Liste nicht. Die erste hat die Nummer 0, die letzte len(liste) - 1. "
                    "Mit liste[i % len(liste)] beginnt es von vorne.")
        if isinstance(exc, KeyError):
            key = exc.args[0] if exc.args else "?"
            return f"Den Eintrag {key!r} gibt es nicht."
        if isinstance(exc, RecursionError):
            return "Eine Funktion ruft sich endlos selbst auf. Es fehlt die Bedingung, bei der sie aufhört."
        if isinstance(exc, MemoryError):
            return "Zu wenig Arbeitsspeicher. Verkleinere die Leinwand oder die Anzahl."
    except Exception:                       # noqa: BLE001 – eine Erklärung darf nie selbst stören
        return None
    return None
