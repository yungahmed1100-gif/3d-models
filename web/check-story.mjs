// End-to-end checks for the scroll story. Usage: node check-story.mjs <screenshot folder> [site url]
import { chromium } from 'playwright';
const out = process.argv[2] ?? '.', site = process.argv[3] ?? 'http://localhost:4174/';
const b = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu'] }), errs = new Set();
async function open(w, h, o = {}, prep) {
  const p = await b.newPage({ viewport: { width: w, height: h }, ...o }); p.on('console', (m) => ['error', 'warning'].includes(m.type()) && errs.add(`${w}: ${m.text().slice(0, 200)}`)); p.on('pageerror', (e) => errs.add(`${w}: ${e.message}`));
  if (prep) await prep(p); const t = Date.now(); await p.goto(site + '?debug'); await p.waitForSelector('html[data-ready]', { timeout: 60000 }); const a = Date.now() - t; await p.waitForSelector('html[data-rooms]', { timeout: 60000 }); p.times = [a, Date.now() - t]; return p;
}
{ const p = await open(1440, 900); console.log('ready / rooms ms', p.times);
  console.log('camera collisions', JSON.stringify(await p.evaluate(() => {
    const { THREE, stage } = story, ray = new THREE.Raycaster(), hits = [], c = stage.camera; let a = null, tight = [9, 0];
    const dirs = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]].map((d) => new THREE.Vector3(...d));
    const name = (o) => { let s = o.material?.name; for (let q = o; q; q = q.parent) if (q.name) return `${q.name}/${s}`; return `floor/${s}`; };
    const shown = (o) => { for (let q = o; q; q = q.parent) if (!q.visible) return false; return true; };
    for (let t = 5.4; t <= 32.3; t += .02) {
      if (t > 27.9 && t < 29.6) { a = null; continue; } story.set(t); stage.scene.updateMatrixWorld(true); const q = c.position.clone();
      if (a) { const d = q.clone().sub(a), L = d.length(); if (L > 1e-4) { ray.set(a, d.normalize()); ray.near = 0; ray.far = L; const h = ray.intersectObject(stage.scene, true).filter((h) => shown(h.object)); if (h.length) hits.push([+t.toFixed(2), name(h[0].object)]); } }
      if (Math.round(t * 50) % 5 === 0) for (const d of dirs) { ray.set(q, d); ray.far = 1; const h = ray.intersectObject(stage.scene, true).filter((h) => shown(h.object) && h.distance > 1e-3)[0]; if (h && h.distance < tight[0]) tight = [+h.distance.toFixed(2), +t.toFixed(2), name(h.object)]; }
      a = q; } return { hits, tightest: tight }; })));
  console.log('floor alignment (m)', await p.evaluate(() => { story.set(5.3); const { THREE, stage } = story, m = new THREE.Matrix4(); let w = 0; for (const f of stage.floors) f.userData.base.forEach((q, i) => { f.getMatrixAt(i, m); m.elements.forEach((e, k) => { w = Math.max(w, Math.abs(e - q.elements[k])); }); }); return w.toFixed(5); }));
  await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(2500); await p.mouse.move(700, 450);
  const fps = async (dy, n) => { const r = p.evaluate((ms) => new Promise((r) => { let n = 0, worst = 0, l = performance.now(), t = l; const f = (x) => { n++; worst = Math.max(worst, x - l); l = x; x - t < ms ? requestAnimationFrame(f) : r([Math.round(n / ms * 1000), Math.round(worst)]); }; requestAnimationFrame(f); }), n * 60); for (let i = 0; i < n; i++) { await p.mouse.wheel(0, dy); await p.waitForTimeout(50); } return r; };
  console.log('wheel down fps, worst ms', await fps(120, 200), 'beat', await p.evaluate(() => story.beat.toFixed(2)), 'up', await fps(-120, 200)); await p.waitForTimeout(3000); console.log('back at', await p.evaluate(() => [story.beat.toFixed(2), scrollY]));
  await p.evaluate(() => scrollTo(0, innerHeight)); await p.waitForTimeout(1500); await p.click('#skip'); await p.waitForTimeout(1200); console.log('skip ->', await p.evaluate(() => [story.beat.toFixed(2), document.querySelector('[data-cap=end]').classList.contains('on')]));
  await p.click('#again'); await p.waitForTimeout(1200); console.log('again ->', await p.evaluate(() => story.beat.toFixed(2))); await p.close(); }
for (const [n, w, h, o] of [['phone', 390, 844, { isMobile: true, hasTouch: true, deviceScaleFactor: 2 }], ['mini', 320, 568, { isMobile: true, hasTouch: true }], ['tablet', 820, 1180, {}], ['laptop', 1024, 768, {}]]) {
  const p = await open(w, h, o); for (const t of [0, 3, 5.1, 12.1, 16.6, 24.1, 28.6, 35.9]) { await p.evaluate((t) => story.set(t), t); await p.waitForTimeout(650); await p.screenshot({ path: `${out}/${n}-${t}.png` }); }
  console.log(n, 'overflow', await p.evaluate(() => document.documentElement.scrollWidth > innerWidth)); await p.close(); }
{ const p = await open(1200, 750, { reducedMotion: 'reduce' }); const seen = []; for (let i = 0; i <= 20; i++) { await p.evaluate((k) => scrollTo(0, k * (document.body.scrollHeight - innerHeight)), i / 20); await p.waitForTimeout(150); seen.push(await p.evaluate(() => story.beat)); } console.log('reduced motion stops', [...new Set(seen)]); await p.close(); }
{ const p = await open(1200, 750, {}, (p) => p.route('**/interiors*.glb', (r) => r.abort())); await p.evaluate(() => scrollTo(0, 1e7)); await p.waitForTimeout(6000); await p.screenshot({ path: `${out}/norooms.png` }); console.log('rooms blocked ->', await p.evaluate(() => [story.beat.toFixed(2), document.querySelector('[data-cap=end]').classList.contains('on')])); await p.close(); }
{ const p = await b.newPage(); await p.route('**/tower.glb', (r) => r.abort()); await p.goto(site); await p.waitForTimeout(1500); console.log('model blocked ->', await p.locator('#loading').innerText()); await p.close(); }
console.log([...errs].join('\n') || 'no errors'); await b.close();
