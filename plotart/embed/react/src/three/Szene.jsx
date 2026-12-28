import { Canvas, extend, useFrame, useThree } from "@react-three/fiber";
import { Suspense, useRef } from "react";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import Modell from "./Modell.jsx";
import Saeulenfeld from "./Saeulenfeld.jsx";

extend({ OrbitControls });

/** Kamera, Licht und Steuerung. Eigene 3D-Komponenten kommen neben <Saeulenfeld /> hinein. */
export default function Szene({ view, model, seed, count, motion }) {
  const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const speed = still ? 0 : motion;
  // Das Modell enthält schon die Drehung aus der Skizze, deshalb von vorne; das Feld liegt flach, deshalb von schräg oben
  const position = view === "modell" ? [0, 0, 11] : [6, 5, 8];
  return (
    <Canvas key={view} shadows="percentage" dpr={[1, 2]} camera={{ position, fov: 40 }}>
      <color attach="background" args={["#0f1524"]} />
      <hemisphereLight args={["#dfe8ff", "#1b2033", 1.2]} />
      <directionalLight position={[6, 9, 4]} intensity={2.6} castShadow shadow-mapSize={[2048, 2048]} shadow-normalBias={0.04} />
      <Suspense fallback={null}>
        {view === "modell" && model
          ? <Modell src={model} motion={speed} />
          : <Saeulenfeld key={count} seed={seed} count={count} motion={speed} />}
      </Suspense>
      <Steuerung />
    </Canvas>
  );
}

function Steuerung() {
  const ref = useRef(null);
  const camera = useThree((s) => s.camera);
  const canvas = useThree((s) => s.gl.domElement);
  useFrame(() => ref.current?.update());
  return <orbitControls ref={ref} args={[camera, canvas]} enableDamping enablePan={false} minDistance={3} maxDistance={24} />;
}
