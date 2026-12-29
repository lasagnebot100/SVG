// TypeScript: Turm aus Scheiben (Three.js)
// Der Import von "three" macht aus der TypeScript-Skizze eine 3D-Skizze. Auch hier sind alle Typen geprüft.
// „Nach plotart“ übernimmt die Ansicht als Zeichnung, zum Beispiel für den Plotter.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

type Umriss = (winkel: number, hoehe: number) => number;

const { width, height } = plotart.size(1000, 1400);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(width, height);
document.body.appendChild(renderer.domElement);

const szene = new THREE.Scene();
szene.background = new THREE.Color("#efe9df");
const kamera = new THREE.PerspectiveCamera(28, width / height, 0.1, 100);
kamera.position.set(9, 8, 15);
const steuerung = new OrbitControls(kamera, renderer.domElement);
steuerung.target.set(0, 3.5, 0);
szene.add(new THREE.HemisphereLight("#ffffff", "#8d7f6c", 2.2));
const sonne = new THREE.DirectionalLight("#fff3df", 2.4);
sonne.position.set(6, 9, 2);
szene.add(sonne);

/** Scheibe mit freiem Umriss, flach nach oben gezogen */
function scheibe(umriss: Umriss, lage: number, dicke: number): THREE.ExtrudeGeometry {
  const punkte: THREE.Vector2[] = [];
  for (let i = 0; i < 90; i++) {
    const a = (i / 90) * Math.PI * 2, r = umriss(a, lage);
    punkte.push(new THREE.Vector2(r * Math.cos(a), r * Math.sin(a)));
  }
  return new THREE.ExtrudeGeometry(new THREE.Shape(punkte), { depth: dicke, bevelEnabled: false }).rotateX(-Math.PI / 2);
}

const zacken: number = plotart.param("Zacken", 5, 2, 12);
const tiefe: number = plotart.param("Tiefe", 0.32, 0, 0.8);
const anzahl: number = plotart.param("Scheiben", 46, 8, 120);
const phase = Math.random() * 6;
const form: Umriss = (a, h) => (1.5 + 0.7 * Math.sin(h * 5 + phase)) * (1 + tiefe * Math.cos(zacken * a) * Math.sin(h * Math.PI));

const unten = new THREE.Color(plotart.param("Farbe unten", "#234e70")), oben = new THREE.Color(plotart.param("Farbe oben", "#f2a65a"));
const turm = new THREE.Group();
for (let i = 0; i < anzahl; i++) {
  const h = i / anzahl;
  const teil = new THREE.Mesh(scheibe(form, h, 4.5 / anzahl), new THREE.MeshStandardMaterial({ color: unten.clone().lerp(oben, h), roughness: 0.8 }));
  teil.position.y = h * 7;
  teil.rotation.y = h * plotart.param("Drehung", 1.6, 0, 6, 0.1);
  turm.add(teil);
}
szene.add(turm);

renderer.setAnimationLoop(() => {
  turm.rotation.y += 0.004 * plotart.param("Tempo", 1, 0, 5);
  steuerung.update();
  renderer.render(szene, kamera);
});
