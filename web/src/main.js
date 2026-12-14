import * as THREE from 'three';
import { Stage } from './stage.js';
import { FIRST, TOP, FULL, REFUGE, CUT, ffl, VIEWS, NOTES } from './data.js';

const $ = (id) => document.getElementById(id);
const query = new URLSearchParams(location.search), hash = new URLSearchParams(location.hash.slice(1));
const state = { level: FULL, night: hash.get('night') === '1', notes: !query.has('nonotes'), view: 'overview' };
if (query.has('embed')) document.body.classList.add('embed');

let stage;
try { stage = new Stage($('scene')); } catch { fail('This browser cannot show 3D graphics. Try a current version of Chrome, Safari, Edge or Firefox.'); }
if (stage) start();

function fail(text) { const l = $('loading'); l.hidden = false; l.classList.add('failed'); l.textContent = text; }

async function start() {
  const motion = matchMedia('(prefers-reduced-motion: reduce)'); stage.still = motion.matches;
  motion.addEventListener('change', () => { stage.still = motion.matches; });
  stage.resize(); new ResizeObserver(() => stage.resize()).observe($('scene'));
  const o = framed('overview'); stage.camera.position.set(...o.pos); stage.controls.target.set(...o.target);
  if (state.night) stage.night = stage.nightGoal = 1;
  try { await stage.load($('scene').dataset.model, (p) => { $('loading').querySelector('progress').value = p; }); }
  catch (e) { console.error(e); fail('The model did not load. Check your connection and reload the page.'); return; }
  $('loading').hidden = true;
  buildViews(); buildLevels(); buildNotes(); bindCanvas();
  setNight(state.night); setNotes(state.notes);
  const asked = +hash.get('level'); if (asked >= FIRST && asked <= TOP) setLevel(asked);
  else if (VIEWS[hash.get('view')]) goTo(hash.get('view'));
  else if (!stage.still) { stage.controls.autoRotate = true; stage.controls.autoRotateSpeed = .5; }
  let last = performance.now();
  stage.renderer.setAnimationLoop((now) => { const dt = Math.min(.05, (now - last) / 1000); last = now; if (stage.tick(dt)) placeNotes(); });
  document.documentElement.dataset.ready = '1';
}

/** Views are composed for landscape; step back on narrow screens. */
function framed(id) {
  const v = VIEWS[id], a = stage.camera.aspect, k = Math.max(1, Math.min(1.7, (id === 'overview' ? .85 : 1.25) / a));
  return { target: v.target, pos: v.pos.map((p, i) => v.target[i] + (p - v.target[i]) * k) };
}

function save() {
  const h = new URLSearchParams();
  if (state.level !== FULL) h.set('level', state.level); else if (state.view && state.view !== 'overview') h.set('view', state.view);
  if (state.night) h.set('night', '1');
  history.replaceState(null, '', location.pathname + location.search + (h.size ? `#${h}` : ''));
}

function mark() { for (const b of $('views').children) b.setAttribute('aria-pressed', String(state.level === FULL && b.dataset.view === state.view)); }

function buildViews() {
  for (const [id, v] of Object.entries(VIEWS)) {
    const b = document.createElement('button'); b.type = 'button'; b.textContent = v.label; b.dataset.view = id; b.onclick = () => goTo(id); $('views').append(b);
  }
  mark();
}
function goTo(id) { setLevel(FULL, false); closeCard(); state.view = id; const v = framed(id); stage.fly(v.pos, v.target); mark(); save(); }

// ---------- levels ----------
function buildLevels() {
  const r = $('level'); Object.assign(r, { min: FIRST, max: FULL, step: 1, value: FULL });
  for (let l = FIRST; l <= FULL; l++) {
    const t = document.createElement('i'); t.style.setProperty('--p', (l - FIRST) / (FULL - FIRST));
    if (REFUGE.has(l)) { t.className = 'refuge'; t.textContent = `L${l}`; } else if (l === FULL) { t.className = 'major'; t.textContent = 'Crown'; } else if ((l % 5 === 0 && l !== TOP) || l === FIRST) { t.className = 'major'; t.textContent = `L${l}`; }
    $('ticks').append(t);
  }
  r.oninput = () => setLevel(+r.value); $('whole').onclick = () => goTo('overview'); setLevel(FULL, false);
}
function setLevel(level, move = true) {
  const was = state.level, full = level === FULL; state.level = level; $('level').value = level;
  const h = full ? '130.0' : ffl(level).toFixed(1), kind = full ? 'Whole tower' : REFUGE.has(level) ? 'Refuge floor' : 'Typical floor';
  $('readout').innerHTML = `<b>${full ? 'All' : `L${level}`}</b><span>${kind}</span><span>+${h} m</span>`;
  $('level').setAttribute('aria-valuetext', full ? 'Whole tower' : `Level ${level}, ${kind}, ${h} metres`);
  $('whole').disabled = full; document.body.classList.toggle('cutting', !full);
  stage.setCut(full ? null : ffl(level) + CUT);
  if (move && !full) {
    const c = stage.camera.position, t = stage.controls.target, y = ffl(level) + 1, wide = Math.max(1, Math.min(3, 1.35 / stage.camera.aspect));
    const az = was === FULL ? .42 : Math.atan2(c.x - t.x, c.z - t.z), d = was === FULL ? 66 * wide : Math.max(30, c.distanceTo(t));
    const el = was === FULL ? .86 : Math.asin(THREE.MathUtils.clamp((c.y - t.y) / c.distanceTo(t), .2, .98));
    stage.fly([Math.sin(az) * Math.cos(el) * d, y + Math.sin(el) * d, Math.cos(az) * Math.cos(el) * d], [0, y, 0], was === FULL ? 1.6 : .5);
    closeCard();
  } else if (move && full) { goTo('overview'); return; }
  mark(); placeNotes(); if (move) save();
}

// ---------- notes ----------
const pins = [];
function buildNotes() {
  NOTES.forEach((n, i) => {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'pin'; b.textContent = i + 1; b.setAttribute('aria-label', n.title); b.dataset.title = n.title;
    b.onclick = () => openNote(n, b); $('notes').append(b); pins.push({ b, at: new THREE.Vector3(...n.at), n: new THREE.Vector3(...n.n).normalize() });
  });
  $('card').querySelector('button').onclick = () => { const p = opened; closeCard(); p?.focus(); };
  $('labels').onclick = () => setNotes(!state.notes); $('night').onclick = () => { setNight(!state.night); save(); };
  addEventListener('keydown', (e) => { if (e.key === 'Escape') closeCard(); });
}
let opened = null;
function openNote(n, pin) {
  if (n.level) setLevel(n.level); else { const k = Math.max(1, Math.min(1.6, 1.1 / stage.camera.aspect)); stage.fly(n.pos.map((p, i) => n.target[i] + (p - n.target[i]) * k), n.target); state.view = null; mark(); save(); }
  const c = $('card'); c.querySelector('h2').textContent = n.title; c.querySelector('p').textContent = n.body; c.hidden = false;
  pins.forEach((p) => p.b.classList.toggle('on', p.b === pin)); opened = pin;
}
function closeCard() { $('card').hidden = true; pins.forEach((p) => p.b.classList.remove('on')); opened = null; }
const v = new THREE.Vector3(), d = new THREE.Vector3();
function placeNotes() {
  const { clientWidth: w, clientHeight: h } = $('scene');
  for (const p of pins) {
    const facing = d.subVectors(stage.camera.position, p.at).normalize().dot(p.n) > .12; v.copy(p.at).project(stage.camera);
    const show = state.notes && state.level === FULL && facing && v.z < 1 && Math.abs(v.x) < .98 && Math.abs(v.y) < .96;
    p.b.hidden = !show; if (show) p.b.style.transform = `translate(${((v.x + 1) / 2 * w).toFixed(1)}px, ${((1 - v.y) / 2 * h).toFixed(1)}px)`;
  }
}
function setNotes(on) { state.notes = on; $('labels').setAttribute('aria-pressed', String(on)); if (!on) closeCard(); placeNotes(); }
function setNight(on) { state.night = on; stage.nightGoal = on ? 1 : 0; $('night').setAttribute('aria-pressed', String(on)); document.documentElement.classList.toggle('night', on); }

// ---------- canvas: click a floor, keyboard orbit ----------
function bindCanvas() {
  const c = $('scene'); let down = null;
  c.addEventListener('pointerdown', (e) => { down = [e.clientX, e.clientY, e.timeStamp]; });
  c.addEventListener('pointerup', (e) => {
    if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 5 || e.timeStamp - down[2] > 400 || e.button) return;
    const p = stage.pick(e.clientX, e.clientY); if (!p || Math.abs(p.x) > 21.5 || Math.abs(p.z) > 10.5) return;
    const l = Math.floor((p.y - ffl(FIRST) + .2) / (ffl(FIRST + 1) - ffl(FIRST))) + FIRST; if (l >= FIRST && l <= TOP && l !== state.level) setLevel(l);
  });
  const keys = { ArrowLeft: [-.12, 0], ArrowRight: [.12, 0], ArrowUp: [0, -.08], ArrowDown: [0, .08], '+': [0, 0, .88], '=': [0, 0, .88], '-': [0, 0, 1.14] };
  c.addEventListener('keydown', (e) => { if (keys[e.key]) { e.preventDefault(); stage.orbit(...keys[e.key]); } });
}
