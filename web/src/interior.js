// Rooms the camera walks through: baked, unlit meshes plus live glass, sliding doors and the lift cab.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { lift, RIDE, span } from './rail.js';

const OPEN = [[25.1, 25.6, 1], [27.5, 27.85, 0], [29.65, 30.0, 1]];        // lift doors: start, end, state
const SWAP = 5.4;                                                        // tour floors replace the closed ones once the tower stands

export class Interior {
  async load(url, stage) {
    const { scene: root } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url), get = (n) => root.getObjectByName(n);
    this.stage = stage; this.root = root; const shared = stage.mats;
    root.traverse((o) => {
      if (!o.isMesh) return; const m = o.material;
      if (m.name.startsWith('baked_')) { m.toneMapped = false; m.fog = false; m.side = THREE.FrontSide; if (m.map) m.map.anisotropy = stage.renderer.capabilities.getMaxAnisotropy(); return; }
      if (m.name === 'clear') { m.transparent = true; m.opacity = .13; m.depthWrite = false; m.roughness = .05; return; }
      if (shared[m.name]) o.material = shared[m.name];                     // same finishes, same night glow as the tower
      o.castShadow = m.name !== 'balustrade'; o.receiveShadow = true;
    });
    const hang = (n) => { const o = get(n), g = new THREE.Group(); o.parent.add(g); g.attach(o); return g; };
    this.cab = hang('Cab'); this.doors = ['Cab_Door_S', 'Cab_Door_N'].map(hang); this.entry = ['Entry_W', 'Entry_E'].map(hang);
    this.rooms = { Apartment: [SWAP, 99], Refuge: [SWAP, 99], Lobby: [18.2, 27.9], Hall45: [29.5, 99], Lobby_Front: [SWAP, 99], Tour_L45: [SWAP, 99], Tour_L40: [SWAP, 99] };
    for (const n in this.rooms) this.rooms[n].push(get(n));
    this.front = stage.model.getObjectByName('Podium_Front'); this.display(); stage.scene.add(root); this.ready = true; this.last = -1;
  }
  display() {                                                            // floor number above the cab doors
    const c = document.createElement('canvas'); c.width = 256; c.height = 96; this.ink = c.getContext('2d'); this.tex = new THREE.CanvasTexture(c); this.tex.colorSpace = THREE.SRGBColorSpace;
    const p = new THREE.Mesh(new THREE.PlaneGeometry(.42, .157), new THREE.MeshBasicMaterial({ map: this.tex, toneMapped: false, fog: false })); p.rotation.y = Math.PI / 2; p.position.set(2.436, 2.35, -1.43); this.cab.add(p); this.draw('G');
  }
  draw(text) {
    if (text === this.shown) return; this.shown = text; const g = this.ink; g.fillStyle = '#140e09'; g.fillRect(0, 0, 256, 96); g.fillStyle = '#ffc98a'; g.font = '600 74px "Barlow Semi Condensed", sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, 128, 52); this.tex.needsUpdate = true;
  }
  /** upload textures and shaders early, so nothing stutters on the way in */
  warm() { const r = this.stage.renderer; this.root.traverse((o) => { if (o.isMesh && o.material.map) r.initTexture(o.material.map); }); this.root.visible = true; r.compile(this.stage.scene, this.stage.camera); }
  /** floor number the cab is passing */
  floorAt(b) { const y = lift(b); return y < 2 ? 'G' : String(Math.min(45, Math.round(y / 112.84 * 44) + 1)); }

  update(b) {
    if (!this.ready || b === this.last) return; this.last = b;
    const on = b >= SWAP; this.root.visible = on; this.front.visible = !on;
    for (const f of this.stage.floors) if (f.userData.levels.some((l) => l === 40 || l === 45)) f.userData.levels.forEach((l, i) => { if (l === 40 || l === 45) { f.setMatrixAt(i, on ? new THREE.Matrix4().makeScale(0, 0, 0) : f.userData.base[i]); f.instanceMatrix.needsUpdate = true; } });
    if (!on) return;
    const riding = b > RIDE[0] && b < RIDE[1]; for (const [a, z, o] of Object.values(this.rooms)) o.visible = b >= a && b <= z && !riding;
    this.stage.model.visible = !riding; for (const f of this.stage.floors) f.visible = !riding; this.stage.world.group.visible = !riding;
    this.cab.visible = b > 18.2; this.cab.position.y = lift(b);
    let open = 0; for (const [a, z, to] of OPEN) { const t = span(b, a, z); open = open + (to - open) * t; }
    this.doors[0].position.z = open * .57; this.doors[1].position.z = -open * .57;
    const e = span(b, 21.2, 22.1) * (1 - span(b, 24.2, 25)); this.entry[0].position.x = -e * 1.2; this.entry[1].position.x = e * 1.2;
    this.draw(b >= RIDE[1] ? '45' : this.floorAt(b)); this.stage.dirty = true;
  }
}
