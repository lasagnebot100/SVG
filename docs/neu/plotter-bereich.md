### Neu
- **Eigener Bereich „Plotter“:** In sechs Schritten vom Werk zum fertigen Blatt (Werk, Blatt, Stifte, Linien, Gerät, Prüfen), mit einer Vorschau in echter Größe.
- **Papier und Ränder:** Jedes Werk lässt sich auf A6 bis A1 oder ein eigenes Format einpassen, verschieben und vergrößern. Was über den Rand ragt, wird abgeschnitten und gemeldet.
- **Stifte einzeln einstellen:** Reihenfolge, Name, Farbe, Tempo, Stifthöhe und Wiederholungen je Stift. Mehrere Farben können sich einen Stift teilen, Ebenen bekommen auf Wunsch eigene Durchgänge.
- **Prüfen vor dem Zeichnen:** plotart sagt dir, was am Papier anders wird, zum Beispiel Flächen ohne Füllung, winzige Striche oder zu viel Tinte, und führt dich zur passenden Einstellung.
- **Testblätter:** Maßstab, Stiftbreite, Tempo und Stifthöhe ausprobieren, bevor das erste Werk aufs Papier kommt.
- **SVG-Dateien plotten:** auch Zeichnungen aus Inkscape, Illustrator oder Figma.
- **Bilder in Linien übersetzen:** Fotos und Shader werden zu Schraffur, deutlich als Annäherung gekennzeichnet.
- **Eine SVG je Stift** und eigene **Vorlagen** für Papier, Stifte und Gerät.

### Verbessert
- **Weniger Leerfahrt:** Wege werden stärker verkürzt, doppelte Linien nur einmal gezeichnet und überflüssige Punkte entfernt, ohne dass sich das Bild sichtbar ändert.
- **Befehlszeile:** `plotart plot` kennt Papier, Rand, Testblätter, SVG-Dateien und SVG-Ausgabe.

### Behoben
- **Kleine Kreise und Bögen** waren in Plotter- und Laserdateien sichtbar eckig. Jetzt weichen sie höchstens 0,02 mm von der echten Rundung ab.
