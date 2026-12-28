import { useFrame, useLoader } from "@react-three/fiber";
import { useMemo } from "react";
import { Box3, Vector3 } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

const SIZE = 6;

/** Zeigt den 3D-Export einer Skizze (.glb), mittig und auf einheitliche Größe gebracht. */
export default function Modell({ src, motion = 0.5 }) {
  const { scene } = useLoader(GLTFLoader, src);
  const { object, scale, offset, parts } = useMemo(() => {
    const object = scene.clone();
    const parts = [];
    object.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = o.receiveShadow = true;
      const center = new Box3().setFromObject(o).getCenter(new Vector3());
      parts.push({ mesh: o, phase: center.x * 0.6 + center.z * 0.6 });
    });
    const box = new Box3().setFromObject(object);
    const size = box.getSize(new Vector3());
    return { object, parts, offset: box.getCenter(new Vector3()).negate(), scale: SIZE / Math.max(size.x, size.y, size.z, 1e-6) };
  }, [scene]);

  // Eine leichte Welle läuft durch die Teile; hier ist der Platz für eigene Bewegungen
  useFrame(({ clock }) => {
    const t = clock.elapsedTime;
    for (const { mesh, phase } of parts) mesh.position.y = Math.sin(t * 1.4 + phase) * 0.18 * motion;
  });

  return <group scale={scale}><primitive object={object} position={offset} /></group>;
}
