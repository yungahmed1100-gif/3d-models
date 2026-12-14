// Sky, haze and a pale massing-model city around the site.
import * as THREE from 'three';

const DAY = { top: '#7ba7cf', low: '#e6edf0', ground: '#dfe4e5', city: '#d5dcdf' }, GOLD = { top: '#7f97b8', low: '#f0cfae', ground: '#d8c8b6', city: '#d3c3b3' }, DUSK = { top: '#0c1630', low: '#54506b', ground: '#20263a', city: '#2c3450' };
const mix = (k, n) => { const [a, b, t] = n < .45 ? [DAY, GOLD, n / .45] : [GOLD, DUSK, Math.min(1, (n - .45) / .4)]; return new THREE.Color(a[k]).lerp(new THREE.Color(b[k]), t); };

export class World {
  constructor(scene) {
    this.sky = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: false, fog: false, toneMapped: false, uniforms: { top: { value: new THREE.Color() }, low: { value: new THREE.Color() } },
      vertexShader: 'varying vec3 d; void main(){ d = position; gl_Position = projectionMatrix*vec4(mat3(modelViewMatrix)*position,1.); gl_Position.z = gl_Position.w*.9999; }',
      fragmentShader: 'varying vec3 d; uniform vec3 top, low; void main(){ gl_FragColor = vec4(mix(low, top, pow(clamp(normalize(d).y, 0., 1.), .62)), 1.);\n#include <colorspace_fragment>\n}' });
    const dome = new THREE.Mesh(new THREE.SphereGeometry(5, 32, 20), this.sky); dome.frustumCulled = false; dome.renderOrder = -10;
    scene.fog = new THREE.Fog('#ffffff', 230, 980);
    this.ground = new THREE.MeshBasicMaterial({ toneMapped: false }); const g = new THREE.Mesh(new THREE.CircleGeometry(1500, 48).rotateX(-Math.PI / 2), this.ground); g.position.y = -.5;
    this.group = new THREE.Group(); this.group.add(dome, g, this.city()); scene.add(this.group);
  }
  city() {
    let seed = 9; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647), at = [];
    for (let i = -22; i <= 22; i++) for (let j = -24; j <= 24; j++) {
      const x = i * 42 + (rnd() - .5) * 5, z = j * 37 + (rnd() - .5) * 5, r = Math.hypot(x, z); if ((Math.abs(x) < 84 && Math.abs(z) < 72) || r > 900 || rnd() < .16 || (z > 40 && r < 215)) continue;
      const tall = r < 440 ? 5 + rnd() * 13 : 8 + rnd() ** 2.4 * 78; at.push([x, z, 17 + rnd() * 14, tall, 14 + rnd() * 13]);
    }
    const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, 64, 64);
    for (let y = 3; y < 64; y += 6) for (let x = 3; x < 64; x += 6) if (rnd() < .3) { g.fillStyle = `rgba(255,${190 + rnd() * 40 | 0},${120 + rnd() * 70 | 0},${.35 + rnd() * .6})`; g.fillRect(x, y, 2, 3); }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
    this.blocks = new THREE.MeshLambertMaterial({ emissive: '#ffffff', emissiveMap: t, emissiveIntensity: 0 });
    const m = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1).translate(0, .5, 0), this.blocks, at.length), q = new THREE.Matrix4();
    at.forEach(([x, z, w, h, d], i) => m.setMatrixAt(i, q.makeScale(w, h, d).setPosition(x, -.5, z))); m.frustumCulled = false; return m;
  }
  set(n, scene) {
    this.sky.uniforms.top.value.copy(mix('top', n)); const low = mix('low', n); this.sky.uniforms.low.value.copy(low); scene.fog.color.copy(low);
    this.ground.color.copy(mix('ground', n)); this.blocks.color.copy(mix('city', n)); this.blocks.emissiveIntensity = Math.max(0, n - .5) * 1.1;
  }
}
