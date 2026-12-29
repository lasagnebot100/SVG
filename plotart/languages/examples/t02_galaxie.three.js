// Three.js: Spiralgalaxie aus Sternenstaub
// Jeder Punkt kreist mit eigenem Tempo um die Mitte, das rechnet ein kleiner Shader auf der Grafikkarte.
// UnrealBloomPass legt das Leuchten darüber. Jeder Seed ergibt eine andere Galaxie.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";

const { width, height } = plotart.size(1400, 1000);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(width, height);
document.body.appendChild(renderer.domElement);

const szene = new THREE.Scene();
szene.background = new THREE.Color("#05060d");
const kamera = new THREE.PerspectiveCamera(45, width / height, 0.1, 200);
kamera.position.set(0, 5.5, 10);
const steuerung = new OrbitControls(kamera, renderer.domElement);
steuerung.enableDamping = true;

const anzahl = plotart.param("Sterne", 90000, 5000, 300000, 1000), arme = plotart.param("Arme", 4, 2, 9);
const windung = plotart.param("Windung", 1.1, 0, 3), streuung = plotart.param("Streuung", 0.35, 0.05, 1);
const kern = new THREE.Color(plotart.param("Kern", "#ffb27a")), rand = new THREE.Color(plotart.param("Rand", "#4a6cff"));
const ort = new Float32Array(anzahl * 3), farbe = new Float32Array(anzahl * 3), groesse = new Float32Array(anzahl);
const glocke = () => (Math.random() + Math.random() + Math.random() - 1.5) / 1.5;
for (let i = 0; i < anzahl; i++) {
  const r = 7 * Math.random() ** 1.6 + 0.05, arm = ((i % arme) / arme) * Math.PI * 2;
  const winkel = arm + r * windung + glocke() * streuung * (2.2 / (0.6 + r * 0.35));
  ort.set([r, winkel, glocke() * 0.9 * Math.exp(-r * 0.55) + glocke() * 0.07], 3 * i);          // Radius, Winkel, Höhe
  const c = kern.clone().lerp(rand, Math.min(1, r / 5.5)).multiplyScalar(0.35 + 0.65 * Math.random());
  if (Math.random() < 0.02) c.set("#ff5d8f");                                                     // Gasnebel
  c.toArray(farbe, 3 * i);
  groesse[i] = Math.random() < 0.004 ? 5 : 1 + Math.random() * 1.4;
}
const wolke = new THREE.BufferGeometry();
wolke.setAttribute("position", new THREE.BufferAttribute(ort, 3));
wolke.setAttribute("color", new THREE.BufferAttribute(farbe, 3));
wolke.setAttribute("groesse", new THREE.BufferAttribute(groesse, 1));
const material = new THREE.ShaderMaterial({
  uniforms: { zeit: { value: 0 } }, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  vertexShader: `
    uniform float zeit; attribute float groesse; varying vec3 vFarbe;
    void main() {
      float a = position.y + zeit / (0.8 + position.x);
      vec4 p = modelViewMatrix * vec4(position.x * cos(a), position.z, position.x * sin(a), 1.0);
      vFarbe = color; gl_Position = projectionMatrix * p; gl_PointSize = groesse * 16.0 / -p.z;
    }`,
  fragmentShader: `
    varying vec3 vFarbe;
    void main() { float d = length(gl_PointCoord - 0.5); if (d > 0.5) discard; gl_FragColor = vec4(vFarbe, pow(1.0 - 2.0 * d, 1.5) * 0.7); }`,
});
const sterne = new THREE.Points(wolke, material);
sterne.frustumCulled = false;
sterne.rotation.z = 0.25;
szene.add(sterne);

const bild = new EffectComposer(renderer);
bild.addPass(new RenderPass(szene, kamera));
const leuchten = new UnrealBloomPass(new THREE.Vector2(width, height), 0.6, 0.6, 0.1);
bild.addPass(leuchten);
bild.addPass(new OutputPass());

renderer.setAnimationLoop((ms) => {
  material.uniforms.zeit.value = (ms / 1000) * plotart.param("Tempo", 0.4, 0, 3);
  leuchten.strength = plotart.param("Leuchten", 0.45, 0, 2);
  steuerung.update();
  bild.render();
});
