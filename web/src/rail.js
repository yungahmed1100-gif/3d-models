// Camera path for the scroll story. Time is in "beats"; one beat is BEAT_VH of scrolling.
// Positions: x east, y up, z south (metres). yaw 0 looks north and grows clockwise; it is never wrapped, so spins are explicit.
import { ffl } from './data.js';

export const BEAT_VH = 62;
const L45 = ffl(45), L40 = ffl(40), EYE = 1.62, RAD = Math.PI / 180;

// [beat, azimuth (0 = south, 90 = east), elevation, radius, target height, fov]
const RISE = [[0, -34, 13, 150, 12, 35], [1.6, -20, 12, 178, 30, 35], [3.2, 0, 10, 238, 50, 35], [4.5, 24, 8, 268, 62, 35], [5.1, 32, 9, 232, 74, 35]];
const SPIN = [[32.3, 190, 5, 30, L45 - 2, 46], [32.8, 250, 6, 52, 105, 42], [33.4, 400, 7, 104, 90, 38], [34, 590, 9, 180, 72, 35], [34.6, 712, 11, 252, 61, 35], [35.2, 746, 12, 284, 59, 35]];
const END = 35.9;

// [beat, x, y, z, yaw, pitch, fov]
const WALK = [
  [5.9, 58, 131, 62, -43, -6, 36], [6.7, 27, 123, 19, -47, -2, 42], [7.2, 21.2, 121.2, 10.2, -52, -2, 47],
  // roof terrace
  [7.75, 17.4, 117.9, 4.2, -44, 14, 54], [8.2, 15.7, 117.5, 4.3, 12, 4, 56], [8.8, 17.2, 117.55, 4.6, 82, -4, 56],
  [9.2, 19.4, 118.4, 7.0, 130, -8, 52], [9.7, 21.2, 117.7, 12.6, 200, -12, 50], [10.2, 18.8, 115.7, 15.0, 288, -7, 50], [10.7, 15.3, L45 + 1.8, 11.4, 350, -3, 54],
  // apartment, level 45
  [11.1, 14.95, L45 + 1.68, 7.5, 350, -3, 58], [11.5, 14.95, L45 + EYE, 4.8, 296, -6, 60], [12.1, 15.0, L45 + EYE, 2.4, 258, -7, 60],
  [12.8, 14.9, L45 + EYE, -.3, 296, -6, 60], [13.4, 14.8, L45 + EYE, -3.0, 342, -4, 60], [13.9, 14.95, L45 + 1.68, -6.6, 360, -4, 56],
  // down the north facade
  [14.3, 15.0, L45 + 1.5, -10.6, 352, -10, 50], [14.8, 17.0, 109, -15.0, 284, -13, 48], [15.3, 16.2, 102.4, -15.4, 205, -10, 50], [15.8, 14.8, L40 + 1.8, -11.4, 181, -4, 54],
  // refuge floor, level 40
  [16.2, 14.7, L40 + 1.66, -7.3, 182, -3, 58], [16.8, 14.4, L40 + EYE, -2.6, 216, -5, 60], [17.4, 14.4, L40 + EYE, 2.2, 202, -3, 60], [17.9, 14.7, L40 + 1.66, 6.9, 181, -5, 56],
  // down beside the ribs
  [18.4, 15.4, L40 + 1, 12.6, 200, -16, 48], [19.1, 22, 76, 31, 306, -8, 42], [20.2, 14, 34, 43, 332, 1, 40], [21, 4.5, 10, 38, 351, 2, 42], [21.7, .5, 2.4, 26, 359, 4, 46],
  // entrance lobby
  [22.3, 0, 1.9, 16.2, 360, 7, 52], [22.8, 0, 1.75, 11.6, 360, 19, 58], [23.4, -.1, 1.7, 9.2, 352, 22, 62], [24.1, -.2, 1.66, 6.4, 306, 0, 62], [24.7, -.1, 1.65, 3.8, 372, 2, 60], [25.2, 0, 1.64, .6, 372, 0, 60],
  // lift: in, turn round, ride, back out
  [25.7, .05, 1.62, -1.0, 420, -1, 62], [26.2, 1.1, 1.62, -1.43, 450, -1, 64], [26.8, 3.2, 1.62, -1.43, 452, -1, 66], [27.3, 3.85, 1.62, -1.43, 560, 0, 68], [27.7, 4.1, 1.62, -1.43, 630, 1, 68],
  [29.8, 4.1, 1.62, -1.43, 630, 1, 68], [30.3, 2.9, 1.62, -1.43, 630, 0, 66], [30.75, 1.1, 1.64, -1.75, 596, -1, 64], [31.15, .6, 1.66, -3.6, 548, -2, 62], [31.5, .575, 1.68, -6.4, 540, -2, 60], [31.8, .575, 1.8, -9.4, 540, -2, 56],
];
export const RIDE = [27.95, 29.55];                 // the cab travels from the lobby to level 45
export const smooth = (t) => { t = Math.min(1, Math.max(0, t)); return t * t * (3 - 2 * t); };
export const span = (b, a, z) => smooth((b - a) / (z - a));
export const lift = (b) => { const t = Math.min(1, Math.max(0, (b - RIDE[0]) / (RIDE[1] - RIDE[0]))); return smooth(smooth(t) * .35 + t * .65) * L45; };

/** shape-preserving cubic through keyed rows: no overshoot, so the camera stays inside its lane */
function curve(rows) {
  const n = rows.length, m = rows[0].length - 1, t = rows.map((r) => r[0]), slope = rows.map(() => new Float64Array(m));
  for (let c = 0; c < m; c++) {
    const d = []; for (let i = 0; i < n - 1; i++) d.push((rows[i + 1][c + 1] - rows[i][c + 1]) / (t[i + 1] - t[i]));
    for (let i = 1; i < n - 1; i++) {
      if (d[i - 1] * d[i] <= 0) continue;
      const h0 = t[i] - t[i - 1], h1 = t[i + 1] - t[i], w0 = 2 * h1 + h0, w1 = h1 + 2 * h0; slope[i][c] = (w0 + w1) / (w0 / d[i - 1] + w1 / d[i]);
    }
  }
  return (b, out = []) => {
    b = Math.min(t[n - 1], Math.max(t[0], b)); let i = 0; while (i < n - 2 && b > t[i + 1]) i++;
    const h = t[i + 1] - t[i], u = (b - t[i]) / h, u2 = u * u, u3 = u2 * u;
    for (let c = 0; c < m; c++) out[c] = (2 * u3 - 3 * u2 + 1) * rows[i][c + 1] + (u3 - 2 * u2 + u) * h * slope[i][c] + (3 * u2 - 2 * u3) * rows[i + 1][c + 1] + (u3 - u2) * h * slope[i + 1][c];
    return out;
  };
}
/** turn an orbit into ordinary walk keys; `far` steps back on narrow screens */
function orbitKeys(rows, yaw0, far) {
  const f = curve(rows), keys = [], from = rows[0][0], to = rows.at(-1)[0], n = Math.round((to - from) / .05);
  for (let k = 0; k <= n; k++) {
    const b = from + (to - from) * k / n, [az, el, r0, ty, fov] = f(b), r = r0 < 100 ? r0 : 100 + (r0 - 100) * far, a = az * RAD, e = el * RAD;
    keys.push([b, r * Math.sin(a) * Math.cos(e), ty + r * Math.sin(e), r * Math.cos(a) * Math.cos(e), yaw0 - az, -el, fov]);
  }
  return keys;
}
export function makeRail({ aspect = 1.6, short = false } = {}) {
  const far = aspect < 1 ? 1.75 : 1;
  if (short) { const s = curve(orbitKeys([...RISE.slice(0, 4), [6.4, 26, 12, 284, 59, 35]], 0, far)); return { end: 7, at: s }; }
  const walk = WALK.map((k) => (k[0] >= 29.8 ? [k[0], k[1], k[2] + L45, ...k.slice(3)] : k)), ride = walk.findIndex((k) => k[0] === 27.7);
  const up = []; for (let b = RIDE[0]; b <= RIDE[1] + 1e-6; b += .05) { const k = walk[ride]; up.push([b, k[1], k[2] + lift(b), ...k.slice(3)]); }
  const keys = [...orbitKeys(RISE, 0, far), ...walk.slice(0, ride + 1), ...up, ...walk.slice(ride + 1), ...orbitKeys(SPIN, 720, far)];
  const last = keys.at(-1); keys.push([END, ...last.slice(1)]);
  return { end: END, at: curve(keys) };
}
/** indoors (and on the terrace) things come close, so the near plane moves in */
export const isClose = (b) => (b > 7 && b < 18.2) || (b > 21.8 && b < 32.2);

export const STOPS = [0, 2.6, 4.9, 8.1, 12.1, 16.8, 24.1, 28.6, 35.9];      // reduced motion steps through these
export const CAPTIONS = [
  { id: 'intro', from: -1, to: .75 }, { id: 'build', from: 1.3, to: 4.5 }, { id: 'terrace', from: 7.4, to: 9.1 }, { id: 'apartment', from: 11.2, to: 13.7 },
  { id: 'refuge', from: 16.1, to: 17.8 }, { id: 'lobby', from: 22.6, to: 25.1 }, { id: 'lift', from: 27.8, to: 29.7 }, { id: 'end', from: 34.7, to: 99 },
];
