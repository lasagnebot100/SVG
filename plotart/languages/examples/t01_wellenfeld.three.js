// Three.js: Wellenfeld aus tausend Säulen
// Ein InstancedMesh zeichnet alle Säulen auf einmal. Mit der Maus drehen, mit dem Rad zoomen.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";

const { width, height } = plotart.size(1200, 1200);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(width, height);
renderer.shadowMap.enabled = true;
document.body.appendChild(renderer.domElement);

const szene = new THREE.Scene();
szene.background = new THREE.Color(plotart.param("Hintergrund", "#f1ece2"));
const kamera = new THREE.OrthographicCamera(-11, 11, 11, -11, -50, 100);
kamera.position.set(10, 11, 10);
const steuerung = new OrbitControls(kamera, renderer.domElement);

szene.add(new THREE.HemisphereLight("#ffffff", "#c9b79c", 2));
const sonne = new THREE.DirectionalLight("#fff1dc", 3);
sonne.position.set(-6, 12, 5);
sonne.castShadow = true;
sonne.shadow.mapSize.set(2048, 2048);
Object.assign(sonne.shadow.camera, { left: -14, right: 14, top: 14, bottom: -14 });
szene.add(sonne);

const n = plotart.param("Säulen pro Seite", 32, 8, 60);
const saeulen = new THREE.InstancedMesh(new RoundedBoxGeometry(1, 1, 1, 2, 0.08), new THREE.MeshStandardMaterial({ roughness: 0.7 }), n * n);
saeulen.castShadow = saeulen.receiveShadow = true;
szene.add(saeulen);

const farben = [plotart.param("Tief", "#1d3557"), plotart.param("Mitte", "#e07a5f"), plotart.param("Hoch", "#f6e7cb")].map((f) => new THREE.Color(f));
const quellen = Array.from({ length: 3 }, () => [Math.random() * n, Math.random() * n, 0.35 + Math.random() * 0.4]);
const m = new THREE.Matrix4(), farbe = new THREE.Color(), kante = 14 / n;

renderer.setAnimationLoop((ms) => {
  const t = (ms / 1000) * plotart.param("Tempo", 1, 0, 4), hub = plotart.param("Wellenhöhe", 1, 0, 2.5);
  for (let i = 0; i < n * n; i++) {
    const x = i % n, z = Math.floor(i / n);
    let w = 0;
    for (const [qx, qz, f] of quellen) w += Math.sin(Math.hypot(x - qx, z - qz) * f - t * 2) / 3;
    const h = 2 + 2 * hub * w;
    m.makeScale(kante * 0.92, Math.max(0.05, h), kante * 0.92).setPosition((x - n / 2 + 0.5) * kante, h / 2 - 2, (z - n / 2 + 0.5) * kante);
    saeulen.setMatrixAt(i, m);
    const k = THREE.MathUtils.clamp(w + 0.5, 0, 1) * 2;
    saeulen.setColorAt(i, farbe.lerpColors(farben[Math.min(1, Math.floor(k))], farben[Math.min(1, Math.floor(k)) + 1], k - Math.min(1, Math.floor(k))));
  }
  saeulen.instanceMatrix.needsUpdate = saeulen.instanceColor.needsUpdate = true;
  steuerung.update();
  renderer.render(szene, kamera);
});
