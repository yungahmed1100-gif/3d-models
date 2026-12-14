// Assembles the tower as the story scrolls: podium, floors, ribs, terrace, crown.
import * as THREE from 'three';
import { FIRST, BASE, ffl } from './data.js';
import { span } from './rail.js';

const FLOORS = [1.25, 3.85], STEP = (FLOORS[1] - FLOORS[0]) / 33, LAND = .34, HIDE = new THREE.Matrix4().makeScale(0, 0, 0);
export const BUILT = 5.15;
const out = (t) => 1 - (1 - Math.min(1, Math.max(0, t))) ** 3;

export class BuildUp {
  constructor(stage) {
    const root = stage.model, get = (n) => root.getObjectByName(n);
    this.stage = stage; this.parts = Object.fromEntries(['Podium', 'Amenity', 'Terrace', 'Facade', 'Crown', 'Crown_Trim'].map((n) => [n, get(n)]));
    this.plane = new THREE.Plane(new THREE.Vector3(0, -1, 0), 0); const copies = new Map();
    root.traverse((o) => { if (o.isMesh) { o.material.clippingPlanes = null; } });
    stage.floors.forEach((f) => { f.material.clippingPlanes = null; });
    this.parts.Facade.traverse((o) => {                     // ribs and fins grow behind their own clipping plane
      if (!o.isMesh) return; if (!copies.has(o.material)) { const m = o.material.clone(); m.clippingPlanes = [this.plane]; m.clipShadows = true; copies.set(o.material, m); } o.material = copies.get(o.material);
    });
    this.ribLights = [...copies.values()].filter((m) => m.name === 'light');
    // compression moves mesh origins, so animated meshes hang from fresh pivots
    const pivot = (o, x, y, z) => { const g = new THREE.Group(); g.position.set(x, y, z); o.parent.add(g); g.updateMatrixWorld(true); g.attach(o); return g; };
    this.parts.Crown_Trim = pivot(this.parts.Crown_Trim, 0, 0, 0); const petals = []; root.traverse((o) => { if (/^Petal_\d+$/.test(o.name)) petals.push(o); });
    this.petals = petals.map((o) => { const [x, y, z] = o.userData.hinge, g = pivot(o, x, z, -y); g.userData = { inward: o.userData.inward }; return g; });
    for (const p of this.petals) {
      const [ix, iy] = p.userData.inward, d = new THREE.Vector3(ix, 0, -iy); p.userData.axis = new THREE.Vector3(0, 1, 0).cross(d).normalize();
      p.userData.when = (Math.atan2(p.position.x, p.position.z) / Math.PI + 1) / 2;
    }
    this.last = -1;
  }
  top(b) { return b < FLOORS[0] ? span(b, .35, 1.2) * BASE : Math.min(115.8, BASE + Math.max(0, (b - FLOORS[0]) / STEP) * (115.8 - BASE) / 33); }
  level(b) { return Math.min(45, Math.max(FIRST, FIRST + Math.floor((b - FLOORS[0]) / STEP))); }

  update(b) {
    b = Math.min(b, BUILT); if (b === this.last) return; this.last = b;
    const { Podium, Amenity, Terrace, Facade, Crown, Crown_Trim } = this.parts, grow = (o, t) => { o.visible = t > .001; o.scale.y = Math.max(.001, t); };
    grow(Podium, span(b, .35, 1.15)); const a = span(b, .95, 1.4); Amenity.visible = a > .001; Amenity.scale.set(1, Math.max(.001, a), 1); Amenity.position.y = 14.4 * (1 - Math.max(.001, a));
    const m = new THREE.Matrix4();
    for (const f of this.stage.floors) {
      f.userData.levels.forEach((l, i) => {
        const t = (b - FLOORS[0] - (l - FIRST) * STEP) / LAND; if (t <= 0) { f.setMatrixAt(i, HIDE); return; }
        const e = out(t), s = .72 + .28 * e; f.setMatrixAt(i, m.makeScale(s, 1, s).setPosition(0, (1 - e) * 11, 0).multiply(f.userData.base[i]));
      });
      f.instanceMatrix.needsUpdate = true;
    }
    Facade.visible = b > 1.1; this.plane.constant = b >= BUILT ? 200 : 14 + span(b, 1.2, 4.35) * 118;
    const t = span(b, 3.8, 4.2); Terrace.visible = t > .001; Terrace.position.y = (1 - t) * 9;
    Crown.visible = b > 4.1; const r = span(b, 4.1, 4.3); Crown_Trim.scale.set(1, Math.max(.001, r), 1); Crown_Trim.position.y = 120.8 * (1 - Math.max(.001, r));
    const q = new THREE.Quaternion();
    for (const p of this.petals) {
      const e = out((b - 4.2 - p.userData.when * .4) / .5); p.visible = e > 0; p.scale.setScalar(Math.max(.001, .35 + .65 * e));
      p.quaternion.copy(q.setFromAxisAngle(p.userData.axis, (1 - e) * 1.35));
    }
    this.stage.renderer.shadowMap.needsUpdate = true; this.stage.dirty = true;
  }
}
