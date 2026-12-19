// The words. Captions rise out of a mask word by word; signs are lettering fixed to real surfaces in the scene;
// the height counter itself is drawn by film-view.js, because the tower has to stand in front of it.
import { lift, span, CAPTIONS, RIDE } from './rail.js';

const RAD = Math.PI / 180, $ = (id) => document.getElementById(id), clamp = (v, a, b) => Math.min(b, Math.max(a, v)), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const PX = 200;                                           // signs are typeset at this size and scaled down, so they stay sharp up close

/** o: centre of the lettering in metres, r and u: which way it reads and stands, cap: type size in metres, from/to: story time */
const SIGNS = [
  { id: 'hall', o: [0, 6.05, .1], r: [1, 0, 0], u: [0, 1, 0], cap: 1.12, from: 22.35, to: 23.75, narrow: { o: [-.75, 6.05, .1], cap: .66 } },
  { id: 'refuge', o: [10.05, 99.72, 1.05], r: [-1, 0, 0], u: [0, 1, 0], cap: 1.75, from: 15.95, to: 17.75, narrow: { o: [10.95, 99.75, 1.05], cap: 1.15 } },
  { id: 'floor', o: [2.42, 1.66, -1.43], r: [0, 0, -1], u: [0, 1, 0], cap: .52, from: 27.9, to: 29.58 },
];
/** height of the building as it stands at this moment, in metres */
export const heightAt = (b) => Math.round(b < 1.25 ? 14 * clamp((b - .55) / .7, 0, 1) : b < 3.85 ? 14 + 102 * (b - 1.25) / 2.6 : 116 + 14 * span(b, 3.85, 4.85));
const floorAt = (b) => (b >= RIDE[1] ? '45' : lift(b) < 2 ? 'G' : String(Math.min(45, Math.round(lift(b) / 112.84 * 44) + 1)));

function split(el) {                                       // every word gets its own mask
  let n = 0; for (const node of [...el.childNodes]) { if (node.nodeType !== 3) continue; const parts = node.textContent.split(/( )/).map((t) => { if (t === ' ' || !t) return t; const w = document.createElement('span'), i = document.createElement('span'); w.className = 'w'; i.textContent = t; i.style.setProperty('--i', n++); w.append(i); return w; }); node.replaceWith(...parts); }
}

export function makeWords() {
  const caps = CAPTIONS.map((c) => ({ ...c, el: document.querySelector(`[data-cap="${c.id}"]`), on: null })), signs = SIGNS.map((s) => ({ ...s, el: document.querySelector(`[data-sign="${s.id}"]`), on: null })), shade = $('shade'), floor = $('floor'), hall = document.querySelector('[data-cap="lobby"] h2');
  for (const c of caps) for (const el of c.el.querySelectorAll('h1, h2, p')) split(el);
  for (const s of signs) if (s.id === 'hall') split(s.el.firstElementChild);
  const turn = (x, on) => { if (x.on === on) return; x.on = on; x.el.classList.toggle('on', on); };
  return {
    /** b: story time, eye: camera, W and H: size of the picture area on the page, aspect: of the film, still: no movement wanted */
    at(b, eye, W, H, aspect, still) {
      let dim = 0;
      for (const c of caps) { const on = b >= c.from && b <= c.to; if (c.on !== on) { turn(c, on); c.el.inert = !on; } if (on) { dim = 1; if (!still) { const mid = (Math.max(c.from, 0) + Math.min(c.to, 38.2)) / 2; c.el.style.translate = `0 ${(c.id === 'end' || c.id === 'intro' || (c.id === 'build' && W / H < .8) ? 0 : (mid - b) * 14).toFixed(2)}px`; } } }   // words drift a little with the camera
      shade.classList.toggle('on', !!dim); shade.classList.toggle('low', b < 6 || b > 34); const name = floorAt(b); if (floor.textContent !== name) floor.textContent = name;
      const high = Math.max(H, W / aspect), f = high / 2 / Math.tan(eye[5] * RAD / 2), a = eye[3] * RAD, p = eye[4] * RAD, R = [Math.cos(a), 0, Math.sin(a)], U = [-Math.sin(a) * Math.sin(p), Math.cos(p), Math.cos(a) * Math.sin(p)], F = [Math.sin(a) * Math.cos(p), Math.sin(p), -Math.cos(a) * Math.cos(p)];
      const slim = W / H < .8; hall.classList.toggle('held', b < 23.7);   // the wall carries this title until the camera turns away
      for (const sign of signs) {
        const s = slim ? { ...sign, ...sign.narrow } : sign, d = [s.o[0] - eye[0], s.o[1] - eye[1], s.o[2] - eye[2]], z = dot(d, F), on = b >= s.from && b <= s.to && z > .4; turn(sign, on); if (!on && !(b > s.from - .8 && b < s.to + .8 && z > .4)) { s.el.style.visibility = 'hidden'; continue; }
        const m = s.cap / PX / z, col = (v, k) => { const x = dot(v, R), y = dot(v, U), w = dot(v, F); return [(W / 2 * w + f * x) * k, (H / 2 * w - f * y) * k, 0, w * k]; }, n = (v) => v.map((x) => x.toFixed(7)).join();
        s.el.style.visibility = 'visible'; s.el.style.transform = `matrix3d(${n(col(s.r, m))},${n(col(s.u, -m))},0,0,1,0,${n(col(d, 1 / z))})`;
      }
    },
  };
}
