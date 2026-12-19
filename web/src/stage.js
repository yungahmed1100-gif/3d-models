// Renderer, light, sky and model. No UI here.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { ffl, FIRST } from './data.js';

const { lerp } = THREE.MathUtils;
/** phone layouts, upright and on their side; same sizes as in style.css */
export const isNarrow = (el) => el.clientWidth <= 760, isPhone = (el) => isNarrow(el) || el.clientHeight <= 480;
const OPEN = 140;                                   // clip height that leaves the building whole

const skyMaterial = (top, horizon, ground, sun) => new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false,
  uniforms: { a: { value: new THREE.Color(top) }, b: { value: new THREE.Color(horizon) }, c: { value: new THREE.Color(ground) }, s: { value: sun }, d: { value: new THREE.Vector3(-.45, .55, .70).normalize() } },
  vertexShader: 'varying vec3 p; void main(){ p = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
  fragmentShader: `varying vec3 p; uniform vec3 a,b,c,d; uniform float s;
    void main(){ vec3 n = normalize(p); float h = n.y;
      vec3 col = h > 0. ? mix(b,a,pow(h,.55)) : mix(b,c,smoothstep(0.,.12,-h));
      float cloud = sin(n.x*7.+h*9.)*sin(n.z*6.-h*13.)*.5+.5; col *= 1. + .22*s*cloud*smoothstep(.02,.3,h);
      col += s*vec3(1.,.9,.75)*pow(max(dot(n,d),0.),60.)*5.; gl_FragColor = vec4(col,1.); }`,
});

export class Stage {
  /** orbit: free-look controls; alpha: let the page background show through */
  constructor(canvas, { orbit = true, alpha = true, shadow = 4096 } = {}) {
    this.canvas = canvas;
    const r = this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha, powerPreference: 'high-performance' });
    r.setPixelRatio(Math.min(devicePixelRatio, 2));
    r.toneMapping = THREE.AgXToneMapping; r.localClippingEnabled = true;
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.shadowMap.autoUpdate = false;
    this.scene = new THREE.Scene(); this.camera = new THREE.PerspectiveCamera(35, 1, 1, 900);
    this.plane = new THREE.Plane(new THREE.Vector3(0, -1, 0), OPEN);
    this.cut = this.cutGoal = OPEN; this.night = this.nightGoal = 0; this.floors = []; this.mats = {}; this.dirty = true;
    this.aside = [0, 0]; this.asideGoal = [0, 0];      // phones: how far the picture is moved left and up, in pixels, to clear the panels

    const c = this.controls = new OrbitControls(this.camera, orbit ? canvas : null);
    Object.assign(c, { enableDamping: true, dampingFactor: .07, minDistance: 14, maxDistance: 640, maxPolarAngle: Math.PI * .497, zoomToCursor: false, rotateSpeed: .7 });
    c.addEventListener('change', () => { this.dirty = true; });
    c.addEventListener('start', () => { this.flight = null; c.autoRotate = false; });

    const s = this.sun = new THREE.DirectionalLight(0xffffff, 3); s.position.set(-85, 120, 125); s.castShadow = true;
    s.shadow.mapSize.set(shadow, shadow); s.shadow.bias = -.0004; s.shadow.normalBias = .12;
    Object.assign(s.shadow.camera, { left: -75, right: 75, top: 100, bottom: -75, near: 10, far: 360 });
    s.target.position.set(0, 45, 0); this.scene.add(s, s.target);
    this.lamps = [[0, 3.6, 18, 130, 30], [0, 3.6, -18, 130, 30], [-20, 5, 19, 130, 26], [20, 5, 19, 130, 26], [0, 124, 0, 700, 34]].map(([x, y, z, power, reach]) => {
      const l = new THREE.PointLight('#ffc58a', 0, reach, 1.8); l.position.set(x, y, z); l.userData.power = power; this.scene.add(l); return l;
    });
    this.env = [this.bakeSky('#4f86bd', '#dfe8ee', '#8d9088', 1), this.bakeSky('#0b1120', '#3a4358', '#15171b', 0)];
    this.scene.environment = this.env[0];
  }

  bakeSky(...colors) {
    const pm = new THREE.PMREMGenerator(this.renderer), s = new THREE.Scene();
    const ball = new THREE.Mesh(new THREE.SphereGeometry(50, 48, 32), skyMaterial(...colors)); s.add(ball);
    const t = pm.fromScene(s, 0, .1, 100).texture; ball.geometry.dispose(); ball.material.dispose(); pm.dispose(); return t;
  }

  async load(url, onProgress) {
    const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url, (e) => onProgress(e.total ? e.loaded / e.total : 0));
    const root = this.model = gltf.scene; root.updateMatrixWorld(true);
    const aniso = this.renderer.capabilities.getMaxAnisotropy(), groups = new Map(), drop = [];
    root.traverse((o) => {
      if (!o.isMesh) return;
      const m = o.material; this.mats[m.name] = m;
      m.clippingPlanes = [this.plane]; m.clipShadows = true;
      for (const k of ['map', 'emissiveMap']) if (m[k]) m[k].anisotropy = aniso;
      o.castShadow = m.name !== 'balustrade'; o.receiveShadow = true;
      if (m.name === 'balustrade') m.depthWrite = false;
      const level = this.levelOf(o); if (level === null) return;
      const key = o.geometry.uuid + m.uuid; if (!groups.has(key)) groups.set(key, { o, at: [] });
      groups.get(key).at.push({ level, matrix: o.matrixWorld.clone() }); drop.push(o);
    });
    drop.forEach((o) => o.removeFromParent());       // repeated floors become instances
    for (const { o, at } of groups.values()) {
      at.sort((a, b) => a.level - b.level);
      const inst = new THREE.InstancedMesh(o.geometry, o.material, at.length);
      at.forEach((a, i) => inst.setMatrixAt(i, a.matrix)); inst.computeBoundingSphere();
      inst.castShadow = o.castShadow; inst.receiveShadow = true; inst.userData.levels = at.map((a) => a.level); inst.userData.base = at.map((a) => a.matrix);
      this.scene.add(inst); this.floors.push(inst);
    }
    this.scene.add(root);
    for (const n of ['glass', 'screen', 'light']) this.mats[n]?.emissive.set(n === 'light' ? '#ffc98a' : '#ffffff');
    this.applyNight(); this.applyCut();
  }

  levelOf(o) { for (let p = o; p; p = p.parent) { const m = /^Level_(\d+)$/.exec(p.name); if (m) return +m[1]; } return null; }

  applyCut() {
    this.plane.constant = this.cut;
    for (const f of this.floors) f.count = f.userData.levels.filter((l) => ffl(l) - .4 < this.cut).length;
    this.renderer.shadowMap.needsUpdate = true; this.dirty = true;
  }

  applyNight() {
    const n = this.night, m = this.mats, s = this.sun;
    s.intensity = lerp(4.3, .55, n); s.color.set('#ffeed6').lerp(new THREE.Color('#b4c6ee'), n);
    for (const l of this.lamps) l.intensity = n * l.userData.power;
    this.scene.environment = this.env[n > .5 ? 1 : 0];
    this.scene.environmentIntensity = n > .5 ? lerp(.5, 1.1, n * 2 - 1) : lerp(.95, .25, n * 2);
    this.renderer.toneMappingExposure = lerp(1.3, 1.4, n);
    if (m.glass) m.glass.emissiveIntensity = lerp(0, 1.7, n);
    if (m.screen) m.screen.emissiveIntensity = lerp(0, 2.4, n);
    if (m.light) m.light.emissiveIntensity = lerp(.25, 9, n);
    this.dirty = true;
  }

  setCut(y) { this.cutGoal = y ?? OPEN; }
  fly(pos, target, seconds = 1.5) {
    this.controls.autoRotate = false;
    if (this.still) seconds = .001;
    const o = this.controls.target;
    const rel = (p, t) => new THREE.Spherical().setFromVector3(new THREE.Vector3().subVectors(p, t));
    const to = new THREE.Vector3(...target), a = rel(this.camera.position, o), b = rel(new THREE.Vector3(...pos), to);
    while (b.theta - a.theta > Math.PI) b.theta -= 2 * Math.PI; while (b.theta - a.theta < -Math.PI) b.theta += 2 * Math.PI;
    this.flight = { t: 0, seconds, from: o.clone(), to, a, b };
  }
  orbit(dTheta, dPhi, zoom = 1) {
    const t = this.controls.target, s = new THREE.Spherical().setFromVector3(this.camera.position.clone().sub(t));
    this.flight = null; this.controls.autoRotate = false;
    s.theta += dTheta; s.phi = THREE.MathUtils.clamp(s.phi + dPhi, .1, this.controls.maxPolarAngle); s.radius = THREE.MathUtils.clamp(s.radius * zoom, 14, 640);
    this.camera.position.setFromSpherical(s).add(t); this.dirty = true;
  }
  pick(x, y) {
    const b = this.canvas.getBoundingClientRect(), ray = new THREE.Raycaster();
    ray.setFromCamera(new THREE.Vector2((x - b.left) / b.width * 2 - 1, 1 - (y - b.top) / b.height * 2), this.camera);
    return ray.intersectObject(this.scene, true).find((h) => h.point.y <= this.cut + .01)?.point ?? null;
  }
  resize() {
    const { clientWidth: w, clientHeight: h } = this.canvas; if (!w || !h) return;
    this.renderer.setSize(w, h, false); this.camera.aspect = w / h;
    this.applyAside();
  }
  applyAside() {
    const { clientWidth: w, clientHeight: h } = this.canvas;
    if (isPhone(this.canvas)) this.camera.setViewOffset(w, h, ...this.aside, w, h); else this.camera.clearViewOffset();
    this.camera.updateProjectionMatrix(); this.dirty = true;
  }

  tick(dt) {
    const f = this.flight;
    if (f) {
      f.t = Math.min(1, f.t + dt / f.seconds); const k = f.t < .5 ? 4 * f.t ** 3 : 1 - (-2 * f.t + 2) ** 3 / 2;
      const s = new THREE.Spherical(lerp(f.a.radius, f.b.radius, k), lerp(f.a.phi, f.b.phi, k), lerp(f.a.theta, f.b.theta, k));
      this.controls.target.lerpVectors(f.from, f.to, k); this.camera.position.setFromSpherical(s).add(this.controls.target);
      if (f.t === 1) this.flight = null; this.dirty = true;
    }
    const ease = (v, goal, rate) => (this.still || Math.abs(goal - v) < .004 ? goal : v + (goal - v) * (1 - Math.exp(-rate * dt)));
    if (this.cut !== this.cutGoal) { this.cut = ease(this.cut, this.cutGoal, 6); this.applyCut(); }
    if (this.night !== this.nightGoal) { this.night = ease(this.night, this.nightGoal, 3.5); this.applyNight(); }
    if (this.aside.some((v, i) => v !== this.asideGoal[i])) { this.aside = this.aside.map((v, i) => (Math.abs(this.asideGoal[i] - v) < .3 ? this.asideGoal[i] : ease(v, this.asideGoal[i], 5))); this.applyAside(); }
    this.controls.update(dt);
    const t = this.controls.target; t.clamp(new THREE.Vector3(-40, 0, -40), new THREE.Vector3(40, 130, 40));
    const drew = this.dirty; if (drew) { this.renderer.render(this.scene, this.camera); this.dirty = false; } return drew;
  }
}
