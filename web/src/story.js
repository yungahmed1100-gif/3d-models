import * as THREE from 'three';
import { Stage } from './stage.js';
import { World } from './world.js';
import { BuildUp, BUILT } from './build-up.js';
import { Interior } from './interior.js';
import { makeRail, isClose, BEAT_VH, STOPS, CAPTIONS, RIDE, span } from './rail.js';

const $ = (id) => document.getElementById(id), RAD = Math.PI / 180, WAIT = 5.3;      // hold outside until the rooms have arrived
const track = $('track'), canvas = $('scene'), still = matchMedia('(prefers-reduced-motion: reduce)');
const narrow = () => innerWidth / innerHeight < 1;
let stage, world, build, rail, beat = 0, goal = 0, cssHeight = 0, last = 0, stop = -1;
const rooms = new Interior();
history.scrollRestoration = 'manual';

function fail(text) { const l = $('loading'); l.hidden = false; l.classList.add('failed'); l.textContent = text; document.body.classList.add('static'); }
const night = (b) => span(b, 8, 13.5) * .24 + span(b, 18, 21.5) * .18 + span(b, 28, 29.4) * .44;

function layout(short = rail?.short) {
  rail = makeRail({ aspect: innerWidth / innerHeight, short }); rail.short = short;
  track.style.height = `calc(100svh + ${rail.end * BEAT_VH}vh)`; stage.resize(); pose(beat, true);
}
const scrollRange = () => track.offsetHeight - canvas.offsetHeight;
const readGoal = () => { goal = Math.min(1, Math.max(0, scrollY / scrollRange())) * rail.end; };

const v = [];
function pose(b, force) {
  rail.at(b, v); const [x, y, z, yaw, pitch, fov] = v, c = stage.camera, t = new THREE.Vector3(Math.sin(yaw * RAD) * Math.cos(pitch * RAD), Math.sin(pitch * RAD), -Math.cos(yaw * RAD) * Math.cos(pitch * RAD));
  c.position.set(x, y, z); c.up.set(0, 1, 0); c.lookAt(t.add(c.position));
  const near = isClose(b) && !rail.short ? .07 : 1, f = fov + (narrow() && fov > 45 ? (fov - 45) * .8 : 0);
  if (force || c.near !== near || Math.abs(c.fov - f) > .01) { c.near = near; c.far = 1700; c.fov = f; c.updateProjectionMatrix(); }
  stage.dirty = true;
}

// ---------- overlay ----------
const caps = CAPTIONS.map((c) => ({ ...c, el: document.querySelector(`[data-cap="${c.id}"]`) })), set = (el, text) => { if (el.textContent !== text) el.textContent = text; };
function overlay(b) {
  for (const c of caps) {
    const on = rail.short && c.id === 'end' ? b > 6.2 : b >= c.from && b <= c.to && !(rail.short && b > WAIT); if (c.on === on) continue; c.on = on; c.el.classList.toggle('on', on); c.el.inert = !on;
  }
  const y = b > 32.2 || rail.short && b > BUILT ? 130 : Math.max(0, stage.camera.position.y), up = b < BUILT && build ? build.top(b) : y, h = Math.min(130, up); $('mark').style.transform = `translateY(${((1 - h / 130) * 100).toFixed(2)}%)`;
  set($('height'), `${b < BUILT ? Math.round(h) : Math.round(y)} m`); if (build) set($('count'), b < 1.3 ? 'Podium' : `Level ${build.level(b)}`);
  if (b > 27 && b < 31) set($('floor'), b >= RIDE[1] ? '45' : rooms.ready ? rooms.floorAt(b) : 'G');
  document.documentElement.classList.toggle('night', night(b) > .55); $('skip').hidden = b < .9 || b > rail.end - 1.6;
}

function frame(now) {
  const dt = Math.min(.05, (now - last) / 1000); last = now; readGoal();
  const limit = rooms.ready || rail.short ? rail.end : WAIT, to = Math.min(goal, limit); $('wait').hidden = !(goal > WAIT + .2 && limit === WAIT);
  if (still.matches) {
    const list = rail.short ? [0, 2.6, 4.9, 7] : STOPS.filter((s) => s <= limit || s === 0), near = list.reduce((a, s) => (Math.abs(s - to) < Math.abs(a - to) ? s : a));
    if (near !== stop) { stop = near; beat = near; canvas.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 350 }); apply(); }
  } else if (Math.abs(to - beat) > .0005) {
    const d = (to - beat) * (1 - Math.exp(-5.5 * dt)), cap = 3.2 * dt; beat += Math.max(-cap, Math.min(cap, d)); if (Math.abs(to - beat) < .001) beat = to; apply();
  }
  if (stage.dirty) { stage.renderer.render(stage.scene, stage.camera); stage.dirty = false; }
}
function apply() {
  pose(beat); build.update(beat); if (beat >= BUILT) build.update(BUILT); rooms.update(beat);
  const n = night(beat); if (Math.abs(n - stage.night) > .002 || n === 0) { stage.night = n; stage.applyNight(); world.set(n, stage.scene); }
  overlay(beat);
}
/** move without flying through everything in between */
function jump(b) {
  document.body.classList.add('cut');
  setTimeout(() => { scrollTo({ top: b / rail.end * scrollRange(), behavior: 'instant' }); readGoal(); beat = rooms.ready || rail.short ? goal : Math.min(goal, WAIT); stop = -1; apply(); document.body.classList.remove('cut'); }, still.matches ? 0 : 260);
}

async function start() {
  try { stage = new Stage(canvas, { orbit: false, alpha: false, shadow: narrow() ? 2048 : 4096 }); } catch { fail('This browser cannot show 3D graphics. Try a current version of Chrome, Safari, Edge or Firefox.'); return; }
  world = stage.world = new World(stage.scene); world.set(0, stage.scene); layout(false); scrollTo(0, 0);
  try { await stage.load('models/tower.glb', (p) => { $('loading').querySelector('progress').value = p; }); } catch (e) { console.error(e); fail('The model did not load. Check your connection and reload the page.'); return; }
  build = new BuildUp(stage); build.update(0); stage.applyNight(); overlay(0); $('loading').hidden = true; document.body.classList.add('ready');
  let w = innerWidth; addEventListener('resize', () => { if (innerWidth !== w || !matchMedia('(pointer: coarse)').matches) { w = innerWidth; const k = beat / rail.end; layout(); scrollTo(0, k * scrollRange()); } else stage.resize(); });
  $('skip').onclick = () => jump(rail.end); $('again').onclick = () => jump(0);
  stage.renderer.setAnimationLoop(frame); document.documentElement.dataset.ready = '1';
  const small = innerWidth < 820 || (navigator.deviceMemory && navigator.deviceMemory <= 4);
  try { await rooms.load(`models/interiors${small ? '-small' : ''}.glb`, stage); await document.fonts.ready; rooms.shown = null; rooms.draw('G'); rooms.warm(); rooms.update(beat); document.documentElement.dataset.rooms = '1'; }
  catch (e) { console.error(e); layout(true); document.documentElement.dataset.rooms = 'failed'; }
}
start();
export { stage, rooms };
if (new URLSearchParams(location.search).has('debug')) window.story = { get stage() { return stage; }, get rail() { return rail; }, get beat() { return beat; }, rooms, jump, set(b) { beat = b; apply(); scrollTo(0, b / rail.end * scrollRange()); }, THREE };
