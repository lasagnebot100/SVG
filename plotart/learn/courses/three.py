"""Kurs: Three.js."""
from ..model import Course

COURSE = Course("three", "Three.js: Räume bauen", "three", 3, "Szene, Kamera, Licht und Körper: 3D mit der verbreitetsten Bibliothek im Web.",
                goal="Du baust bewegte 3D-Szenen, die du im Studio plotten, drucken oder weitergeben kannst.", order=70)

HEAD = '''
import * as THREE from "three";

const { width, height } = plotart.size(900, 900);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(width, height);
document.body.appendChild(renderer.domElement);

const szene = new THREE.Scene();
szene.background = new THREE.Color("#f1ece2");
const kamera = new THREE.PerspectiveCamera(45, width / height, 0.1, 100);
kamera.position.set(4, 3, 6);
kamera.lookAt(0, 0, 0);
'''.lstrip()
LIGHT = '''
szene.add(new THREE.HemisphereLight("#ffffff", "#b8a88a", 2));
const sonne = new THREE.DirectionalLight("#ffffff", 3);
sonne.position.set(3, 6, 4);
szene.add(sonne);
'''
END = '''
renderer.setAnimationLoop(() => {
  renderer.render(szene, kamera);
});
'''

COURSE.lesson("szene", "Szene, Kamera, Licht", "Mesh, Geometry, Material", """
Drei Dinge braucht jedes 3D-Bild: eine **Szene** mit allem, was es gibt, eine **Kamera**, die hinschaut, und einen **Renderer**, der das Bild rechnet.
Ein Körper heißt `Mesh`. Er besteht aus Form (`Geometry`) und Oberfläche (`Material`):
```
const kugel = new THREE.Mesh(
  new THREE.SphereGeometry(1, 48, 24),
  new THREE.MeshStandardMaterial({ color: "#e63946" }));
szene.add(kugel);
```
`MeshStandardMaterial` braucht Licht, sonst bleibt es schwarz.
""", HEAD + '''
const wuerfel = new THREE.Mesh(new THREE.BoxGeometry(2, 2, 2), new THREE.MeshBasicMaterial({ color: "#1f5fbf" }));
szene.add(wuerfel);
''' + END, "Gib dem Würfel ein Material, das Licht braucht, stell eine Lampe auf und leg eine Kugel daneben.",
"MeshStandardMaterial statt MeshBasicMaterial, dazu szene.add(new THREE.HemisphereLight(\"#ffffff\", \"#b8a88a\", 3)); Mit kugel.position.x = 2.5 rückt die Kugel zur Seite.", HEAD + LIGHT + '''
const wuerfel = new THREE.Mesh(new THREE.BoxGeometry(2, 2, 2), new THREE.MeshStandardMaterial({ color: "#1f5fbf" }));
szene.add(wuerfel);
const kugel = new THREE.Mesh(new THREE.SphereGeometry(0.8, 48, 24), new THREE.MeshStandardMaterial({ color: "#e63946" }));
kugel.position.set(2.2, 0, 1);
szene.add(kugel);
''' + END, [("Ein Material, das Licht braucht", lambda k: k.code(r"Mesh(Standard|Lambert|Phong|Physical|Toon)Material")), ("Ein Licht", lambda k: k.code(r"new\s+THREE\.\w*Light\b")),
           ("Zwei Körper", lambda k: k.count(r"new\s+THREE\.Mesh\s*\(") >= 2), ("Die Szene läuft", lambda k: k.ran("frame") >= 1)])

COURSE.lesson("bewegung", "Gruppen und Bewegung", "Group, setAnimationLoop", """
`setAnimationLoop` ruft deine Funktion für jedes Bild auf und gibt die Millisekunden mit.
In einer `Group` fasst du Körper zusammen. Drehst du die Gruppe, dreht sich alles mit, wie Planeten um eine Sonne:
```
const bahn = new THREE.Group();
bahn.add(planet);
szene.add(bahn);
bahn.rotation.y = ms / 1000;
```
""", HEAD + LIGHT + '''
const mitte = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), new THREE.MeshStandardMaterial({ color: "#f2a541" }));
szene.add(mitte);
''' + END, "Lass mindestens drei Planeten auf verschiedenen Bahnen kreisen.",
"In einer Schleife je eine Group mit einem Mesh bei position.x = 1.8 + i * 0.8 anlegen und in eine Liste legen. Im Loop: bahnen.forEach((b, i) => b.rotation.y = ms / 1000 / (i + 1));", HEAD + LIGHT + '''
const mitte = new THREE.Mesh(new THREE.SphereGeometry(0.8, 48, 24), new THREE.MeshStandardMaterial({ color: "#f2a541" }));
szene.add(mitte);
const bahnen = [];
["#1f5fbf", "#e63946", "#2a9d8f", "#6a4c93"].forEach((farbe, i) => {
  const planet = new THREE.Mesh(new THREE.SphereGeometry(0.22 + i * 0.05, 32, 16), new THREE.MeshStandardMaterial({ color: farbe }));
  planet.position.x = 1.4 + i * 0.6;
  const bahn = new THREE.Group();
  bahn.add(planet);
  bahn.rotation.y = i * 2;
  szene.add(bahn);
  bahnen.push(bahn);
});

renderer.setAnimationLoop((ms) => {
  bahnen.forEach((b, i) => { b.rotation.y = i * 2 + ms / 1000 / (i + 1); });
  renderer.render(szene, kamera);
});
''', [("Eine Gruppe", lambda k: k.code(r"new\s+THREE\.Group")), ("Etwas dreht sich mit der Zeit", lambda k: k.code(r"rotation\.[xyz]\s*(=|\+=)|rotate[XYZ]\(")),
      ("Mindestens drei Bahnen", lambda k: k.loops() or k.count(r"new\s+THREE\.Group") >= 3), ("Die Szene läuft", lambda k: k.ran("frame") >= 1)])

COURSE.lesson("gelaende", "Eigene Oberflächen", "BufferGeometry, position", """
Jede Form besteht aus Punkten, und jeden darfst du verschieben. Aus einer fein unterteilten Ebene wird eine Landschaft:
```
const punkte = form.attributes.position;
for (let i = 0; i < punkte.count; i++) {
  punkte.setZ(i, Math.sin(punkte.getX(i)) * 0.4);
}
form.computeVertexNormals();
```
`computeVertexNormals()` rechnet das Licht auf der neuen Oberfläche aus. Mit `flatShading: true` bleiben die Dreiecke sichtbar.
""", HEAD + LIGHT + '''
const form = new THREE.PlaneGeometry(7, 7, 60, 60);
const boden = new THREE.Mesh(form, new THREE.MeshStandardMaterial({ color: "#7fa37a", flatShading: true }));
boden.rotation.x = -Math.PI / 2;
szene.add(boden);
''' + END, "Falte die Ebene zu einem Gelände mit Hügeln und mach die Höhe mit einem Regler einstellbar.",
"const hoehe = plotart.param(\"Höhe\", 0.6, 0, 2); In der Schleife punkte.setZ(i, hoehe * (Math.sin(x * 1.7) * Math.cos(y * 1.3) + …));", HEAD + LIGHT + '''
const hoehe = plotart.param("Höhe", 0.5, 0, 2);
const form = new THREE.PlaneGeometry(7, 7, 60, 60);
const punkte = form.attributes.position;
for (let i = 0; i < punkte.count; i++) {
  const x = punkte.getX(i), y = punkte.getY(i);
  punkte.setZ(i, hoehe * (Math.sin(x * 1.7) * Math.cos(y * 1.3) + 0.4 * Math.sin(x * 4.1 + y * 3.3)));
}
form.computeVertexNormals();
const boden = new THREE.Mesh(form, new THREE.MeshStandardMaterial({ color: "#7fa37a", flatShading: true }));
boden.rotation.x = -Math.PI / 2;
szene.add(boden);
''' + END, [("Punkte werden verschoben", lambda k: k.code(r"\.set(X|Y|Z|XYZ)\(|\.array\[")), ("Die Normalen stimmen wieder", lambda k: k.code(r"computeVertexNormals\(")), ("Ein Regler", lambda k: k.params() >= 1), ("Die Szene läuft", lambda k: k.ran("frame") >= 1)])
