import { useFrame } from "@react-three/fiber";
import { useEffect, useLayoutEffect, useMemo, useRef } from "react";
import { Color, Object3D } from "three";
import { createNoise } from "./zufall.js";

const SIZE = 6;                                            // Kantenlänge des Feldes
const COLORS = ["#1d3f8f", "#2f7fd0", "#8fd0ea", "#f4f1e4", "#f2a541"].map((c) => new Color(c));
const dummy = new Object3D();
const color = new Color();

/** Generative Vorlage: ein Raster aus Säulen, deren Höhe aus Noise kommt. Gleicher Seed, gleiches Bild. */
export default function Saeulenfeld({ seed = 1, count = 22, motion = 0.5 }) {
  const mesh = useRef(null);
  const time = useRef(0);
  const noise = useMemo(() => createNoise(seed), [seed]);

  // Alle Säulen sind ein einziges InstancedMesh: eine Zeichenanweisung, auch bei Tausenden Säulen
  function place(t) {
    const cell = SIZE / count;
    for (let i = 0; i < count * count; i++) {
      const x = (i % count) * cell, z = Math.floor(i / count) * cell;
      const n = noise(x * 0.7 + t * 0.35, z * 0.7 + t * 0.2);       // 0 … 1
      const h = 0.08 + 3 * n * n;
      dummy.position.set(x - SIZE / 2 + cell / 2, h / 2 - 1, z - SIZE / 2 + cell / 2);
      dummy.scale.set(cell * 0.82, h, cell * 0.82);
      dummy.updateMatrix();
      mesh.current.setMatrixAt(i, dummy.matrix);
      const c = Math.min(0.999, Math.max(0, n * 1.6 - 0.35)) * (COLORS.length - 1), k = Math.floor(c);
      mesh.current.setColorAt(i, color.lerpColors(COLORS[k], COLORS[k + 1], c - k));
    }
    mesh.current.instanceMatrix.needsUpdate = true;
    mesh.current.instanceColor.needsUpdate = true;
  }

  useLayoutEffect(() => { time.current = 0; }, [noise]);
  useLayoutEffect(() => place(time.current));
  useEffect(() => { mesh.current.frustumCulled = false; }, []);
  useFrame((_, delta) => {
    if (!motion) return;
    time.current += Math.min(delta, 0.1) * motion;
    place(time.current);
  });

  return (
    <instancedMesh ref={mesh} args={[null, null, count * count]} castShadow receiveShadow>
      <boxGeometry />
      <meshStandardMaterial roughness={0.65} />
    </instancedMesh>
  );
}
