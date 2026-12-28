import { lazy, Suspense, useRef, useState } from "react";
import PlotartWerk from "./PlotartWerk.jsx";
import Regler from "./Regler.jsx";
import werk from "./werk.json";

// three.js ist groß: erst laden, wenn die Seite steht
const Szene = lazy(() => import("./three/Szene.jsx"));

const randomSeed = () => 1 + Math.floor(Math.random() * 999999);

export default function App() {
  return (
    <main>
      <Einbettung />
      <Raum />
    </main>
  );
}

/** Teil 1: das Werk aus Python, gesteuert mit Reglern aus React. */
function Einbettung() {
  const ref = useRef(null);
  const [seed, setSeed] = useState(werk.seed);
  const [params, setParams] = useState({});
  const [controls, setControls] = useState([]);
  const [error, setError] = useState("");

  async function save() {
    const url = await ref.current.toImage();
    if (url) Object.assign(document.createElement("a"), { href: url, download: `werk_${seed}.png` }).click();
  }

  return (
    <section>
      <div className="bild">
        <PlotartWerk ref={ref} src={import.meta.env.BASE_URL + werk.src} title={werk.title} ratio={werk.ratio}
                     seed={seed} params={params}
                     onReady={(info) => { setControls(info.controls); setParams(info.params); }}
                     onChange={() => setError("")} onError={(e) => setError(e.message)} />
      </div>
      <div className="text">
        <h1>{werk.title}</h1>
        <p>Python zeichnet im Browser, die Regler kommen aus React.</p>
        <div className="knoepfe">
          <button onClick={() => setSeed(randomSeed())}>Neue Variante</button>
          <button className="leise" onClick={save}>PNG speichern</button>
        </div>
        <p className="klein">Seed {seed}</p>
        {error && <p role="alert">{error}</p>}
        {controls.map((c) => (
          <Regler key={c.name} control={c} value={params[c.name] ?? c.default}
                  onChange={(value) => setParams((p) => ({ ...p, [c.name]: value }))} />
        ))}
      </div>
    </section>
  );
}

/** Teil 2: eine generative 3D-Szene mit React Three Fiber. */
function Raum() {
  const [seed, setSeed] = useState(7);
  const [count, setCount] = useState(22);
  const [motion, setMotion] = useState(0.5);
  const [view, setView] = useState(werk.model ? "modell" : "feld");

  return (
    <section>
      <div className="bild raum">
        <Suspense fallback={<p className="klein">3D wird geladen …</p>}>
          <Szene view={view} model={werk.model && import.meta.env.BASE_URL + werk.model} seed={seed} count={count} motion={motion} />
        </Suspense>
      </div>
      <div className="text">
        <h2>Im Raum</h2>
        <p>Mit der Maus oder dem Finger drehen, mit dem Mausrad zoomen.</p>
        {werk.model && (
          <div className="knoepfe" role="group" aria-label="Ansicht">
            <button className={view === "modell" ? "" : "leise"} aria-pressed={view === "modell"} onClick={() => setView("modell")}>Dein 3D-Modell</button>
            <button className={view === "feld" ? "" : "leise"} aria-pressed={view === "feld"} onClick={() => setView("feld")}>Säulenfeld</button>
          </div>
        )}
        {view === "feld" && <>
          <div className="knoepfe"><button className="leise" onClick={() => setSeed(randomSeed())}>Neue Variante</button></div>
          <Regler control={{ label: "Säulen je Seite", kind: "int", min: 6, max: 60, step: 1 }} value={count} onChange={setCount} />
        </>}
        <Regler control={{ label: "Bewegung", kind: "float", min: 0, max: 1, step: 0.01 }} value={motion} onChange={setMotion} />
      </div>
    </section>
  );
}
