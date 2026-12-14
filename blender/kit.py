"""Mesh, texture and material helpers for the tower build."""
import bpy, math, random
import numpy as np

def smooth(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t

class MB:
    """Accumulates polygons, then bakes them into one multi-material mesh."""
    def __init__(self): self.v, self.f, self.m, self.uv, self.s = [], [], [], [], []
    def face(self, pts, mat, uv=None, sm=False):
        i = len(self.v); self.v += [tuple(p) for p in pts]
        self.f.append(tuple(range(i, i + len(pts)))); self.m.append(mat); self.uv.append(uv); self.s.append(sm)
    def grid(self, rows, mat, uvf=None, sm=True, closed=False):
        i0, n = len(self.v), len(rows[0])
        for r in rows: self.v += [tuple(p) for p in r]
        for a in range(len(rows) - 1):
            for b in range(n if closed else n - 1):
                c = (b + 1) % n
                q = (i0 + a*n + b, i0 + a*n + c, i0 + (a+1)*n + c, i0 + (a+1)*n + b)
                self.f.append(q); self.m.append(mat); self.s.append(sm)
                self.uv.append([uvf(a, b), uvf(a, b+1), uvf(a+1, b+1), uvf(a+1, b)] if uvf else None)
    def box(self, x0, x1, y0, y1, z0, z1, mat, bottom=True):
        a = [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
        self.prism(a, z0, z1, mat, bottom=bottom)
    def prism(self, o, z0, z1, side, top=None, bottom=True):
        """o: CCW outline"""
        n = len(o)
        for i in range(n):
            p, q = o[i], o[(i+1) % n]
            self.face([(*p,z0),(*q,z0),(*q,z1),(*p,z1)], side)
        self.face([(*p, z1) for p in o], top or side)
        if bottom: self.face([(*p, z0) for p in reversed(o)], side)
    def bar(self, p, q, w, d, mat):
        """horizontal bar between 2D-aligned points p,q (same z), w across, d tall (down from z)"""
        dx, dy = q[0]-p[0], q[1]-p[1]; L = math.hypot(dx, dy) or 1
        nx, ny = -dy/L*w/2, dx/L*w/2
        o = [(p[0]-nx,p[1]-ny),(q[0]-nx,q[1]-ny),(q[0]+nx,q[1]+ny),(p[0]+nx,p[1]+ny)]
        self.prism(o, p[2]-d, p[2], mat)
    def sweep_xz(self, pts, w, d, mat, sm=False, taper=None):
        """rect section swept along pts (x,y,z): w in the XZ plane, d back along +Y"""
        rows = []
        for i, p in enumerate(pts):
            a, b = pts[max(i-1,0)], pts[min(i+1,len(pts)-1)]
            tx, tz = b[0]-a[0], b[2]-a[2]; L = math.hypot(tx, tz) or 1
            ww = w*(taper[i] if taper else 1); nx, nz = tz/L*ww/2, -tx/L*ww/2
            rows.append([(p[0]-nx,p[1],p[2]-nz),(p[0]+nx,p[1],p[2]+nz),(p[0]+nx,p[1]+d,p[2]+nz),(p[0]-nx,p[1]+d,p[2]-nz)])
        for r, s in zip(rows, rows[1:]):
            for j in range(4):
                k = (j+1) % 4; self.face([r[j], r[k], s[k], s[j]], mat, sm=False)
        self.face(list(reversed(rows[0])), mat); self.face(rows[-1], mat)
    def mirrored(self, ax):
        o = MB(); s = [1,1,1]; s[ax] = -1; n = 0
        o.v = [(v[0]*s[0], v[1]*s[1], v[2]*s[2]) for v in self.v]
        o.f = [tuple(reversed(f)) for f in self.f]; o.m = list(self.m); o.s = list(self.s)
        o.uv = [list(reversed(u)) if u else None for u in self.uv]; return o
    def add(self, o, dx=0, dy=0, dz=0, rot=0, sc=1.0, scz=None):
        i = len(self.v); c, s = math.cos(rot)*sc, math.sin(rot)*sc; scz = sc if scz is None else scz
        self.v += [(v[0]*c - v[1]*s + dx, v[0]*s + v[1]*c + dy, v[2]*scz + dz) for v in o.v]
        self.f += [tuple(k+i for k in f) for f in o.f]; self.m += o.m; self.uv += o.uv; self.s += o.s
        return self
    def sym(self, ax): self.add(self.mirrored(ax)); return self
    def mesh(self, name, M):
        used = sorted(set(self.m)); idx = {k: i for i, k in enumerate(used)}
        me = bpy.data.meshes.new(name); me.from_pydata(self.v, [], self.f)
        for k in used: me.materials.append(M[k])
        me.polygons.foreach_set("material_index", [idx[k] for k in self.m])
        me.polygons.foreach_set("use_smooth", self.s)
        u = me.uv_layers.new(name="UVMap"); flat = np.zeros((len(me.loops), 2), np.float32); li = 0
        for f, uv in zip(self.f, self.uv):
            if uv: flat[li:li+len(f)] = uv
            li += len(f)
        u.data.foreach_set("uv", flat.ravel()); me.update(); return me

def rounded(x0, x1, y0, y1, r, n=8):
    """CCW rounded rectangle"""
    o = []
    for cx, cy, a0 in ((x1-r,y0+r,-90),(x1-r,y1-r,0),(x0+r,y1-r,90),(x0+r,y0+r,180)):
        o += [(cx + r*math.cos(math.radians(a0+90*i/n)), cy + r*math.sin(math.radians(a0+90*i/n))) for i in range(n+1)]
    return o

def resample(path, step):
    """split a polyline so no segment exceeds step; keeps corners"""
    out = [path[0]]
    for p, q in zip(path, path[1:]):
        n = max(1, round(math.dist(p, q) / step))
        out += [(lerp(p[0],q[0],i/n), lerp(p[1],q[1],i/n)) for i in range(1, n+1)]
    return out

def even(path, step):
    """evenly spaced points by arc length, so curved corners get full-width modules"""
    d = [0]
    for p, q in zip(path, path[1:]): d.append(d[-1] + math.dist(p, q))
    n = max(1, round(d[-1]/step)); out = []; j = 0
    for i in range(n+1):
        s = d[-1]*i/n
        while j < len(path)-2 and d[j+1] < s: j += 1
        t = (s-d[j])/((d[j+1]-d[j]) or 1); out.append((lerp(path[j][0],path[j+1][0],t), lerp(path[j][1],path[j+1][1],t)))
    return out

# ---------- textures ----------
def image(name, arr, folder, color=True):
    h, w = arr.shape[:2]; old = bpy.data.images.get(name)
    if old: bpy.data.images.remove(old)
    im = bpy.data.images.new(name, w, h, alpha=False)
    if not color: im.colorspace_settings.name = "Non-Color"
    px = np.ones((h, w, 4), np.float32); px[..., :3] = np.clip(arr, 0, 1)
    im.pixels.foreach_set(px[::-1].ravel()); im.filepath_raw = f"{folder}/{name}.png"; im.file_format = "PNG"
    im.save(); im.pack(); return im

def window_atlas(folder, cw=128, ch=192):
    """8x4 cells: rows 0-2 apartment windows, row 3 central curtain wall. Returns base, emission."""
    rng = np.random.default_rng(7); W, Hh = 8*cw, 4*ch
    base = np.zeros((Hh, W, 3)); em = np.zeros((Hh, W, 3))
    yy = np.linspace(0, 1, ch)[:, None]; xx = np.linspace(0, 1, cw)[None, :]
    for r in range(4):
        for c in range(8):
            k = rng.random()
            if r < 3:
                top, bot = np.array([.40,.51,.59]), np.array([.12,.18,.23])
            else:
                top, bot = np.array([.60,.78,.92]), np.array([.34,.53,.71])
            t = (yy + .10*(xx-.5) + (k-.5)*(.35 if r < 3 else .22))[..., None]
            cell = top*(1-np.clip(t,0,1)) + bot*np.clip(t,0,1)
            glare = 1/(1+np.exp(-((xx + yy*.35) - (.45+k*.6))/.015))[..., None]*(.045 if r < 3 else .025)
            cell = np.broadcast_to(cell, (ch, cw, 3)) + glare
            lit = np.zeros((ch, cw, 3)); on = rng.random() < (.55 if r < 3 else .8)
            tone = np.array([1.0,.74,.44]) if rng.random() < .75 else np.array([.95,.86,.72])
            if r == 3: tone = np.array([.80,.88,1.0])
            if on:
                g = (.35 + .65*np.exp(-((yy-.15)/.5)**2))*(.75+.25*np.cos((xx-.5)*3))
                lit = g[..., None]*tone*(.5+.5*rng.random())
            if r < 3 and rng.random() < .6:          # curtains
                w = int(cw*(.15+.3*rng.random())); fold = .93+.07*np.sin(np.arange(w)*.9)[None, :, None]
                s = slice(0, w) if rng.random() < .5 else slice(cw-w, cw)
                cell = cell.copy(); cell[:, s] = cell[:, s]*.45 + np.array([.80,.78,.73])*fold*.5
                lit[:, s] *= .8
            base[r*ch:(r+1)*ch, c*cw:(c+1)*cw] = cell; em[r*ch:(r+1)*ch, c*cw:(c+1)*cw] = lit
    return image("glass_base", base, folder), image("glass_night", em, folder)

def cell_uv(r, c, flip=False):
    e = .004; u0, u1 = c/8+e, (c+1)/8-e; v1, v0 = 1-r/4-e, 1-(r+1)/4+e
    if flip: u0, u1 = u1, u0
    return [(u0,v0),(u1,v0),(u1,v1),(u0,v1)]

def screen_tex(folder, n=256):
    """diamond parametric screen, tiles every 2 m"""
    y, x = np.mgrid[0:n, 0:n]/n; a = np.abs(((x*4+y*2) % 1)-.5); b = np.abs(((x*4-y*2) % 1)-.5)
    hole = np.clip((np.minimum(.5-a, .5-b)-.13)/.05, 0, 1)[..., None]
    metal = np.array([.56,.55,.54]); base = metal*(1-hole) + np.array([.17,.17,.18])*hole
    return image("screen_base", base, folder), image("screen_night", hole*np.array([1,.80,.52]), folder)

def stone_tex(folder, n=512):
    rng = np.random.default_rng(3); acc = np.zeros((n, n))
    for o in (4, 8, 16, 32, 64, 128):
        g = rng.random((o, o)); g = np.pad(g, ((0,1),(0,1)), mode="wrap"); t = np.linspace(0, o, n, endpoint=False)
        i = t.astype(int); f = t-i; f = f*f*(3-2*f); fy, fx = f[:, None], f[None, :]
        acc += ((g[i][:, i]*(1-fx)+g[i][:, i+1]*fx)*(1-fy)+(g[i+1][:, i]*(1-fx)+g[i+1][:, i+1]*fx)*fy)/o**.55
    acc = (acc-acc.min())/np.ptp(acc); c = np.array([.80,.765,.71])*(.90+.16*acc[..., None])
    j = np.zeros((n, n)); j[:3] = 1; j[n//2:n//2+3] = 1; j[:n//2, :3] = 1; j[n//2:, n//2:n//2+3] = 1
    return image("stone_base", c*(1-.22*j[..., None]), folder)

# ---------- materials ----------
def material(name, col, rough=.5, metal=0.0, tex=None, emis=None, emis_col=None, emis_str=0.0, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    for n in [n for n in nt.nodes if n.type not in ("BSDF_PRINCIPLED", "OUTPUT_MATERIAL")]: nt.nodes.remove(n)
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Alpha"].default_value = alpha
    m.diffuse_color = (*col, alpha); m.use_backface_culling = False
    if alpha < 1 and hasattr(m, "surface_render_method"): m.surface_render_method = "BLENDED"
    def img(i, sock):
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = i; nt.links.new(t.outputs["Color"], b.inputs[sock])
    if tex: img(tex, "Base Color")
    if emis: img(emis, "Emission Color")
    elif emis_col: b.inputs["Emission Color"].default_value = (*emis_col, 1)
    b.inputs["Emission Strength"].default_value = emis_str
    return m

def portable(path):
    """save the .blend with relative image paths only, so it opens on any machine"""
    import os
    for im in bpy.data.images:
        if im.source == "FILE" and im.filepath_raw: im.filepath_raw = "//textures/" + os.path.basename(im.filepath_raw)
        for pk in im.packed_files: pk.filepath = "//textures/" + os.path.basename(pk.filepath)
    bpy.ops.wm.save_as_mainfile(filepath=path)
