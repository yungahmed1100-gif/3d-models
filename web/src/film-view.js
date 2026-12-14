// Draws the picture for any moment, not only the rendered ones. Each film frame comes with a distance map, so it can be
// laid out as a relief and looked at from a camera slightly further along the path. The two nearest frames are both
// re-projected to the wanted camera and blended, which turns steps between frames into continuous movement.
const RAD = Math.PI / 180;

const RELIEF = `#version 300 es
precision highp float; precision highp sampler2D;
uniform sampler2D depth; uniform ivec2 grid; uniform mat3 turn; uniform vec3 move; uniform vec2 from, to; uniform float near; out vec2 uv; out float far, close;
float at(ivec2 p) { return 1. / max(texelFetch(depth, clamp(p, ivec2(0), grid - 1), 0).r * near, 1.2e-4); }
void main() {
  int row = grid.x + 2; ivec2 p = ivec2(gl_VertexID % row, gl_VertexID / row);
  uv = clamp((vec2(p) - .5) / vec2(grid), 0., 1.); float z = at(p - 1); far = log(z); close = 1. / z; vec2 past = vec2(p.x == 0 ? -.35 : p.x > grid.x ? .35 : 0., p.y == 0 ? .35 : p.y > grid.y ? -.35 : 0.), ndc = vec2(uv.x * 2. - 1., 1. - uv.y * 2.) + past;   // the outermost ring reaches past the picture, so no gap opens at the border
  vec3 v = turn * (vec3(ndc * from, 1.) * z) + move;       // x right, y up, z ahead
  gl_Position = vec4(v.x / to.x, v.y / to.y, v.z - .06, v.z);
}`;
const PIXEL = `#version 300 es
precision highp float; uniform sampler2D picture; uniform vec2 size; uniform float wall; in vec2 uv; in float far, close; layout(location = 0) out vec4 o; layout(location = 1) out float front;
void main() {                                              // trust falls where the relief is stretched over something the frame never saw
  front = clamp(close * wall * .5, 0., 1.);                // above one half: nearer than the lettering
  vec2 dx = dFdx(uv) * size, dy = dFdy(uv) * size; float spread = abs(dx.x * dy.y - dx.y * dy.x), jump = fwidth(far); o = vec4(texture(picture, uv).rgb, clamp(spread * 1.6 - .2, 0., 1.) * clamp(1.15 - jump * 9., 0., 1.) * .996 + .004);
}`;
const FULL = `#version 300 es
out vec2 uv; uniform vec2 cover; void main() { vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); uv = (p - .5) * cover + .5; gl_Position = vec4(p * 2. - 1., 0., 1.); }`;
const BLEND = `#version 300 es
precision highp float; uniform sampler2D a, b; uniform float t; in vec2 uv; out vec4 o;
void main() { vec4 x = texture(a, uv), y = texture(b, uv); float p = x.a * x.a * (1. - t), q = y.a * y.a * t; o = vec4((x.rgb * p + y.rgb * q) / max(p + q, 1e-6), 1.); }`;

const GLYPH = `#version 300 es
uniform vec4 box; out vec2 cell, at; void main() { cell = vec2(gl_VertexID & 1, gl_VertexID >> 1); vec2 p = box.xy + cell * box.zw; at = vec2(p.x, 1. - p.y); gl_Position = vec4(at * 2. - 1., 0., 1.); }`;
const SKY = `#version 300 es
precision highp float; uniform sampler2D type, a, b, na, nb; uniform vec2 cover; uniform float t, roll, strength; uniform vec3 ink; in vec2 cell, at; out vec4 o;
float glyph(float digit, vec2 c) { digit = mod(digit, 10.); return texture(type, (vec2(mod(digit, 5.), floor(digit / 5.)) + clamp(c, .004, .996)) / vec2(5., 2.)).a; }
void main() {                                              // a rolling digit that stands behind whatever is nearer than it
  float y = cell.y + fract(roll), d = floor(roll), g = y < 1. ? glyph(d, vec2(cell.x, y)) : glyph(d + 1., vec2(cell.x, y - 1.)); g *= smoothstep(0., .07, cell.y) * smoothstep(1., .93, cell.y);
  vec2 p = (at - .5) * cover + .5; float x = texture(a, p).a, z = texture(b, p).a, u = x * x * (1. - t), v = z * z * t, n = (texture(na, p).r * u + texture(nb, p).r * v) / max(u + v, 1e-6);
  o = vec4(ink, g * strength * mix(1., .5, smoothstep(.35, .95, cell.y)) * (1. - smoothstep(.485, .515, n)));
}`;

function program(gl, vs, fs) {
  const p = gl.createProgram(); for (const [type, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); gl.attachShader(p, s); }
  gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p) || 'shader');
  const at = {}; for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const { name } = gl.getActiveUniform(p, i); at[name] = gl.getUniformLocation(p, name); } return { p, at };
}
const axes = ([, , , yaw, pitch]) => { const a = yaw * RAD, b = pitch * RAD, sa = Math.sin(a), ca = Math.cos(a), sb = Math.sin(b), cb = Math.cos(b); return [[ca, 0, sa], [-sa * sb, cb, ca * sb], [sa * cb, sb, -ca * cb]]; };  // right, up, ahead
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

/** unpacks film/<name>.bin, one byte map per frame; maps are usable as they arrive, and onStart hands them over early */
export async function readDepth(url, onStart) {
  const res = await fetch(url); if (!res.ok) throw new Error(`depth ${res.status}`); const reader = res.body.pipeThrough(new DecompressionStream('gzip')).getReader();
  let d = null, raw = new Uint8Array(65536), got = 0, size = 0, from = 0;
  for (let k = 0; ;) {
    const { done, value } = await reader.read(); if (done) { if (!d || d.maps.length < d.n) throw new Error('depth file is cut short'); return d; }
    if (got + value.length > raw.length) { const more = new Uint8Array(d ? from + d.n * size : (got + value.length) * 2); more.set(raw.subarray(0, got)); raw = more; } raw.set(value, got); got += value.length;
    if (!d) {
      if (got < 8) continue; const [w, h, n] = new Uint16Array(raw.buffer, 0, 4); if (got < 8 + 4 * n) continue; size = w * h; from = 8 + 4 * n; const all = new Uint8Array(from + n * size); all.set(raw.subarray(0, got)); raw = all;
      d = { w, h, n, near: new Float32Array(raw.buffer, 8, n), maps: [] }; onStart?.(d);
    }
    for (; k < d.n && got >= from + (k + 1) * size; k++) { const m = raw.subarray(from + k * size, from + (k + 1) * size); restore(m, d.w, d.h); d.maps.push(m); if (k % 6 === 5) await new Promise((r) => setTimeout(r)); }
  }
}
function restore(m, w, h) {                                // undo the prediction the packer used
  for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i++) { const l = x ? m[i - 1] : 0, u = y ? m[i - w] : 0, c = x && y ? m[i - w - 1] : 0, p = u + l - c, pl = Math.abs(p - l), pu = Math.abs(p - u), pc = Math.abs(p - c); m[i] = m[i] + (pl <= pu && pl <= pc ? l : pu <= pc ? u : c); }
}

export function makeView(canvas, aspect) {
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, powerPreference: 'high-performance' }); if (!gl) return null;
  const relief = program(gl, RELIEF, PIXEL), blend = program(gl, FULL, BLEND), sky = program(gl, GLYPH, SKY), held = new Map(), sides = [], vao = gl.createVertexArray(); let w = 0, h = 0, depth = null, count = 0, type = null; gl.bindVertexArray(vao);
  const texture = (filter) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, filter); for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE); return t; };
  function size(nw, nh) {                                  // off-screen pictures, one per neighbour
    if (nw === w && nh === h) return; w = nw; h = nh;
    for (let i = 0; i < 2; i++) {
      const s = sides[i] ??= { tex: texture(gl.LINEAR), front: texture(gl.LINEAR), z: gl.createRenderbuffer(), fb: gl.createFramebuffer() }; gl.bindTexture(gl.TEXTURE_2D, s.tex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); gl.bindTexture(gl.TEXTURE_2D, s.front); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, w, h, 0, gl.RED, gl.UNSIGNED_BYTE, null);
      gl.bindRenderbuffer(gl.RENDERBUFFER, s.z); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h); gl.bindFramebuffer(gl.FRAMEBUFFER, s.fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, s.tex, 0); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT1, gl.TEXTURE_2D, s.front, 0); gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, s.z);
    }
  }
  function load(i, bitmap) {                               // the few frames in use live on the graphics card
    let t = held.get(i); if (t) { held.delete(i); held.set(i, t); return t; }
    if (held.size >= 6) { const [k, v] = held.entries().next().value; held.delete(k); t = v; } else t = { pic: texture(gl.LINEAR), map: texture(gl.NEAREST) };
    gl.bindTexture(gl.TEXTURE_2D, t.pic); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, bitmap); t.w = bitmap.width; t.h = bitmap.height; t.ready = false; held.set(i, t); return t;
  }
  function side(s, i, bitmap, eye, pose, wall) {
    const tex = load(i, bitmap), g = relief.at, A = axes(eye), B = axes(pose), d = [eye[0] - pose[0], eye[1] - pose[1], eye[2] - pose[2]], ta = Math.tan(eye[5] * RAD / 2), tb = Math.tan(pose[5] * RAD / 2);
    if (!tex.ready) { gl.bindTexture(gl.TEXTURE_2D, tex.map); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, depth.w, depth.h, 0, gl.RED, gl.UNSIGNED_BYTE, depth.maps[i]); tex.ready = true; }
    gl.bindFramebuffer(gl.FRAMEBUFFER, s.fb); gl.viewport(0, 0, w, h); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex.pic); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, tex.map); gl.activeTexture(gl.TEXTURE0);
    gl.uniform2f(g.size, w, h); gl.uniform1f(g.near, depth.near[i]); gl.uniform1f(g.wall, wall); gl.uniform2f(g.from, ta * aspect, ta); gl.uniform2f(g.to, tb * aspect, tb); gl.uniform3f(g.move, dot(d, B[0]), dot(d, B[1]), dot(d, B[2]));
    gl.uniformMatrix3fv(g.turn, false, A.flatMap((a) => B.map((b) => dot(a, b)))); gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_INT, 0);
  }
  /** a and b: { i, bitmap, eye }; pose: the camera wanted; t: how far from a to b; sign: the height counter, if it is in view */
  function draw(a, b, pose, t, sign) {
    if (sign && type && depth?.maps[a.i]) { b ??= a; pose ??= a.eye; } else sign = null;
    const long = Math.min(a.bitmap.width, Math.round(Math.max(canvas.width, canvas.height * aspect))); size(long, Math.round(long / aspect)); const cw = canvas.width / canvas.height / aspect, warp = b && depth?.maps[a.i] && depth.maps[b.i] && (sign || t > .004 && t < .996), wall = sign?.wall ?? 1;
    let ta, tb;
    if (warp) {
      gl.useProgram(relief.p); gl.uniform1i(relief.at.picture, 0); gl.uniform1i(relief.at.depth, 1); gl.uniform2i(relief.at.grid, depth.w, depth.h); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LESS); side(sides[0], a.i, a.bitmap, a.eye, pose, wall); side(sides[1], b.i, b.bitmap, b.eye, pose, wall); gl.disable(gl.DEPTH_TEST); ta = sides[0].tex; tb = sides[1].tex;
    } else { const one = b && t >= .5 ? b : a; ta = tb = load(one.i, one.bitmap).pic; }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, canvas.width, canvas.height); gl.useProgram(blend.p); const g = blend.at; gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, tb); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, ta);
    const flip = warp ? 1 : -1; gl.uniform1i(g.a, 0); gl.uniform1i(g.b, 1); gl.uniform1f(g.t, t); gl.uniform2f(g.cover, Math.min(1, cw), Math.min(1, 1 / cw) * flip); gl.drawArrays(gl.TRIANGLES, 0, 3); if (sign && warp) counter(sign, t, cw);
  }
  function counter({ cells, ink }, t, cw) {
    gl.useProgram(sky.p); const g = sky.at; [type, sides[0].tex, sides[1].tex, sides[0].front, sides[1].front].forEach((x, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, x); }); ['type', 'a', 'b', 'na', 'nb'].forEach((k, i) => gl.uniform1i(g[k], i)); gl.activeTexture(gl.TEXTURE0);
    gl.uniform1f(g.t, t); gl.uniform2f(g.cover, Math.min(1, cw), Math.min(1, 1 / cw)); gl.uniform3f(g.ink, ...ink); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    for (const c of cells) if (c.strength > .003) { gl.uniform4f(g.box, c.x, c.y, c.w, c.h); gl.uniform1f(g.roll, c.roll); gl.uniform1f(g.strength, c.strength); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); } gl.disable(gl.BLEND);
  }
  /** the ten digits, drawn once; returns how wide each one is, as a share of its cell */
  function digits(font) {
    const c = new OffscreenCanvas(2800, 1400), k = c.getContext('2d'); k.font = font; k.textAlign = 'center'; k.fillStyle = '#fff'; const wide = []; for (let d = 0; d < 10; d++) { const m = k.measureText(String(d)); wide.push(m.width / 560); const x = (d % 5) * 560 + 280, y = (d / 5 | 0) * 700; k.fillText(String(d), x, y + 350 + (m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2); }
    type = texture(gl.LINEAR); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, c); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); return wide;
  }
  function relay(d) {                                      // two triangles between every four neighbouring points
    const row = d.w + 2, out = new Uint32Array((d.w + 1) * (d.h + 1) * 6); let n = 0; for (let y = 0; y <= d.h; y++) for (let x = 0; x <= d.w; x++) { const a = y * row + x; out[n++] = a; out[n++] = a + 1; out[n++] = a + row + 1; out[n++] = a; out[n++] = a + row + 1; out[n++] = a + row; }
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, out, gl.STATIC_DRAW); count = n; depth = d;
  }
  return { draw, digits, get lost() { return gl.isContextLost(); }, has(i) { return !!depth?.maps[i]; }, set depth(d) { relay(d); } };
}
