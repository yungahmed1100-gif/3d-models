import { makeRail, lift, span, BEAT_VH, STOPS } from './rail.js';
import { makeWords, heightAt } from './film-type.js';
import { makeView, readDepth } from './film-view.js';

const $ = (id) => document.getElementById(id), clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const track = $('track'), still = matchMedia('(prefers-reduced-motion: reduce)'), tall = innerWidth / innerHeight < .8, ASPECT = tall ? 9 / 16 : 16 / 9, rail = makeRail({ aspect: ASPECT }), END = rail.end;
const FOLLOW = matchMedia('(pointer: coarse)').matches ? 20 : 15;   // how eagerly the film follows the page, per second
const small = Math.min(innerWidth, innerHeight) < 700, CAP = small ? 40 : 84, AHEAD = small ? 14 : 28;
const CHAPTERS = [['rise', 'The rise', 0], ['terrace', 'Terrace', 8.1], ['apartment', 'Residence', 12.1], ['refuge', 'Refuge', 16.6], ['lobby', 'Arrival hall', 23.2], ['lift', 'Ascent', 28.3], ['end', 'Evening', END]];
history.scrollRestoration = 'manual';

let film = null, beats = [], shift = [], slots = [], avail = 0, done = false, video = null, beat = 0, pace = 0, goal = 0, last = 0, moved = 0, rest = false, stop = -1, shown = -1, drawn = '', scale = 1;
const cache = new Map(), flying = new Set(), eyes = [];
let canvas = $('film'), view = null, g = null;
try { if ('VideoDecoder' in window) view = makeView(canvas, ASPECT); } catch (e) { console.warn('film view:', e); canvas.replaceWith(canvas = canvas.cloneNode()); } if (!view) g = canvas.getContext('2d', { alpha: false });
/** plain drawing, for browsers without the graphics features the in-between views need */
function flat() { if (!view) return; view = null; const c = canvas.cloneNode(); canvas.replaceWith(c); canvas = c; g = c.getContext('2d', { alpha: false }); resize(); }
/** where the camera stands at a moment of the story; inside the lift, heights are measured from the cab */
const eyeAt = (b) => { const p = Array.from(rail.at(b)); p[1] -= lift(b); return p; };
/** upright screens: how far the picture moves up, as a share of its height, so the whole tower stands clear of the words below it */
const WORDS = [['build', .9, 1.6, 4.55, 5.4], ['end', 35.9, 37.1, 98, 99]], GROUND = [[-22, -13], [22, -13], [-22, 13], [22, 13]], AIR = 14, HIGHEST = .22;
let tops = {}; const measure = () => { tops = tall ? Object.fromEntries(WORDS.map(([id]) => [id, document.querySelector(`[data-cap="${id}"]`).offsetTop])) : {}; };
function raise(b) {
  if (!tall) return 0; const word = WORDS.find(([, from, , , to]) => b > from && b < to); if (!word) return 0;
  const [id, from, on, off, to] = word, W = canvas.clientWidth, H = canvas.clientHeight, [x, y, z, yaw, pitch, fov] = rail.at(b), a = yaw * Math.PI / 180, p = pitch * Math.PI / 180, f = Math.max(H, W / ASPECT) / 2 / Math.tan(fov * Math.PI / 360);
  const foot = Math.max(...GROUND.map(([gx, gz]) => { const ahead = (gx - x) * Math.sin(a) - (gz - z) * Math.cos(a), up = -y * Math.cos(p) - ahead * Math.sin(p), deep = ahead * Math.cos(p) - y * Math.sin(p); return H / 2 - f * up / deep; }));
  return clamp((foot + AIR - tops[id]) / H, 0, HIGHEST) * span(b, from, on) * (1 - span(b, off, to));
}
const range = () => track.offsetHeight - innerHeight, readGoal = () => { goal = clamp(scrollY / range(), 0, 1) * END; };

/** story time -> fractional frame number (frames are denser where the picture moves fast) */
function frameAt(b) { if (beats.length < 2) return 0; let lo = 0, hi = beats.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (beats[m] <= b) lo = m; else hi = m; } return lo + clamp((b - beats[lo]) / (beats[hi] - beats[lo] || 1), 0, 1); }

// ---------- picture ----------
function wanted() {
  const n = avail, cur = Math.round(frameAt(beat)), to = Math.round(frameAt(goal)), dir = to < cur ? -1 : 1, list = new Set(), add = (i) => { if (i >= 0 && i < n && list.size < CAP - 6) list.add(i); };
  const leap = Math.max(1, Math.ceil(Math.abs(to - cur) / 24));   // far behind: fetch every nth frame on the way rather than arrive late with all of them
  add(Math.floor(frameAt(beat))); add(Math.floor(frameAt(beat)) + 1); for (let i = cur; (to - i) * dir >= 0; i += dir) if (i % leap === 0) add(i); add(to); for (let k = 1; k <= AHEAD; k++) add(to + dir * k); for (let k = 1; k <= 4; k++) add(cur - dir * k); return list;
}
function pump() {
  if (!avail || !beats.length) return;                   // nothing has arrived yet
  const list = wanted(); for (const i of [...list].reverse()) if (cache.has(i)) { const b = cache.get(i); cache.delete(i); cache.set(i, b); }
  for (const i of list) {
    if (flying.size >= 6) break; if (cache.has(i) || flying.has(i)) continue; flying.add(i);
    createImageBitmap(slots[i]).then((b) => { cache.set(i, b); drawn = ''; for (const [k, v] of cache) { if (cache.size <= CAP) break; if (Math.abs(k - shown) < 2 || k === i) continue; cache.delete(k); v.close(); } }).catch(() => {}).finally(() => { flying.delete(i); pump(); });
  }
}
function paint(src, w, h, alpha = 1) { const s = Math.max(canvas.width / w, canvas.height / h), dw = w * s, dh = h * s; g.globalAlpha = alpha; g.drawImage(src, (canvas.width - dw) / 2, (canvas.height - dh) / 2, dw, dh); }
function draw() {
  if (video) { if (video.readyState > 1) { paint(video, video.videoWidth, video.videoHeight); canvas.classList.add('on'); } return; }
  if (!beats.length) return; if (view) return drawView(); const f = frameAt(beat), i = Math.floor(f), mix = f - i, soft = (shift[i + 1] ?? 1) < 2.2, at = soft ? i : Math.round(f), key = `${at}|${soft ? Math.round(mix * 16) : 0}`; if (key === drawn) return;
  let a = cache.get(at); if (!a) { let best = Infinity; for (const [k, v] of cache) if (Math.abs(k - at) < best) { best = Math.abs(k - at); a = v; } if (!a || best > 6) return; paint(a, a.width, a.height); return; }
  paint(a, a.width, a.height); const b = soft && mix > .03 ? cache.get(i + 1) : null; if (b) paint(b, b.width, b.height, mix); g.globalAlpha = 1; shown = at; drawn = soft && mix > .03 && !b ? '' : key; canvas.classList.add('on');
}
function drawView() {
  if (view.lost) return flat(); const sign = counter(), f = frameAt(beat); let i = Math.floor(f), j = Math.min(beats.length - 1, i + 1); const key = `${beat.toFixed(4)}|${sign?.key}`; if (key === drawn) return; const exact = cache.has(i) && cache.has(j);
  for (let k = 0; k < 24 && !cache.has(i); k++) i--; for (let k = 0; k < 24 && !cache.has(j); k++) j++;   // in a hurry, frames further apart will do
  const a = cache.get(i), b = cache.get(j); if (!a && !b) return; const side = (n, bitmap) => ({ i: n, bitmap, eye: eyes[n] ??= eyeAt(beats[n]) });
  if (a && b && i !== j) view.draw(side(i, a), side(j, b), eyeAt(beat), clamp((beat - beats[i]) / (beats[j] - beats[i]), 0, 1), sign); else view.draw(a ? side(i, a) : side(j, b), null, null, 0, sign);
  shown = Math.round(f); drawn = exact ? key : ''; canvas.classList.add('on');
}
function resize() { const r = Math.min(devicePixelRatio, small ? 2 : 1.5); canvas.width = Math.round(innerWidth * r); canvas.height = Math.round(canvas.clientHeight * r); measure(); drawn = ''; draw(); }

// ---------- words ----------
const type = makeWords(), reel = [0, 0, 0], seen = [0, 0, 0]; let tick = 0, figures = [];
/** the height of the tower in figures as tall as the sky, standing behind it; each figure rolls to its place and rests there */
function counter() {
  const open = span(beat, .45, 1.15) * (1 - span(beat, 4.95, 5.6)), close = span(beat, 36.7, 37.9); if (open + close < .004) return null;
  const n = close ? 130 : heightAt(beat), goals = [Math.floor(n / 100), Math.floor(n / 10), n], k = 1 - Math.exp(-13 * tick), want = String(n).length;
  for (let c = 0; c < 3; c++) { reel[c] += (goals[c] - reel[c]) * k; if (Math.abs(goals[c] - reel[c]) < .004) reel[c] = goals[c]; const on = want >= 3 - c ? 1 : 0; seen[c] += (on - seen[c]) * k * .6; if (Math.abs(on - seen[c]) < .004) seen[c] = on; }
  const W = canvas.width, H = canvas.height, eye = eyeAt(beat), yaw = eye[3] * Math.PI / 180, ahead = -eye[0] * Math.sin(yaw) + eye[2] * Math.cos(yaw), aside = -eye[0] * Math.cos(yaw) - eye[2] * Math.sin(yaw), high = Math.max(H, W / ASPECT), mid = .5 + aside / ahead / Math.tan(eye[5] * Math.PI / 360) * high / 2 / W;
  const wide = W / H > 1.15, h = wide ? .62 : Math.min(.30, .56 * W / H), w = h * H * .8 / W, air = wide ? .045 : .03, gap = wide ? .052 : 0, top = wide ? (close ? -.005 : -.02) : close ? .07 : .06;
  const broad = reel.map((r) => { const d = Math.floor(r) % 10, f = r % 1; return ((figures[d] ?? .8) * (1 - f) + (figures[(d + 1) % 10] ?? .8) * f + air) * w; }), all = broad.reduce((t, v, c) => t + v * seen[c], 0);
  const left = wide ? [mid - gap - broad[1] - broad[0], mid - gap - broad[1], mid + gap] : [mid - all / 2, mid - all / 2 + broad[0] * seen[0], mid + all / 2 - broad[2]];   // wide screens: the tower stands between the figures; narrow ones: it rises in front of them
  const cells = reel.map((r, c) => { const late = close ? span(close, c * .14, .72 + c * .14) : open; return { x: left[c] + broad[c] / 2 - w / 2, y: top + Math.max(0, raise(beat) - .05) + (close ? (1 - late) * .10 : (1 - span(beat, .45, 1.15)) * .12 - span(beat, 4.95, 5.6) * .10), w, h, roll: r, strength: late * seen[c] * .92 }; });
  return { cells, ink: close ? [1, .93, .86] : [1, .975, .94], wall: ahead + 70, key: [...reel, ...seen].map((v) => v.toFixed(2)).join() };
}
function words(b) {
  const up = raise(b); $('scene').style.setProperty('--up', up.toFixed(4));
  type.at(b, eyeAt(b), canvas.clientWidth, canvas.clientHeight, ASPECT, still.matches);
  let now = 0; const line = $('chapters'); CHAPTERS.forEach(([, , at], i) => { if (b >= at - 1.4) now = i; }); for (const [i, el] of [...$('chapters').children].entries()) { if (i === now) el.setAttribute('aria-current', 'step'); else el.removeAttribute('aria-current'); }
  if (now !== line.now) { line.now = now; const el = line.children[now]; line.scrollTo({ left: el.offsetLeft - (line.clientWidth - el.offsetWidth) / 2, behavior: still.matches ? 'auto' : 'smooth' }); }
  $('bar').style.transform = `scaleX(${(b / END).toFixed(4)})`;
}

// ---------- loop ----------
function frame(now) {
  requestAnimationFrame(frame); const dt = Math.min(.05, (now - last) / 1000); last = now; tick = dt; const was = goal; readGoal(); if (goal !== was) { moved = now; rest = false; }
  const limit = done || video ? END : avail > 3 ? beats[avail - 2] : 0, want = Math.min(goal, limit), caught = Math.abs(want - beat) < .02 && Math.abs(pace) < .05; if (caught && view?.has(Math.round(frameAt(want))) && now - moved > 160) rest = true;   // only once it has caught up
  const to = rest ? beats[Math.round(frameAt(want))] : want, follow = rest ? 6 : FOLLOW;   // at rest, drift onto the nearest true render
  $('wait').classList.toggle('on', goal > limit + .25 && !!film);
  if (still.matches) { const s = STOPS.filter((x) => x <= limit + .01).reduce((a, x) => (Math.abs(x - to) < Math.abs(a - to) ? x : a), 0); if (s !== stop) { stop = beat = s; canvas.animate([{ opacity: 0 }, { opacity: 1 }], 350); pump(); words(beat); } }
  else if (Math.abs(to - beat) > .0002 || Math.abs(pace) > .002) {   // a spring that never overshoots: it starts and stops softly, and the further behind it is the faster it goes
    const e = Math.exp(-follow * dt), x = beat - to, k = (pace + follow * x) * dt; beat = to + (x + k) * e; pace = (pace - follow * k) * e; if (Math.abs(to - beat) < .0004 && Math.abs(pace) < .01) { beat = to; pace = 0; } if (!video) pump(); words(beat);
  }
  if (video && !video.seeking) { const t = frameAt(beat) / 24; if (Math.abs(video.currentTime - t) > .02) video.currentTime = t; }
  draw();
}
function jump(b) { document.body.classList.add('cut'); setTimeout(() => { scrollTo({ top: b / END * range(), behavior: 'instant' }); readGoal(); pace = 0; beat = Math.min(goal, done || video ? END : beats[Math.max(0, avail - 2)] ?? 0); stop = -1; drawn = ''; pump(); words(beat); setTimeout(() => document.body.classList.remove('cut'), 120); }, still.matches ? 0 : 320); }

// ---------- loading ----------
async function seekable(url) {                            // browsers without WebCodecs scrub a plain video; held in memory so every seek is instant
  flat(); $('wait').classList.add('on'); const blob = await (await fetch(url)).blob(); $('wait').classList.remove('on'); $('load').parentNode.classList.add('off');
  video = Object.assign(document.createElement('video'), { src: URL.createObjectURL(blob), muted: true, playsInline: true, preload: 'auto' }); video.onseeked = video.onloadeddata = draw; video.onerror = () => { $('wait').textContent = 'The film did not load. Reload the page to try again.'; $('wait').classList.add('on'); video = null; done = false; avail = 0; };
  video.load(); document.documentElement.dataset.film = 'video';
}
async function load() {
  const name = tall ? 'tower-tall' : 'tower'; film = await (await fetch(`film/${name}.json`)).json(); beats = film.beats; shift = film.shift; const url = `film/${name}.mp4`;
  if (!('VideoDecoder' in window)) return seekable(url);
  let asked = false; const maps = () => { if (asked || !view) return; asked = true; readDepth(`film/${name}.bin`, (d) => { if (view) view.depth = d; }).then(() => { drawn = ''; document.documentElement.dataset.views = 'ready'; }).catch((e) => console.warn('film depth:', e)); };   // the opening pictures come first
  const w = new Worker('film-worker.js');
  w.onmessage = ({ data }) => {
    if (data.err) { console.warn('film decode:', data.err); if (avail < beats.length) seekable(url).catch(lost); return; }
    if (data.done) { done = true; document.documentElement.dataset.film = 'ready'; return pump(); }
    slots[data.i] = data.blob; while (slots[avail]) avail++; if (avail >= Math.min(36, beats.length)) maps(); $('load').style.transform = `scaleX(${avail / beats.length})`; if (avail === beats.length) $('load').parentNode.classList.add('off'); pump();
  };
  w.onerror = () => seekable(url).catch(lost); w.postMessage({ url: new URL(url, location.href).href, encoder: new URL('film-encoder.js', location.href).href });
}

track.style.height = `calc(100svh + ${END * BEAT_VH}vh)`; scrollTo(0, 0);
for (const [, label, at] of CHAPTERS) { const b = Object.assign(document.createElement('button'), { type: 'button', textContent: label }); b.onclick = () => jump(at); $('chapters').append(b); }
$('again').onclick = () => jump(0); let w0 = innerWidth; addEventListener('resize', () => { if (innerWidth !== w0 || !matchMedia('(pointer: coarse)').matches) { w0 = innerWidth; resize(); words(beat); } });
resize(); words(0); requestAnimationFrame(frame); document.fonts.load('400 600px Marcellus', '0123456789').then(() => { figures = view?.digits('400 600px Marcellus') ?? []; measure(); words(beat); drawn = ''; }); document.documentElement.dataset.ready = '1';
function lost(e) { console.error(e); $('wait').textContent = 'The film did not load. Reload the page to try again.'; $('wait').classList.add('on'); }
load().catch(lost);
if (new URLSearchParams(location.search).has('debug')) window.film = { set(b) { scrollTo(0, b / END * range()); readGoal(); beat = goal; pace = 0; stop = -1; pump(); words(beat); drawn = ''; }, get beat() { return beat; }, get resting() { return beats.includes(beat); }, get avail() { return avail; }, get cached() { return cache.size; }, END };
