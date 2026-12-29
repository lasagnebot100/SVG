"""Fehlernummern: Jede Meldung bekommt eine feste Nummer, unter der Erklärung und Lösung stehen.

Der Buchstabe nennt den Bereich, z. B. P201. Eine Nummer bleibt für immer gleich: Neue Fehler bekommen neue Nummern,
alte werden nicht umbenannt. Zugeordnet wird über den Text der Meldung (match). Dieselbe Liste verwendet die
Oberfläche (fehler.json, static/fehler.js), deshalb nur Ausdrücke, die Python und JavaScript gleich verstehen.
Zum Nachschlagen: lernen.html#fehler/P201.

Bei Python-Fehlern ist bad ein kurzer Code, der genau diesen Fehler auslöst; tests/test_learn.py führt ihn aus.
"""
from __future__ import annotations

import re
from functools import cache

AREAS = {
    "P": ("Python", "Fehler im Python-Code einer Skizze"),
    "S": ("Skizzen-Funktionen", "Eine Funktion von plotart kann mit den Angaben nichts anfangen"),
    "G": ("Shader und Grafikkarte", "GLSL-Code oder die Grafikkarte"),
    "J": ("p5.js und JavaScript", "Fehler in Skizzen, die im Browser laufen"),
    "L": ("Andere Sprachen", "Processing, R, Kotlin, OpenSCAD, openFrameworks"),
    "B": ("Bausteine", "Der Baustein-Editor kann aus den Bausteinen kein Bild machen"),
    "X": ("Export und Druck", "Bilder, Videos, PDF, 3D-Druck und Kunstdruck"),
    "M": ("Plotter und Laser", "Verbindung zum Gerät und Vorbereitung der Zeichnung"),
    "V": ("Verbindungen", "Andere Programme, Lichter, Takt und Video-Ausgabe"),
    "D": ("Dateien und Projekte", "Öffnen, Speichern, Sicherungen, Projektdateien"),
    "A": ("Programm", "Alles, was das Programm selbst betrifft"),
}
ENTRIES: list[dict] = []


def _e(code, title, match, meaning, fix, bad="", good="", lang="python"):
    ENTRIES.append({"code": code, "title": title, "match": match, "meaning": meaning,
                    "fix": [fix] if isinstance(fix, str) else fix, "bad": bad, "good": good, "lang": lang})


# ============================================================================================ P1 Schreibweise
_e("P101", "Einrückung fehlt", r"expected an indented block", "Nach einer Zeile mit Doppelpunkt (for, if, while, def, with) muss mindestens eine Zeile folgen, die dazugehört. Python erkennt das an der Einrückung.",
   ["Rücke die Zeile darunter um vier Leerzeichen ein.", "Soll dort noch nichts stehen, schreib vorläufig pass."],
   "for i in range(5):\ncircle(i * 50, 100, 40)", "for i in range(5):\n    circle(i * 50, 100, 40)")
_e("P102", "Zeile zu weit eingerückt", r"unexpected indent", "Diese Zeile beginnt weiter rechts als die Zeile darüber, obwohl kein neuer Block begonnen hat.",
   "Lösche die Leerzeichen am Anfang, bis die Zeile gleich weit links beginnt wie die darüber.",
   "d = 40\n    circle(100, 100, d)", "d = 40\ncircle(100, 100, d)")
_e("P103", "Einrückung passt nicht", r"unindent does not match", "Die Zeile steht zwischen zwei Stufen. Python weiß nicht, zu welchem Block sie gehört.",
   "Verwende je Stufe genau vier Leerzeichen.",
   "for i in range(5):\n    circle(i * 50, 100, 40)\n  square(0, 0, 10)", "for i in range(5):\n    circle(i * 50, 100, 40)\nsquare(0, 0, 10)")
_e("P104", "Tabulatoren und Leerzeichen gemischt", r"TabError|inconsistent use of tabs", "Manche Zeilen sind mit der Tabulatortaste eingerückt, andere mit Leerzeichen. Das sieht gleich aus, ist für Python aber verschieden.",
   "Lösche die Einrückung der betroffenen Zeilen und tipp sie mit vier Leerzeichen neu.",
   "for i in range(3):\n        circle(i, 10, 5)\n\tsquare(i, 10, 5)", "for i in range(3):\n    circle(i, 10, 5)\n    square(i, 10, 5)")
_e("P105", "Doppelpunkt fehlt", r"expected ':'", "Zeilen mit for, while, if, elif, else, def, class und with enden mit einem Doppelpunkt.",
   "Setze am Zeilenende einen Doppelpunkt.", "if width > 100\n    circle(50, 50, 20)", "if width > 100:\n    circle(50, 50, 20)")
_e("P106", "Klammer nicht geschlossen", r"was never closed", "Eine geöffnete Klammer hat kein Gegenstück. Python meldet die Stelle, an der sie aufgeht.",
   ["Ergänze die schließende Klammer.", "Bei verschachtelten Klammern hilft es, den Cursor daneben zu stellen: Der Editor hebt das Paar hervor."],
   "circle(100, 100, 50", "circle(100, 100, 50)")
_e("P107", "Klammer zu viel oder verwechselt", r"unmatched '|closing parenthesis '", "Eine schließende Klammer hat keine passende öffnende, oder runde und eckige Klammern sind vertauscht.",
   "Zähl die Klammern der Zeile von links nach rechts durch. Jede öffnende braucht genau eine schließende derselben Art.",
   "circle(100, 100, 50))", "circle(100, 100, 50)")
_e("P108", "Anführungszeichen fehlt", r"unterminated", "Ein Text beginnt mit einem Anführungszeichen und wird in derselben Zeile nicht beendet.",
   "Setze am Ende des Textes dasselbe Anführungszeichen wie am Anfang.", 'fill("tomato)', 'fill("tomato")')
_e("P109", "Beistrich fehlt", r"forgot a comma", "Zwischen zwei Angaben in Klammern fehlt vermutlich ein Beistrich.",
   "Trenne alle Angaben mit Beistrichen.", "circle(100 100, 50)", "circle(100, 100, 50)")
_e("P110", "Ein Gleichheitszeichen zu wenig", r"braucht es zwei Gleichheitszeichen", "Ein einzelnes = weist einen Wert zu. Zum Vergleichen braucht es zwei: ==.",
   "Schreib in Bedingungen == statt =.", "a = 5\nif a = 5:\n    circle(50, 50, 20)", "a = 5\nif a == 5:\n    circle(50, 50, 20)")
_e("P111", "Zuweisung an der falschen Stelle", r"cannot assign to|cannot delete", "Links vom Gleichheitszeichen muss ein Name stehen, der den Wert bekommt. Dort steht aber eine Rechnung, eine Zahl oder ein Aufruf.",
   "Vertausche die Seiten oder gib dem Wert einen Namen.", "width / 2 = x", "x = width / 2")
_e("P112", "print ohne Klammern", r"Missing parentheses in call to", "print ist eine Funktion und braucht Klammern. Die Schreibweise ohne Klammern stammt aus alten Python-Versionen.",
   "Setze die Ausgabe in runde Klammern.", 'print "Hallo"', 'print("Hallo")')
_e("P113", "Unbekanntes Zeichen", r"invalid character|invalid non-printable", "Im Code steht ein Zeichen, das Python nicht kennt. Meist kommt es aus einem Textprogramm oder einer Web-Seite: typografische Anführungszeichen (“ ”), ein langer Strich (–) oder ein unsichtbares Leerzeichen.",
   "Lösche das Zeichen und tipp es mit der Tastatur neu.", "fill(“tomato”)", 'fill("tomato")')
_e("P114", "Name beginnt mit einer Ziffer", r"invalid decimal literal|invalid imaginary|leading zeros in decimal", "Namen dürfen Ziffern enthalten, aber nicht damit beginnen. Auch Einheiten wie 10px gehören nicht in den Code, und Zahlen beginnen nicht mit 0.",
   "Stell die Ziffer ans Ende des Namens (kreis2 statt 2kreis) und lass Einheiten weg.", "size(400px, 400px)", "size(400, 400)")
_e("P115", "return außerhalb einer Funktion", r"'return' outside", "return gibt den Wert einer Funktion zurück und geht nur innerhalb von def.",
   ["Lösche die Zeile.", "Gehört sie zu einer Funktion, rücke sie um vier Leerzeichen ein."], "return 5", "def fuenf():\n    return 5")
_e("P116", "break oder continue außerhalb einer Schleife", r"'break' outside|'continue' not properly", "Beide steuern eine Schleife und gehen nur innerhalb von for oder while.",
   "Rücke die Zeile so ein, dass sie zur Schleife gehört, oder lösche sie.", "break", "for i in range(10):\n    if i == 5:\n        break")
_e("P117", "Schreibweise aus einer anderen Sprache", r"„i\+\+“ gibt es in Python nicht|heißt es „and“ und „or“|statt geschwungener Klammern|„let“, „var“ und „const“ braucht man", "Die Zeile sieht nach JavaScript, Java oder C aus. Python schreibt manches anders.",
   ["i++ heißt i += 1.", "&& und || heißen and und or.", "Blöcke entstehen durch Doppelpunkt und Einrückung statt { }.", "Variablen brauchen kein let, var oder const.",
    "Willst du p5.js oder Processing schreiben, stell oben die Sprache um."], "let x = 5", "x = 5")
_e("P199", "Zeile nicht verstanden", r"invalid syntax|SyntaxError|IndentationError|Syntaxfehler", "Python kann diese Zeile nicht lesen. Der Grund steht oft schon in der Zeile darüber, zum Beispiel eine fehlende Klammer.",
   ["Prüf Klammern, Beistriche und Anführungszeichen in dieser und der Zeile darüber.", "Setze ein # vor die Zeile. Läuft der Rest, liegt der Fehler genau dort."], "circle 100, 100, 50", "circle(100, 100, 50)")

# ============================================================================================ P2 Namen
_e("P201", "Name nicht bekannt", r"NameError", "Diesen Namen gibt es nicht. Er ist vertippt, oder die Variable bekommt erst später einen Wert.",
   ["Vergleich die Schreibweise. Groß und klein macht einen Unterschied.", "Eine Variable braucht zuerst einen Wert, z. B. farbe = 10.", "Texte und Farbnamen stehen in Anführungszeichen."],
   "cirle(100, 100, 50)", "circle(100, 100, 50)")
_e("P202", "Variable in der Funktion nicht angelegt", r"UnboundLocalError", "Eine Funktion verändert eine Variable, die außerhalb angelegt wurde. Python hält sie deshalb für eine neue, die noch keinen Wert hat.",
   ["Schreib als erste Zeile der Funktion global und den Namen.", "Oder übergib den Wert als Angabe und gib ihn mit return zurück."],
   "n = 0\ndef weiter():\n    n = n + 1\nweiter()", "n = 0\ndef weiter():\n    global n\n    n = n + 1\nweiter()")
_e("P203", "Rechnen mit nichts (None)", r"'NoneType' object has no attribute|Hier steht nichts \(None\)", "Vor dem Punkt steht kein Wert. Meist hat eine Funktion davor nichts zurückgegeben.",
   ["Prüf, ob die Funktion ein return hat.", "Zeichenfunktionen wie circle() geben nichts zurück. Speichere sie nicht in einer Variable."],
   "a = circle(50, 50, 20)\na.fill", "circle(50, 50, 20)")
_e("P204", "Eigenschaft gibt es nicht", r"AttributeError", "Der Name nach dem Punkt gehört nicht zu diesem Wert.",
   ["Vergleich die Schreibweise.", "Listen wachsen mit append(), nicht mit push() oder add()."], "punkte = []\npunkte.push(5)", "punkte = []\npunkte.append(5)")

# ============================================================================================ P3 Aufrufe und Arten von Werten
_e("P301", "Angabe fehlt", r"missing \d+ required", "Die Funktion braucht mehr Angaben, als in der Klammer stehen. Die Meldung nennt die fehlenden und den richtigen Aufruf.",
   "Ergänze die Angaben in der genannten Reihenfolge.", "circle(100, 100)", "circle(100, 100, 50)")
_e("P302", "Zu viele Angaben", r"takes .* positional arguments? but|takes no arguments", "In der Klammer stehen mehr Angaben, als die Funktion kennt.",
   ["Lösche die überzähligen Angaben.", "Bei Kommazahlen gehört ein Punkt hinein: 0.5 statt 0,5."], "circle(100, 100, 50, 20)", "circle(100, 100, 50)")
_e("P303", "Angabe unbekannt", r"unexpected keyword argument", "Die Funktion kennt keine Angabe mit diesem Namen.", "Nimm einen der Namen aus der Meldung oder lass den Namen weg.",
   'size(400, 400, einheit="mm")', 'size(400, 400, unit="mm")')
_e("P304", "Angabe doppelt", r"multiple values for argument", "Dieselbe Angabe steht einmal der Reihe nach und einmal mit Namen in der Klammer.",
   "Lösche eine der beiden.", "circle(100, 100, 50, x=20)", "circle(100, 100, 50)")
_e("P305", "Rechenzeichen passt nicht zu den Werten", r"unsupported operand|bad operand type", "Links und rechts vom Rechenzeichen stehen Werte, die sich nicht verrechnen lassen, zum Beispiel ein Text und eine Zahl.",
   ["Mach mit float(…) aus einem Text eine Zahl.", "Bei Listen rechnest du mit den einzelnen Werten: [x * 2 for x in liste]."], '"5" - 2', 'float("5") - 2')
_e("P306", "Text und Zahl verbunden", r"can only concatenate", "Mit + lassen sich nur zwei Texte oder zwei Listen verbinden.",
   ["Mach aus der Zahl einen Text: \"Bild \" + str(5).", "Oder schreib f\"Bild {n}\"."], 'text("Bild " + 5, 20, 20)', 'text("Bild " + str(5), 20, 20)')
_e("P307", "Das ist keine Funktion", r"object is not callable", "Runde Klammern rufen eine Funktion auf. Davor steht aber eine Zahl, ein Text oder eine Farbe.",
   ["Zwischen Zahl und Klammer fehlt vielleicht ein Malzeichen: 2 * (a + b).", "Vielleicht heißt eine Variable wie eine Funktion, etwa circle = 5. Gib ihr einen anderen Namen."],
   "circle = 5\ncircle(100, 100, 50)", "d = 5\ncircle(100, 100, d)")
_e("P308", "Hier wird eine Liste erwartet", r"object is not iterable|argument of type .* is not", "for und viele Funktionen gehen einen Wert nach dem anderen durch. Das geht nur bei Listen, Texten und range(…).",
   "Zum Zählen: for i in range(10):", "for i in 10:\n    circle(i * 20, 50, 10)", "for i in range(10):\n    circle(i * 20, 50, 10)")
_e("P309", "Eckige Klammern am falschen Wert", r"is not subscriptable|does not support item assignment", "Mit eckigen Klammern holst du einen Eintrag aus einer Liste. Hier steht davor keine Liste.",
   "Prüf, was in der Variable steht: print(wert) zeigt es in der Konsole.", "d = 5\nd[0]", "d = [5, 8]\nd[0]")
_e("P310", "Nur ganze Zahlen erlaubt", r"cannot be interpreted as an integer|indices must be integers|slice indices must", "range(…) und eckige Klammern brauchen ganze Zahlen. width / 10 ergibt aber eine Kommazahl.",
   ["Schneide die Kommastellen mit int(…) ab.", "Oder teile mit //, das ergibt gleich eine ganze Zahl."], "for i in range(width / 10):\n    circle(i * 10, 50, 5)", "for i in range(width // 10):\n    circle(i * 10, 50, 5)")
_e("P311", "Werte nicht vergleichbar", r"not supported between instances", "Größer und kleiner gibt es nur zwischen Zahlen oder zwischen Texten, nicht gemischt.",
   "Mach aus dem Text mit float(…) eine Zahl.", 'if "5" > 3:\n    circle(50, 50, 20)', 'if float("5") > 3:\n    circle(50, 50, 20)')
_e("P312", "Anzahl der Werte passt nicht", r"cannot unpack|values to unpack", "Links vom Gleichheitszeichen stehen nicht gleich viele Namen wie rechts Werte.",
   "Nimm für jeden Wert einen eigenen Namen: x, y = 10, 20.", "x, y = 1, 2, 3", "x, y = 1, 2")
_e("P399", "Wert von falscher Art", r"TypeError", "Eine Funktion hat einen Wert bekommen, mit dem sie nichts anfangen kann, zum Beispiel einen Text statt einer Zahl.",
   ["Lass dir den Wert anzeigen: print(type(wert), wert).", "Vergleich deinen Aufruf mit der Beschreibung unter „Nachschlagen“."], "len(5)", "len([5])")

# ============================================================================================ P4 Rechnen und Listen
_e("P401", "Division durch 0", r"ZeroDivisionError", "Der Wert unter dem Bruchstrich ist 0. Das passiert oft, wenn ein Regler auf 0 steht oder eine Schleife bei 0 beginnt.",
   ["Setze eine Untergrenze: 100 / max(1, n).", "Lass den Regler bei 1 beginnen."], "n = 0\nd = width / n", "n = 0\nd = width / max(1, n)")
_e("P402", "Rechnung nicht möglich", r"math domain error|expected a (non-?negative|positive) input|expected a number in range|math range error", "Zum Beispiel die Wurzel oder der Logarithmus einer negativen Zahl.",
   "Begrenze den Wert: sqrt(max(0, x)).", "sqrt(-4)", "sqrt(max(0, -4))")
_e("P403", "Stelle in der Liste gibt es nicht", r"IndexError", "Die Zählung beginnt bei 0. Eine Liste mit drei Einträgen hat also die Stellen 0, 1 und 2.",
   ["Mit farben[i % len(farben)] beginnt es nach dem letzten Eintrag von vorne.", "Prüf mit print(len(liste)), wie lang die Liste ist."], "farben = [1, 2, 3]\nfarben[3]", "farben = [1, 2, 3]\nfarben[2]")
_e("P404", "Eintrag gibt es nicht", r"KeyError", "Im Wörterbuch (dict) oder in den Daten fehlt ein Eintrag mit diesem Namen.",
   ["Vergleich die Schreibweise mit print(daten.keys()).", "Mit daten.get(\"name\", 0) bekommst du einen Ersatzwert."], 'd = {"a": 1}\nd["b"]', 'd = {"a": 1}\nd.get("b", 0)')
_e("P405", "Text ist keine Zahl", r"could not convert string to float|invalid literal for int", "float(…) und int(…) können nur Texte umwandeln, in denen eine Zahl steht.",
   ["Entferne Einheiten und Leerzeichen.", "Kommazahlen brauchen einen Punkt: \"3.5\" statt \"3,5\"."], 'float("3,5")', 'float("3.5")')
_e("P406", "Prüfung im Code nicht erfüllt", r"AssertionError", "Eine Zeile mit assert hat gemeldet, dass eine Bedingung nicht stimmt.", "Sieh nach, welche Bedingung hinter assert steht.", "assert 1 == 2", "assert 1 == 1")
_e("P407", "Zahl zu groß", r"OverflowError|cannot convert float (NaN|infinity)", "Das Ergebnis einer Rechnung ist unvorstellbar groß oder keine Zahl mehr (nan). Das passiert, wenn sich eine Bewegung in jedem Schritt verstärkt.",
   ["Begrenze den Wert mit constrain(x, -1000, 1000).", "Verkleinere den Zeitschritt oder die Kraft."], "x = 10.0 ** 400", "x = 10.0 ** 40")

# ============================================================================================ P5 Grenzen und Pakete
_e("P501", "Funktion ruft sich endlos selbst auf", r"RecursionError", "Bei Funktionen, die sich selbst aufrufen, fehlt die Bedingung zum Aufhören, oder sie wird nie erreicht.",
   "Beginne die Funktion mit einem Ausstieg: if tiefe == 0: return", "def baum():\n    baum()\nbaum()", "def baum(tiefe):\n    if tiefe == 0:\n        return\n    baum(tiefe - 1)\nbaum(5)")
_e("P502", "Arbeitsspeicher voll", r"MemoryError|Zu wenig Arbeitsspeicher|zu viel Speicher", "Die Skizze will mehr Daten anlegen, als in den Speicher passen.", ["Verkleinere die Leinwand oder die Anzahl.", "Such nach einer Liste, die in jedem Bild wächst und nie geleert wird."])
_e("P503", "Python-Paket fehlt", r"ModuleNotFoundError|No module named|Das Paket „.*“ ist nicht installiert", "Die Skizze verwendet ein Zusatzpaket, das auf diesem Computer nicht installiert ist.",
   ["Prüf, ob der Name nach import stimmt.", "Installiere das Paket mit pip install und seinem Namen, danach plotart neu starten."], "import gibtesnicht", "import math")
_e("P504", "Teil eines Pakets fehlt", r"ImportError|cannot import name", "Das Paket ist da, enthält aber diesen Namen nicht. Oft ist die Version zu alt oder der Name vertippt.",
   "Vergleich den Namen mit der Anleitung des Pakets oder aktualisiere es mit pip install -U.", "from math import wurzel", "from math import sqrt")
_e("P505", "Skizze abgebrochen", r"^Abgebrochen|zu lange gerechnet|antwortet nicht mehr|wurde beendet|Zeitüberschreitung|zu lange gedauert", "Die Berechnung wurde beendet, von dir oder weil sie nicht fertig geworden ist.",
   ["Such nach while-Schleifen, deren Bedingung nie falsch wird.", "Verkleinere zuerst Anzahl und Leinwand, bis das Bild rasch kommt."])

# ============================================================================================ S Funktionen von plotart
_e("S101", "Unbekanntes Papierformat", r"Unbekanntes Format .*A\d", "size() kennt dieses Format nicht.", "Nimm eines der Formate aus der Meldung oder gib die Maße an: size(210, 297, \"mm\").", 'size("A44")', 'size("A4")')
_e("S102", "Unbekannte Palette", r"Unbekannte Palette", "Eine Palette mit diesem Namen gibt es weder eingebaut noch unter deinen eigenen.",
   ["print(palettes()) zeigt alle Namen.", "Eigene Paletten gelten nur in dem Skizzen-Ordner, in dem du sie angelegt hast."], 'palette("bauhauss")', 'palette("bauhaus")')
_e("S103", "Unbekannte Farbe", r"(Unbekannte|Ungültige) Farbe|Farbe .*(nicht|unbekannt|ungültig)", "Die Farbe lässt sich nicht lesen.",
   ["Schreib sie als Hex-Wert mit sechs Stellen (\"#1f5fbf\"), als englischen Namen (\"tomato\") oder als drei Zahlen."], 'fill("#12")', 'fill("#112233")')
_e("S104", "Paar fehlt", r"pop\(\)|end_shape|vertex\(\)|begin_shape", "Manche Befehle gehören zusammen: push() und pop(), begin_shape() und end_shape(). Einer davon fehlt oder steht an der falschen Stelle.",
   ["Jedes push() braucht genau ein pop().", "Mit with push(): schließt plotart selbst ab."], "pop()", "push()\npop()")
_e("S105", "Auswahl gibt es nicht", r"(Unbekannt|unbekannt|gibt es nicht).*(Möglich|möglich|Erlaubt|Verfügbar)|Möglich( sind)?: ", "Eine Angabe ist nur aus einer festen Liste erlaubt. Die Meldung zählt die Möglichkeiten auf.",
   "Nimm einen der aufgezählten Namen, genau so geschrieben.", 'fill_lines(rect_shape(0, 0, 50, 50), "karo")', 'fill_lines(rect_shape(0, 0, 50, 50), "kreuz")')
_e("S106", "Datei nicht gefunden", r"(Datei|Schrift) .*nicht gefunden|FileNotFoundError|No such file", "Bilder, Daten und Schriften sucht plotart im Ordner deiner Skizzen, dort im Unterordner „daten“.",
   ["Zieh die Datei ins Studio, dann landet sie am richtigen Ort.", "Vergleich Name und Endung, auch Groß und Klein."], 'load_image("gibtesnicht.png")', 'load_image("beispiel:kugeln")')
_e("S107", "Datei nicht lesbar", r"nicht lesbar|konnte nicht gelesen|nur TrueType|Zeichentabelle|Bit wird nicht unterstützt|möglich sind STL|enthält keine Flächen|kein gültiges JSON", "Die Datei ist da, hat aber ein Format, das plotart nicht versteht, oder sie ist beschädigt.",
   ["Bilder als PNG oder JPG speichern, Ton als WAV, Schriften als .ttf.", "Öffne die Datei in einem anderen Programm und speichere sie neu."])
_e("S108", "Zusatzpaket für diese Funktion fehlt", r"pip install|wird (Pillow|shapely|numpy|scipy) (gebraucht|benötigt)", "Einige Funktionen brauchen ein Zusatzpaket, zum Beispiel Pillow für Bilder, numpy für Simulationen oder shapely für Flächen.",
   ["Führe den Befehl aus der Meldung aus und starte plotart neu.", "In der Windows-App sind die üblichen Pakete schon dabei."])
_e("S199", "Angabe ungültig", r"SketchError|DataError|GeometryError|ValueError", "Eine Funktion hat einen Wert bekommen, der hier nicht geht. Die Meldung sagt, welcher und warum.",
   ["Vergleich deinen Aufruf mit der Beschreibung unter „Nachschlagen“.", "Setze testweise einfache Werte ein und ändere sie einzeln zurück."], "size(-5, 100)\nraise ValueError('Ungültige Größe')", "size(500, 100)")

# ============================================================================================ G Shader, Grafikkarte
_e("G101", "mainImage fehlt", r"braucht eine Funktion mainImage", "Ein Shader braucht eine Funktion, die für jeden Bildpunkt die Farbe berechnet.",
   "Schreib den Code in void mainImage(out vec4 fragColor, in vec2 fragCoord) { … }.", "vec3 farbe = vec3(1.0);", "void mainImage(out vec4 fragColor, in vec2 fragCoord) {\n  fragColor = vec4(1.0);\n}", "glsl")
_e("G102", "Strichpunkt oder Klammer fehlt", r"syntax error|unexpected '|unexpected token|Shader.*unexpected", "In GLSL endet jede Anweisung mit einem Strichpunkt. Fehlt er, meldet der Shader oft erst die Zeile danach.",
   ["Prüf die genannte Zeile und die darüber auf ; und Klammern."], "vec2 uv = fragCoord / iResolution.xy\nfloat d = 1.0;", "vec2 uv = fragCoord / iResolution.xy;\nfloat d = 1.0;", "glsl")
_e("G103", "Name im Shader nicht bekannt", r"undeclared identifier|undefined variable|'\w+' undeclared|no function with name|no matching (overloaded )?function", "Eine Variable oder Funktion ist vertippt, wurde nicht angelegt oder bekommt Werte der falschen Art.",
   ["Variablen brauchen eine Art: float d = 0.5;", "Eigene Funktionen müssen über der Stelle stehen, an der du sie verwendest."], "d = length(uv);", "float d = length(uv);", "glsl")
_e("G104", "Arten von Werten passen nicht zusammen", r"cannot convert|wrong operand types|type mismatch|could not implicitly convert|initializer of type|incompatible types|operands to|constructor", "GLSL unterscheidet streng zwischen ganzen Zahlen, Kommazahlen und Vektoren.",
   ["Schreib Zahlen mit Punkt: 1.0 statt 1.", "Eine Farbe hat drei Werte: vec3(…). fragColor braucht vier: vec4(farbe, 1.0)."], "float d = 1;", "float d = 1.0;", "glsl")
_e("G105", "Grafik nicht verfügbar", r"OpenGL|WebGL|moderngl", "Der Computer oder der Browser stellt die nötige Grafik-Schnittstelle nicht bereit.",
   ["Aktualisiere den Treiber der Grafikkarte.", "Im Browser: Hardwarebeschleunigung in den Einstellungen einschalten."])
_e("G106", "Shader-Bild zu groß", r"Shader-Bild zu groß", "Die Grafikkarte schafft Bilder nur bis zu einer bestimmten Größe.", "Exportiere kleiner oder in Kacheln (Großformat drucken).")
_e("G107", "GPU-Partikel nicht möglich", r"GPUError|Grafikkarte|WGSL|create_gpu_particles|create_fractal_form|draw_fractal_cloud|Millionen Punkte", "Die Partikel auf der Grafikkarte können mit diesen Angaben nicht starten.",
   ["Lies die Meldung: Sie nennt die Angabe und die Grenzen.", "Ohne passende Grafikkarte rechnet plotart mit dem Prozessor. Nimm dann weniger Partikel."])
_e("G199", "Shader fehlerhaft", r"ShaderError|Shader", "Der Shader lässt sich nicht übersetzen.", "Nimm Zeilen mit // aus dem Code, bis er läuft. Dann weißt du, wo der Fehler liegt.", "", "", "glsl")

# ============================================================================================ J JavaScript
_e("J101", "Name nicht bekannt", r"is not defined|Can't find variable", "Diese Variable oder Funktion gibt es nicht. JavaScript unterscheidet Groß und Klein: createCanvas, nicht createcanvas.",
   ["Vergleich die Schreibweise.", "Leg Variablen mit let an: let x = 5;"], "crcle(100, 100, 50);", "circle(100, 100, 50);", "p5")
_e("J102", "Wert ist leer (undefined)", r"Cannot (read|set) propert|undefined is not an object|null is not an object", "Du greifst auf etwas zu, das es noch nicht gibt, zum Beispiel auf die Stelle 10 einer Liste mit fünf Einträgen.",
   ["Prüf die Länge der Liste und ob die Schleife rechtzeitig aufhört: i < liste.length.", "Bilder und Schriften lädst du in preload()."], "let p = [];\np[0].x = 5;", "let p = [{ x: 0 }];\np[0].x = 5;", "p5")
_e("J103", "Das ist keine Funktion", r"is not a function|is not a constructor", "Vor der Klammer steht etwas, das sich nicht aufrufen lässt. Oft heißt eine Variable wie eine Funktion von p5.js.",
   "Gib der Variable einen anderen Namen, zum Beispiel f statt fill.", "let fill = 5;\nfill(255);", "let f = 5;\nfill(255);", "p5")
_e("J104", "Klammer oder Zeichen falsch", r"Unexpected (token|identifier|end of input|string|number)|missing \)|Invalid or unexpected|SyntaxError", "JavaScript kann den Code nicht lesen. Meist fehlt eine Klammer, ein Beistrich oder ein Anführungszeichen.",
   ["Zähl die geschwungenen Klammern: Jede { braucht eine }.", "Der Fehler liegt oft eine Zeile weiter oben."], "function draw() {\n  circle(50, 50, 20;\n}", "function draw() {\n  circle(50, 50, 20);\n}", "p5")
_e("J105", "Konstante verändert", r"Assignment to constant|invalid assignment to const", "const legt einen Wert fest, der sich nicht mehr ändern darf.", "Nimm let statt const.", "const x = 0;\nx = x + 1;", "let x = 0;\nx = x + 1;", "p5")
_e("J106", "Variable zu früh verwendet", r"before initialization|has already been declared", "Die Variable wird benutzt, bevor sie mit let angelegt ist, oder sie wird zweimal angelegt.", "Leg jede Variable genau einmal an, über der Stelle, an der du sie verwendest.", "x = 5;\nlet x;", "let x;\nx = 5;", "p5")
_e("J107", "Endlose Wiederholung", r"Maximum call stack|too much recursion", "Eine Funktion ruft sich selbst auf und hört nicht auf.", "Beginne die Funktion mit einem Ausstieg: if (tiefe === 0) return;", "function baum() { baum(); }", "function baum(t) { if (t === 0) return; baum(t - 1); }", "p5")
_e("J108", "Typ passt nicht", r"TS(2322|2345|2362|2363|2365|2367|2769)\b", "TypeScript erwartet hier eine andere Art von Wert, zum Beispiel eine Zahl statt eines Textes.",
   ["Vergleiche den Typ in der Meldung mit deiner Angabe.", "Aus Text wird mit Number(…) eine Zahl, aus einer Zahl mit String(…) ein Text."], 'let x: number = "10";', "let x: number = 10;", lang="p5")
_e("J109", "TypeScript kennt den Namen nicht", r"TS(2304|2339|2551|2552|2305|2307|2503)\b", "Diesen Namen gibt es an dieser Stelle nicht. Meist ist es ein Tippfehler, oder die Eigenschaft fehlt im interface.",
   ["Prüf Groß- und Kleinschreibung.", "Ergänze die Eigenschaft im interface oder leg die Variable mit let an."], "let kreis = 5; circle(kries, 5, 5);", "let kreis = 5; circle(kreis, 5, 5);", lang="p5")
_e("J110", "Zu viele oder zu wenige Angaben", r"TS(2554|2555|2556|2575)\b", "Die Funktion bekommt mehr oder weniger Angaben, als sie erwartet.", "Zähl die Angaben in den Klammern und vergleiche sie mit der Funktion.",
   "square(10, 10);", "square(10, 10, 50);", lang="p5")
_e("J111", "TypeScript versteht die Zeile nicht", r"TS1\d{3}\b", "In der Zeile fehlt ein Zeichen, oder eines ist zu viel. Oft liegt der Fehler schon in der Zeile darüber.", "Zähl Klammern und Anführungszeichen und prüf die Beistriche.",
   "circle(10, 10;", "circle(10, 10, 5);", lang="p5")
_e("J112", "Paket nicht dabei", r"Das Paket „.*“ ist nicht dabei", "Die Skizze importiert etwas, das plotart nicht mitliefert.", "Dabei sind three und p5. Andere Pakete gehen im Studio mit voller Adresse, zum Beispiel https://esm.sh/ und dem Namen.", lang="p5")
_e("J198", "Hinweis von TypeScript", r"\(TS\d+\)", "TypeScript findet eine Stelle, an der Code und Typen nicht zusammenpassen.", "Lies die Meldung und sieh dir die Zeile an. Das Bild läuft oft trotzdem.", lang="p5")
_e("J199", "Fehler im Sketch", r"Uncaught|ReferenceError|RangeError", "Der Browser meldet einen Fehler, für den es keine genauere Erklärung gibt.", "Lies die Zeile aus der Meldung und lass dir Werte mit console.log(…) anzeigen.", "", "", "p5")

# ============================================================================================ L andere Sprachen
_e("L101", "Processing nicht gefunden", r"Processing .*(nicht gefunden|installier)", "Zum Ausführen von Processing-Skizzen muss Processing 4 auf dem Computer installiert sein.",
   ["Installiere Processing von processing.org und starte plotart neu.", "Ohne Processing hilft „Nach plotart“: Die Skizze wird in Python übersetzt."], lang="processing")
_e("L102", "R nicht gefunden", r"\bR .*(nicht gefunden|installier)|Rscript", "Zum Ausführen von R-Skripten muss R installiert sein.", ["Installiere R von cran.r-project.org und starte plotart neu.", "In der Web-Version läuft R ohne Installation."], lang="r")
_e("L103", "Java fehlt oder ist zu alt", r"Java \d*.*(nicht|älter|neuer|braucht|gefunden)|braucht (es )?Java|JDK", "Kotlin braucht Java 21 oder neuer.", ["Installiere ein aktuelles JDK, zum Beispiel von adoptium.net.", "Danach plotart neu starten."], lang="kotlin")
_e("L104", "Kotlin startet nicht", r"Kotlin|gȧrt", "Der Hilfsprozess für Kotlin lässt sich nicht einrichten.", ["Beim ersten Mal braucht er eine Internetverbindung und einige Minuten.", "Versuch es danach noch einmal."], lang="kotlin")
_e("L105", "openFrameworks nicht bereit", r"openFrameworks|MSYS2|„make“", "openFrameworks oder das nötige Bauwerkzeug fehlt.", "Folge den Schritten aus der Meldung, die Anleitung steht im Bereich „Bibliotheken“.", lang="cpp")
_e("L106", "Bibliothek nicht verfügbar", r"Bibliothek|Archiv", "Eine Processing-Bibliothek ließ sich nicht laden oder einbauen.", ["Prüf die Internetverbindung.", "Versuch es später noch einmal."], lang="processing")
_e("L107", "OpenSCAD nicht bereit", r"OpenSCAD|SCAD", "OpenSCAD konnte das Modell nicht berechnen.", "Lies die Zeile aus der Meldung. Oft fehlt ein Strichpunkt oder eine Klammer.", lang="openscad")
_e("L108", "Sprache braucht das Programm am Computer", r"nur in der Desktop-Version", "Diese Sprache braucht ein installiertes Programm und läuft deshalb nicht im Browser.", "Öffne die Skizze in der Windows-App oder mit plotart am Computer.")
_e("L109", "Nichts gezeichnet", r"hat nichts gezeichnet|kein Bild erzeugt", "Der Code lief ohne Fehler durch, hat aber kein Bild erzeugt.", "Prüf, ob die Zeichenbefehle wirklich ausgeführt werden, und ob du in R plot() oder print(p) aufrufst.")
_e("L110", "Name in R oder Kotlin nicht bekannt", r"object '.*' not found|could not find function|Unresolved reference|cannot find symbol|does not exist", "Diesen Namen kennt die Sprache an dieser Stelle nicht. Er ist vertippt, oder die Variable bekommt erst später einen Wert.",
   ["Vergleiche die Schreibweise, Groß und klein macht einen Unterschied.", "In R macht library(…) die Funktionen eines Pakets bekannt."], "plot(x)", "x <- 1:10; plot(x)")
_e("L111", "Zeichen oder Klammer falsch", r"[Ss]yntax error|unexpected (symbol|string|numeric|end of input|'|input)|Expecting|Missing", "In der Zeile fehlt ein Zeichen, oder eines ist zu viel. Oft liegt der Fehler schon in der Zeile darüber.",
   "Zähl Klammern und Anführungszeichen. Die Meldung nennt meist das erwartete Zeichen.", "plot(1:10", "plot(1:10)")
_e("L199", "Fehler im Code", r"$^", "Das Programm der Sprache meldet einen Fehler, für den es noch keine eigene Erklärung gibt.", ["Lies die Zeile in der Meldung und sieh sie dir im Code an.", "Nimm die letzte Änderung zurück und bau sie in kleinen Schritten neu ein."])

# ============================================================================================ B Bausteine
_e("B101", "Verbindung fehlt oder passt nicht", r"Verbindung|passt nicht an|braucht .* davon gibt es", "Ein Anschluss ist leer, doppelt belegt oder mit einem unpassenden Baustein verbunden.",
   "Der betroffene Baustein ist markiert. Verbinde gleichfarbige Anschlüsse.")
_e("B102", "Wert im Baustein ungültig", r"braucht eine (Zahl|Farbe)|muss zwischen|braucht einen Namen|„Bis“ größer|Auswahl „|Zwei Regler heißen", "In einem Feld steht etwas, das dort nicht geht.", "Korrigiere das Feld im markierten Baustein.")
_e("B103", "Formel nicht verstanden", r"Formel", "Die Formel enthält unbekannte Namen oder ist unvollständig.", "Erlaubt sind a, b, c, d, pi, Rechenzeichen und Funktionen wie sin(). Beispiel: sin(a) * 40 + b")
_e("B199", "Bausteine ergeben kein Bild", r"Baustein|GraphError", "Aus den Bausteinen lässt sich gerade keine Skizze machen.", "Es braucht genau einen Baustein „Bild“, und alles muss dorthin führen.")

# ============================================================================================ X Export und Druck
_e("X101", "ffmpeg fehlt", r"ffmpeg wurde nicht gefunden|Installieren: https://ffmpeg", "Videos brauchen das Programm ffmpeg.", "Führe pip install imageio-ffmpeg aus oder installiere ffmpeg, danach plotart neu starten.")
_e("X102", "Video fehlgeschlagen", r"ffmpeg", "ffmpeg hat das Video abgebrochen.", ["Versuch es mit MP4 und einer kleineren Größe.", "Prüf, ob auf der Festplatte noch Platz ist."])
_e("X103", "Skizze ist nicht animiert", r"nicht animiert", "Für ein Video braucht es eine Funktion draw(), die laufend neue Bilder zeichnet.", "Leg draw() an und verwende t, damit sich etwas bewegt.")
_e("X104", "Datei ist noch offen", r"ließen sich nicht speichern|noch in einem anderen Programm|Permission denied|PermissionError", "Ein anderes Programm hält die Datei fest, oder du darfst in diesen Ordner nicht schreiben.", ["Schließ die Datei im anderen Programm.", "Wähl einen anderen Ordner."])
_e("X105", "Bild zu groß", r"zu groß|Millionen Pixel|größer als 4 GB|höchstens 65", "Das Ergebnis würde mehr Speicher brauchen als vorgesehen.", "Verringere Auflösung oder Format, oder drucke in Kacheln.")
_e("X106", "Druckeinstellung ungültig", r"Beschnitt|Passepartout|Auflage|Exemplar|Zertifikat|Farbauftrag|Aufhellung|dpi|Endformat|Rahmen ist|Rand (muss|ist)|Bildbreite", "Ein Wert im Fenster „Kunstdruck“ liegt außerhalb der Grenzen oder passt nicht zu einem anderen.", "Die Meldung nennt den Wert und den erlaubten Bereich.")
_e("X107", "Farbprofil passt nicht", r"[Pp]rofil", "Das gewählte ICC-Profil passt nicht zum Druckverfahren.", "Für die Druckerei brauchst du ein CMYK-Profil, für den eigenen Drucker eines vom Papierhersteller.")
_e("X108", "Blender fehlt oder meldet einen Fehler", r"Blender", "Der 3D-Export braucht Blender.", "Installiere Blender von blender.org. Die Meldung zeigt sonst, was Blender beanstandet.")
_e("X109", "Kein Körper für den 3D-Druck", r"STL|Relief|Körper", "Für den 3D-Druck braucht es geschlossene 3D-Formen.", "Verwende box(), sphere() oder mesh(), oder wähl „Relief“, dann wird das Bild zur Höhenkarte.")
_e("X199", "Export fehlgeschlagen", r"Export|exportier", "Der Export ist nicht fertig geworden.", "Prüf, ob die Skizze selbst ohne Fehler läuft, und versuch es mit kleineren Einstellungen.")

# ============================================================================================ M Plotter und Laser
_e("M101", "Keine Linien zum Zeichnen", r"keine Linien zum Zeichnen", "Ein Plotter fährt Linien nach. Bilder, Shader und Pixel haben keine.",
   ["Zeichne mit line(), polyline(), circle() und Co.", "Aus einem Bild machen engrave(), stipple() oder halftone() Linien und Punkte."])
_e("M102", "Gerät nicht gefunden", r"meldet sich kein|Kein eindeutiger Anschluss|Anschluss .*(lässt sich nicht öffnen|angeben)", "plotart erreicht den Plotter nicht.",
   ["Prüf Kabel und Strom.", "Schließ andere Programme, die das Gerät verwenden (Inkscape, UGS, LightBurn).", "Wähl den Anschluss von Hand aus."])
_e("M103", "Verbindung verloren", r"Verbindung zum Gerät verloren|antwortet nicht|neu gestartet|Platine wird nicht fertig", "Das Gerät hat während der Arbeit aufgehört zu antworten.", ["Prüf Kabel und Stromversorgung.", "Nimm ein kürzeres USB-Kabel ohne Verteiler."])
_e("M104", "Zeichnung passt nicht aufs Gerät", r"passt nicht auf das Gerät", "Die Zeichnung ist größer als der Arbeitsbereich oder liegt daneben.", ["Wähl ein kleineres Papier oder verschieb die Zeichnung.", "Prüf im Gerät den Nullpunkt."])
_e("M105", "Alarm am Gerät", r"Alarmzustand|Endschalter|Gerät meldet|nicht bereit|lehnt .* ab|meldet einen Fehler", "Das Gerät hat sich aus Sicherheitsgründen angehalten.", ["Sieh nach, ob etwas im Weg liegt.", "Mach eine Referenzfahrt oder lös den Alarm, dann starte neu."])
_e("M106", "Laser-Einstellung fehlt oder ist unsicher", r"[Ll]aser", "Leistung, Tempo oder der Laser-Modus stimmen nicht. plotart startet dann nicht.", "Trag Leistung und Tempo für jeden Schritt ein und schalte am Gerät den Laser-Modus ein ($32=1).")
_e("M107", "Nicht bestätigt", r"Bestätigung|selbst bestätigst|schon gestartet", "Ein Gerät bewegt sich nur, wenn du den Start ausdrücklich bestätigst.", "Prüf Stift, Papier und Arbeitsbereich und bestätige dann den Start.")
_e("M108", "Stift-Einstellung ungültig", r"Stift", "Die Stiftauswahl oder die Höhen für oben und unten passen nicht.", "Stift oben und unten müssen verschieden sein, und jede gewählte Stiftnummer muss es geben.")
_e("M199", "Geräte-Einstellung ungültig", r"Gerät|G-Code|AxiDraw|Nullpunkt|pyserial", "Eine Einstellung passt nicht zu diesem Gerät.", "Wähl das richtige Gerät aus der Liste und setz die Einstellungen zurück.")

# ============================================================================================ V Verbindungen
_e("V101", "Lichter nicht erreichbar", r"wled|im Netzwerk nicht zu finden|Arduino", "Der LED-Controller antwortet nicht.", ["Prüf, ob Computer und Controller im selben Netzwerk sind.", "Bei USB: Schließ die Arduino IDE."])
_e("V102", "Ableton Link fehlt", r"Ableton Link|LinkPython", "Für den gemeinsamen Takt fehlt ein Zusatzpaket.", "Führe den Befehl aus der Meldung aus und starte plotart neu.")
_e("V103", "Video-Ausgabe nicht möglich", r"NDI|Spout", "Das Bild lässt sich nicht an andere Programme weitergeben.", "Installiere das Paket aus der Meldung. Spout gibt es nur unter Windows.")
_e("V104", "Verbindung abgelehnt", r"darf sich nicht mit plotart verbinden|fremden Webseiten|Zugangs-Token|Live-Verbindung", "plotart nimmt aus Sicherheitsgründen nur bekannte Programme an.", ["Öffne die Adresse, die plotart beim Start anzeigt, samt Schlüssel.", "Erlaube Verbindungen im Bereich „Verbinden“."])

# ============================================================================================ D Dateien und Projekte
_e("D101", "Dateiname ungültig oder vergeben", r"gibt es schon|Name .*(ungültig|nicht erlaubt)|Ungültiger (Name|Datei)", "Unter diesem Namen kann nicht gespeichert werden.", "Nimm einen anderen Namen ohne Sonderzeichen wie / \\ : * ?")
_e("D102", "Skizze nicht gefunden", r"Skizze .*(nicht gefunden|gibt es nicht)|Ordner .*(nicht gefunden|gibt es nicht)", "Die Datei wurde verschoben, umbenannt oder gelöscht.", "Sieh in der Übersicht und im Papierkorb nach.")
_e("D103", "Sicherung nicht verfügbar", r"Sicherung", "Diese Sicherung ist nicht mehr da oder beschädigt.", "Nimm eine andere aus der Liste. Die neueste steht oben.")
_e("D104", "Projektdatei nicht lesbar", r"Projekt", "Die Datei ist kein plotart-Projekt, beschädigt oder aus einer neueren Version.", "Aktualisiere plotart und öffne die Datei noch einmal.")
_e("D105", "Dateityp nicht erlaubt", r"Dateityp|Datei zu groß", "plotart nimmt Bilder, Ton, Video, 3D-Modelle, Tabellen und Schriften bis 50 MB an.", "Wandle die Datei in ein übliches Format um oder verkleinere sie.")
_e("D106", "Stelle im Code nicht veränderbar", r"EditError|im Code nicht|im Code berechnet|mit der Maus|Code hat sich inzwischen", "Diese Form entsteht durch eine Rechnung oder Schleife. Mit der Maus lässt sie sich deshalb nicht einzeln verschieben.", "Ändere die Werte im Code oder bau dir mit param() einen Regler.")

# ============================================================================================ A Programm
_e("A101", "Programm antwortet nicht", r"Failed to fetch|NetworkError|Load failed|fetch failed", "Die Oberfläche erreicht plotart nicht mehr. Das Programm wurde beendet, oder der Computer war im Ruhezustand.", ["Starte plotart neu und lade die Seite neu.", "Dein Code bleibt im Browser erhalten."])
_e("A102", "Keine Internetverbindung", r"Internetverbindung|nicht erreichbar|konnte nicht geladen werden|getaddrinfo|URLError|timed out", "Etwas muss einmal aus dem Netz geladen werden, und das ist gerade nicht möglich.", "Prüf die Verbindung und versuch es noch einmal.")
_e("A103", "Datei stimmt nicht mit der Prüfsumme überein", r"Prüfsumme|geprüften Fassung", "Eine geladene Datei ist nicht die erwartete. plotart verwendet sie deshalb nicht.", "Versuch es später noch einmal. Bleibt es dabei, melde es bitte.")
_e("A104", "Befehl nicht bekannt", r"unbekannter Befehl", "Oberfläche und Programm haben verschiedene Versionen.", "Lade die Seite mit Strg + F5 neu.")
_e("A105", "Fehler in der Skizze", r"Die Skizze hat einen Fehler|Fehler in Bild", "Das Programm wollte die Skizze verwenden, sie läuft aber nicht ohne Fehler durch.", "Öffne die Skizze im Studio. Dort stehen Zeile, Nummer und Erklärung.")
_e("A120", "Einrichtung nicht geklappt", r"wurde nicht installiert|App-Installer|Nicht geklappt|noch nicht installiert|über seine Web-Seite laden", "Ein Programm oder Paket ließ sich nicht von selbst installieren.",
   ["Lade es über den Link in Einstellungen › Einrichtung selbst herunter.", "Starte plotart danach neu und prüf in der Einrichtung, ob es gefunden wird."])
_e("A121", "Paket nicht gefunden", r"pypi\.org|Namen eines Pakets", "Unter diesem Namen lässt sich gerade kein Python-Paket laden.", ["Vergleiche den Namen mit der Anleitung des Pakets, er heißt oft anders als beim import.", "Prüf, ob der Computer im Internet ist."])
_e("A999", "Anderer Fehler", r"", "Für diesen Fehler gibt es noch keine eigene Erklärung.",
   ["Lies die Meldung und sieh dir die genannte Zeile an.", "Nimm Zeilen mit # aus dem Code, bis er läuft. Die zuletzt entfernte ist die richtige Spur."])

# Welche Bereiche zuerst gefragt werden. Ein Fehler in einer Skizze ist zuerst ein Python-Fehler, dann einer von plotart.
ORDER = {"python": "SPGA", "p5": "JA", "typescript": "JGA", "three": "JGA", "glsl": "GA", "": "LMVDXGSPA"}
# Befehle des Programms gehören zu einem Bereich: Dort wird zuerst gesucht, und dort landet auch, was sonst nirgends passt.
COMMAND_AREAS = [(r"print_|export_|sketch_(stl|png|layered)|viewer|embed|blender", "X"), (r"plot_|sketch_(plot|laser)", "M"),
                 (r"node_", "B"), (r"kotlin_|r_run|pde_|scad_|of_", "L"), (r"app_|live_", "V"), (r"setup_", "A"),
                 (r"sketch_f|trash_|backup_|project_|settings_|palettes_|asset_|history_|code_edit", "D")]


def _short(text: str) -> str:
    """The last line „NameError: …“ of a trace, without the code around it."""
    lines = [x for x in (text or "").strip().splitlines() if re.match(r"[\w.]*(Error|Exception|Interrupt|Exit)\b", x)]
    return lines[-1] if lines else ""


@cache
def _compiled() -> dict[str, list]:
    out: dict[str, list] = {}
    for e in ENTRIES:
        out.setdefault(e["code"][0], []).append((e["code"], re.compile(e["match"])))
    return out


def code_for(message: str, trace: str = "", lang: str = "", command: str = "") -> str:
    """The number of an error message. lang: "python", "p5", "glsl" or "" for messages of the program itself;
    command: the command that answered with the message."""
    kind = _short(trace)
    own = re.match(r"(?:\w+\.)*(SketchError|DataError|GeometryError|ShaderError|GPUError|ValueError)\b", kind)
    text = f"{message}\n{kind}"
    order = ORDER.get(lang, ORDER[""])
    if lang == "python" and own is None:             # Fehler von Python selbst, nicht von plotart
        order = "PGSA"
        if re.match(r"(FileNotFoundError|ImportError)\b", kind) and not re.search(r"cannot import name", kind):
            order = "SPA"
    elif own and own[1] == "ValueError":             # beides möglich: zuerst die bekannten Python-Meldungen
        order = "PSA"
    elif own and own[1] in ("ShaderError", "GPUError"):
        order = "GSA"
    home = next((a for rx, a in COMMAND_AREAS if re.match(rx, command)), "") if not lang else ""
    if home:
        order = home + order.replace(home, "")
    for area in order:
        for code, rx in _compiled().get(area, ()):
            if code != "A999" and rx.search(text):
                return code
    rest = home + "199"
    return rest if any(e["code"] == rest for e in ENTRIES) else "A999"


def catalog() -> dict:
    return {"areas": {k: {"name": n, "about": a} for k, (n, a) in AREAS.items()}, "entries": ENTRIES, "order": ORDER, "commands": COMMAND_AREAS}


def mark(out: dict, command: str = "") -> dict:
    """Add "code" to an answer that reports an error (used where answers leave the program)."""
    if isinstance(out, dict):
        if isinstance(out.get("error"), str) and out["error"] and "code" not in out:
            out["code"] = code_for(out["error"], command=command)
        if isinstance(out.get("graph_error"), str) and "code" not in out:
            out["code"] = code_for(out["graph_error"], command="node_")
        err = out.get("sketch_error")
        if isinstance(err, dict) and "code" not in err:
            err["code"] = code_for(str(err.get("message") or ""), str(err.get("trace") or ""), "python" if err.get("trace") else "", command)
    return out
