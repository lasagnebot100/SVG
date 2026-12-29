// Three.js: Insel mit Wald
// Gelände aus überlagertem Simplex-Rauschen, Bäume nur dort, wo es flach und nicht zu hoch ist.
// „Nach plotart“ macht aus der Ansicht eine Zeichnung für Plotter und Druck, „3D-Modell“ eine Datei für Blender.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { SimplexNoise } from "three/addons/math/SimplexNoise.js";

const { width, height } = plotart.size(1400, 1100);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(width, height);
renderer.shadowMap.enabled = true;
document.body.appendChild(renderer.domElement);

const szene = new THREE.Scene();
szene.background = new THREE.Color("#e9e2d3");
const kamera = new THREE.PerspectiveCamera(32, width / height, 0.1, 100);
kamera.position.set(11, 9, 14);
const steuerung = new OrbitControls(kamera, renderer.domElement);
steuerung.target.set(0, 0.4, 0);
steuerung.autoRotate = true;

szene.add(new THREE.HemisphereLight("#fdfcff", "#a08a66", 1.8));
const sonne = new THREE.DirectionalLight("#ffe6bf", 3.2);
sonne.position.set(-7, 9, 4);
sonne.castShadow = true;
sonne.shadow.mapSize.set(2048, 2048);
Object.assign(sonne.shadow.camera, { left: -8, right: 8, top: 8, bottom: -8 });
szene.add(sonne);

const rauschen = new SimplexNoise(), rau = plotart.param("Rauheit", 0.5, 0.2, 0.7), berg = plotart.param("Berghöhe", 3, 0.5, 6);
function gelaende(x, z) {
  let h = 0, kraft = 1, f = 0.22;
  for (let i = 0; i < 5; i++) { h += kraft * rauschen.noise(x * f, z * f); kraft *= rau; f *= 2.05; }
  const d = Math.hypot(x, z) / 5.6;
  return Math.max(-0.4, berg * ((0.55 + 0.45 * h) * (1 - d * d) - 0.12));
}
const teile = plotart.param("Feinheit", 70, 20, 140);
const boden = new THREE.PlaneGeometry(12, 12, teile, teile).rotateX(-Math.PI / 2).toNonIndexed();
const ort = boden.attributes.position, farben = [];
for (let i = 0; i < ort.count; i++) {
  const x = ort.getX(i), z = ort.getZ(i), k = Math.min(1, 6.3 / Math.hypot(x, z));       // Ecken in den Kreis ziehen
  ort.setXYZ(i, x * k, gelaende(x * k, z * k), z * k);
}
const STUFEN = [[0.12, "#e8d5a3"], [1.1, "#7f9c5b"], [1.9, "#8b7a62"], [99, "#f7f5f0"]].map(([h, f]) => [h * berg / 3, new THREE.Color(f)]);
for (let i = 0; i < ort.count; i += 3) {
  const h = (ort.getY(i) + ort.getY(i + 1) + ort.getY(i + 2)) / 3, f = STUFEN.find(([bis]) => h < bis)[1];
  for (let k = 0; k < 3; k++) farben.push(f.r, f.g, f.b);
}
boden.setAttribute("color", new THREE.Float32BufferAttribute(farben, 3));
boden.computeVertexNormals();
const insel = new THREE.Mesh(boden, new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: 0.95 }));
insel.castShadow = insel.receiveShadow = true;
szene.add(insel);

const meer = new THREE.Mesh(new THREE.CylinderGeometry(6.4, 6.4, 0.5, 64), new THREE.MeshStandardMaterial({ color: plotart.param("Meer", "#5fa8b8"), roughness: 0.25 }));
meer.position.y = -0.25;
meer.receiveShadow = true;
szene.add(meer);

const orte = [];
for (let i = 0; i < 20000 && orte.length < plotart.param("Bäume", 260, 0, 1200); i++) {
  const x = Math.random() * 11 - 5.5, z = Math.random() * 11 - 5.5, h = gelaende(x, z);
  const steil = Math.hypot(gelaende(x + 0.1, z) - h, gelaende(x, z + 0.1) - h) * 10;
  if (h > 0.14 * berg / 3 && h < 1.15 * berg / 3 && steil < 1 && rauschen.noise(x * 0.6 + 40, z * 0.6) > -0.25) orte.push([x, h, z, 0.7 + Math.random() * 0.7]);
}
const baeume = new THREE.InstancedMesh(new THREE.ConeGeometry(0.11, 0.42, 6).translate(0, 0.21, 0), new THREE.MeshStandardMaterial({ flatShading: true, roughness: 1 }), orte.length);
const m = new THREE.Matrix4(), f = new THREE.Color();
orte.forEach(([x, h, z, s], i) => {
  baeume.setMatrixAt(i, m.makeScale(s, s, s).setPosition(x, h - 0.03, z));
  baeume.setColorAt(i, f.setHSL(0.33 - 0.06 * Math.random(), 0.32, 0.24 + 0.12 * Math.random()));
});
baeume.castShadow = true;
szene.add(baeume);

renderer.setAnimationLoop(() => {
  steuerung.autoRotateSpeed = plotart.param("Drehung", 0.6, -4, 4, 0.1);
  steuerung.update();
  renderer.render(szene, kamera);
});
