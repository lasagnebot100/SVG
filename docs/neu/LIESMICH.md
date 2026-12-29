# Neuerungen für die nächste Version

Jede Änderung, die man im Programm bemerkt, bekommt hier eine Zeile, am besten in einer eigenen Datei je Thema (`docs/neu/thema.md`):

```markdown
### Neu
- **Name der Funktion:** was man damit machen kann, in einem verständlichen Satz.

### Verbessert
- **Bereich:** was jetzt besser geht.

### Behoben
- **Bereich:** was wieder funktioniert.
```

Nur diese drei Überschriften, nur die nötigen. `python tools/release.py 2.1.0 "Titel"` sammelt alles, schreibt `plotart/CHANGELOG.md` und die Versionsnummer und leert den Ordner.
