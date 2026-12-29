// Three.js: Glänzende Bänder
// Röhren folgen einem Rauschfeld und liegen dicht nebeneinander. Das Licht kommt aus einem gedachten Studio (RoomEnvironment).
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { SimplexNoise } from "three/addons/math/SimplexNoise.js";

const { width, height } = plotart.size(1200, 1500);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(width, height);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
document.body.appendChild(renderer.domElement);

const szene = new THREE.Scene();
szene.background = new THREE.Color(plotart.param("Hintergrund", "#ece5da"));
szene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
const kamera = new THREE.PerspectiveCamera(30, width / height, 0.1, 100);
kamera.position.set(0, 0, 17);
const steuerung = new OrbitControls(kamera, renderer.domElement);

const rauschen = new SimplexNoise(), anzahl = plotart.param("Bänder", 34, 4, 80), schwung = plotart.param("Schwung", 1.5, 0, 3);
const von = new THREE.Color(plotart.param("Farbe 1", "#d1495b")), ueber = new THREE.Color(plotart.param("Farbe 2", "#edae49")), nach = new THREE.Color(plotart.param("Farbe 3", "#00798c"));
const baender = new THREE.Group();
for (let i = 0; i < anzahl; i++) {
  const u = i / Math.max(1, anzahl - 1), punkte = [];
  for (let j = 0; j <= 40; j++) {
    const v = j / 40;
    punkte.push(new THREE.Vector3(
      (u - 0.5) * 4.2 + schwung * rauschen.noise(u * 0.9, v * 1.6),
      (v - 0.5) * 6.4 + 0.25 * rauschen.noise(u * 2, v + 20),
      schwung * 1.1 * rauschen.noise(u * 1.3 + 9, v * 1.9)));
  }
  const farbe = u < 0.5 ? von.clone().lerp(ueber, u * 2) : ueber.clone().lerp(nach, u * 2 - 1);
  const kurve = new THREE.CatmullRomCurve3(punkte), dicke = (4.2 / anzahl) * 0.48;
  const material = new THREE.MeshPhysicalMaterial({ color: farbe, roughness: plotart.param("Rauheit", 0.25, 0, 1), clearcoat: 1, clearcoatRoughness: 0.1 });
  baender.add(new THREE.Mesh(new THREE.TubeGeometry(kurve, 160, dicke, 14), material));
  for (const ende of [punkte[0], punkte.at(-1)]) {
    const kugel = new THREE.Mesh(new THREE.SphereGeometry(dicke, 16, 12), material);
    kugel.position.copy(ende);
    baender.add(kugel);
  }
}
szene.add(baender);

renderer.setAnimationLoop((ms) => {
  baender.rotation.y = 0.5 * Math.sin((ms / 3000) * plotart.param("Tempo", 1, 0, 4));
  steuerung.update();
  renderer.render(szene, kamera);
});
