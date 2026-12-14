import { makeRail, lift, span, BEAT_VH, STOPS, CAPTIONS, RIDE } from './rail.js';

const $ = (id) => document.getElementById(id), clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const track = $('track'), canvas = $('film'), g = canvas.getContext('2d', { alpha: false }), still = matchMedia('(prefers-reduced-motion: reduce)'), END = makeRail().end;
const tall = innerWidth / innerHeight < .8, small = Math.min(innerWidth, innerHeight) < 700, CAP = small ? 40 : 84, AHEAD = small ? 14 : 28;
const CHAPTERS = [['rise', 'The rise', 0], ['terrace', 'Terrace', 8.1], ['apartment', 'Residence', 12.1], ['refuge', 'Refuge', 16.6], ['lobby', 'Arrival hall', 23.2], ['lift', 'Ascent', 28.3], ['end', 'Evening', END]];
history.scrollRestoration = 'manual';

let film = null, beats = [], shift = [], slots = [], avail = 0, done = false, video = null, beat = 0, goal = 0, last = 0, stop = -1, shown = -1, drawn = '', scale = 1;
const cache = new Map(), flying = new Set();
const range = () => track.offsetHeight - innerHeight, readGoal = () => { goal = clamp(scrollY / range(), 0, 1) * END; };

/** story time -> fractional frame number (frames are denser where the picture moves fast) */
function frameAt(b) { if (beats.length < 2) return 0; let lo = 0, hi = beats.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (beats[m] <= b) lo = m; else hi = m; } return lo + clamp((b - beats[lo]) / (beats[hi] - beats[lo] || 1), 0, 1); }

// ---------- picture ----------
function wanted() {
  const n = avail, cur = Math.round(frameAt(beat)), to = Math.round(frameAt(goal)), dir = to < cur ? -1 : 1, list = new Set(), add = (i) => { if (i >= 0 && i < n && list.size < CAP - 6) list.add(i); };
  add(cur); add(cur + 1); for (let i = cur; i !== to + dir; i += dir) add(i); for (let k = 1; k <= AHEAD; k++) add(to + dir * k); for (let k = 1; k <= 4; k++) add(cur - dir * k); return list;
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
  if (!beats.length) return; const f = frameAt(beat), i = Math.floor(f), mix = f - i, soft = (shift[i + 1] ?? 1) < 2.2, at = soft ? i : Math.round(f), key = `${at}|${soft ? Math.round(mix * 16) : 0}`; if (key === drawn) return;
  let a = cache.get(at); if (!a) { let best = Infinity; for (const [k, v] of cache) if (Math.abs(k - at) < best) { best = Math.abs(k - at); a = v; } if (!a || best > 6) return; paint(a, a.width, a.height); return; }
  paint(a, a.width, a.height); const b = soft && mix > .03 ? cache.get(i + 1) : null; if (b) paint(b, b.width, b.height, mix); g.globalAlpha = 1; shown = at; drawn = soft && mix > .03 && !b ? '' : key; canvas.classList.add('on');
}
function resize() { const r = Math.min(devicePixelRatio, small ? 2 : 1.5); canvas.width = Math.round(innerWidth * r); canvas.height = Math.round(canvas.clientHeight * r); drawn = ''; draw(); }

// ---------- words ----------
const caps = CAPTIONS.map((c) => ({ ...c, el: document.querySelector(`[data-cap="${c.id}"]`) })), set = (el, t) => { if (el.textContent !== t) el.textContent = t; };
function words(b) {
  for (const c of caps) { const on = b >= c.from && b <= c.to; if (c.on === on) continue; c.on = on; c.el.classList.toggle('on', on); c.el.inert = !on; }
  set($('count'), b < 1.3 ? 'Podium' : `Level ${Math.min(45, 13 + Math.floor((b - 1.25) / (2.6 / 33)))}`); if (b > 27 && b < 31) set($('floor'), b >= RIDE[1] ? '45' : lift(b) < 2 ? 'G' : String(Math.min(45, Math.round(lift(b) / 112.84 * 44) + 1)));
  let now = 0; const line = $('chapters'); CHAPTERS.forEach(([, , at], i) => { if (b >= at - 1.4) now = i; }); for (const [i, el] of [...$('chapters').children].entries()) { if (i === now) el.setAttribute('aria-current', 'step'); else el.removeAttribute('aria-current'); }
  if (now !== line.now) { line.now = now; const el = line.children[now]; line.scrollTo({ left: el.offsetLeft - (line.clientWidth - el.offsetWidth) / 2, behavior: still.matches ? 'auto' : 'smooth' }); }
  $('bar').style.transform = `scaleX(${(b / END).toFixed(4)})`;
}

// ---------- loop ----------
function frame(now) {
  requestAnimationFrame(frame); const dt = Math.min(.05, (now - last) / 1000); last = now; readGoal();
  const limit = done || video ? END : avail > 3 ? beats[avail - 2] : 0, to = Math.min(goal, limit); $('wait').classList.toggle('on', goal > limit + .25 && !!film);
  if (still.matches) { const s = STOPS.filter((x) => x <= limit + .01).reduce((a, x) => (Math.abs(x - to) < Math.abs(a - to) ? x : a), 0); if (s !== stop) { stop = beat = s; canvas.animate([{ opacity: 0 }, { opacity: 1 }], 350); pump(); words(beat); } }
  else if (Math.abs(to - beat) > .0004) { const d = (to - beat) * (1 - Math.exp(-5 * dt)); beat += clamp(d, -3 * dt, 3 * dt); if (Math.abs(to - beat) < .0008) beat = to; if (!video) pump(); words(beat); }
  if (video && !video.seeking) { const t = frameAt(beat) / 24; if (Math.abs(video.currentTime - t) > .02) video.currentTime = t; }
  draw();
}
function jump(b) { document.body.classList.add('cut'); setTimeout(() => { scrollTo({ top: b / END * range(), behavior: 'instant' }); readGoal(); beat = Math.min(goal, done || video ? END : beats[Math.max(0, avail - 2)] ?? 0); stop = -1; drawn = ''; pump(); words(beat); setTimeout(() => document.body.classList.remove('cut'), 120); }, still.matches ? 0 : 320); }

// ---------- loading ----------
async function seekable(url) {                            // browsers without WebCodecs scrub a plain video; held in memory so every seek is instant
  $('wait').classList.add('on'); const blob = await (await fetch(url)).blob(); $('wait').classList.remove('on'); $('load').parentNode.classList.add('off');
  video = Object.assign(document.createElement('video'), { src: URL.createObjectURL(blob), muted: true, playsInline: true, preload: 'auto' }); video.onseeked = video.onloadeddata = draw; video.onerror = () => { $('wait').textContent = 'The film did not load. Reload the page to try again.'; $('wait').classList.add('on'); video = null; done = false; avail = 0; };
  video.load(); document.documentElement.dataset.film = 'video';
}
async function load() {
  const name = tall ? 'tower-tall' : 'tower'; film = await (await fetch(`film/${name}.json`)).json(); beats = film.beats; shift = film.shift; const url = `film/${name}.mp4`;
  if (!('VideoDecoder' in window)) return seekable(url);
  const w = new Worker('film-worker.js');
  w.onmessage = ({ data }) => {
    if (data.err) { console.warn('film decode:', data.err); if (avail < beats.length) seekable(url).catch(lost); return; }
    if (data.done) { done = true; document.documentElement.dataset.film = 'ready'; return pump(); }
    slots[data.i] = data.blob; while (slots[avail]) avail++; $('load').style.transform = `scaleX(${avail / beats.length})`; if (avail === beats.length) $('load').parentNode.classList.add('off'); pump();
  };
  w.onerror = () => seekable(url).catch(lost); w.postMessage({ url: new URL(url, location.href).href, encoder: new URL('film-encoder.js', location.href).href });
}

track.style.height = `calc(100svh + ${END * BEAT_VH}vh)`; scrollTo(0, 0);
for (const [, label, at] of CHAPTERS) { const b = Object.assign(document.createElement('button'), { type: 'button', textContent: label }); b.onclick = () => jump(at); $('chapters').append(b); }
$('again').onclick = () => jump(0); let w0 = innerWidth; addEventListener('resize', () => { if (innerWidth !== w0 || !matchMedia('(pointer: coarse)').matches) { w0 = innerWidth; resize(); } });
resize(); words(0); requestAnimationFrame(frame); document.documentElement.dataset.ready = '1';
function lost(e) { console.error(e); $('wait').textContent = 'The film did not load. Reload the page to try again.'; $('wait').classList.add('on'); }
load().catch(lost);
if (new URLSearchParams(location.search).has('debug')) window.film = { set(b) { scrollTo(0, b / END * range()); readGoal(); beat = goal; stop = -1; pump(); words(beat); drawn = ''; }, get beat() { return beat; }, get avail() { return avail; }, get cached() { return cache.size; }, END };
