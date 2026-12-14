// Chooses which moments of the story become film frames: more where the picture moves fast, fewer where it rests.
// Usage: node film-plan.mjs <frames> <poses.json> [aspect]
import { writeFileSync, mkdirSync } from 'node:fs';
import { makeRail, lift, isClose } from './src/rail.js';
const [count, out, aspect = '1.778'] = process.argv.slice(2), N = +count, rail = makeRail({ aspect: +aspect }), STEP = .01, rows = [];
let prev = null;
for (let b = 0; b <= rail.end + 1e-9; b += STEP) {
  const p = Array.from(rail.at(b)), y = p[1] - lift(b); let m = 0;
  if (prev) {
    const move = Math.hypot(p[0] - prev[0], y - prev[6], p[2] - prev[2]), depth = isClose(b) ? 5.5 : Math.max(22, Math.hypot(p[0], p[2]) * .8), turn = Math.hypot(p[3] - prev[3], p[4] - prev[4]);
    m = move / depth * 55 / p[5] + turn / (p[5] * +aspect);
  }
  rows.push([b, m / STEP]); prev = [...p.slice(0, 6), y];
}
const floor = (b) => N / 640 * (b < 5.2 ? 17 : b > 37.5 ? 2 : b > 27.9 && b < 29.6 ? 6 : 8), total = (k) => rows.reduce((s, [b, v]) => s + Math.max(floor(b), k * v) * STEP, 0);
let lo = 0, hi = 400; for (let i = 0; i < 50; i++) { const k = (lo + hi) / 2; if (total(k) > N - 1) hi = k; else lo = k; }
const beats = [0]; let acc = 0; for (const [b, v] of rows) { acc += Math.max(floor(b), lo * v) * STEP; while (beats.length < N - 1 && acc >= beats.length) beats.push(+b.toFixed(3)); } beats.push(rail.end);
const at = rows.map((r) => r[0]), moved = (a, z) => { let s = 0; for (const [b, v] of rows) if (b > a && b <= z) s += v * STEP; return +(s * 100).toFixed(2); };
// shift: how much of the picture moves between a frame and the one before it, in percent; the player only cross-fades small ones
writeFileSync(out.replace('.json', '.web.json'), JSON.stringify({ beats, shift: beats.map((b, i) => (i ? moved(beats[i - 1], b) : 0)) }));
writeFileSync(out, JSON.stringify(beats.map((b) => ({ b, pose: Array.from(rail.at(b)), lift: lift(b) }))));
console.log(beats.length, 'frames; per beat', Array.from({ length: 39 }, (_, i) => beats.filter((b) => b >= i && b < i + 1).length).join(' '), '| picture shift per frame at most', (100 / lo).toFixed(1) + '%');
