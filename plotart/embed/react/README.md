# plotart-Werk in React

Ein startfertiges Projekt mit zwei Teilen:

- **`<PlotartWerk>`**: das Werk aus deiner Skizze, gesteuert mit Reglern aus React
- **React Three Fiber**: eine generative 3D-Szene (`src/three/Saeulenfeld.jsx`) und, falls die Skizze 3D-Formen enthält, ihr 3D-Modell

## Starten

Nötig ist [Node.js](https://nodejs.org) ab Version 22.12. In diesem Ordner, Zeile für Zeile:

```
npm install
```

```
npm run dev
```

Dann die angezeigte Adresse öffnen, meist http://localhost:5173. Python wird im Browser geladen, dafür braucht es Internet.

## Wo ist was?

| Datei | Zweck |
|---|---|
| `src/App.jsx` | die Seite mit beiden Teilen |
| `src/PlotartWerk.jsx` | die Komponente, einzeln in andere Projekte kopierbar (`PlotartWerk.d.ts` für TypeScript) |
| `src/Regler.jsx` | Bedienelemente für die Regler der Skizze |
| `src/werk.json` | Titel, Seitenverhältnis und Start-Seed |
| `src/three/Szene.jsx` | Kamera, Licht, Steuerung |
| `src/three/Saeulenfeld.jsx` | generative Vorlage zum Umbauen |
| `src/three/Modell.jsx` | zeigt `public/modell.glb` |
| `public/werk.html` | das Werk selbst, erzeugt mit plotart |

## Ein anderes Werk zeigen

`plotart sketch meine_skizze.py --embed` ausführen und `werk.html` nach `public/` kopieren. Titel und Seitenverhältnis stehen in `src/werk.json`.

## Veröffentlichen

`npm run build` schreibt die fertige Website nach `dist/`. Der Inhalt dieses Ordners kann auf jeden Webspace.
