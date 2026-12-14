"""Path-traced film of the scroll story. Run headless:
   FRAMES=poses.json OUT=folder blender --background --factory-startup --python blender/film.py"""
import bpy, sys, os, json, math, random, importlib, time
from mathutils import Vector, Matrix, Quaternion
ROOT = globals().get("ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT+"/blender"); ENV = os.environ.get
t00 = time.time()
import kit, film_look as look
look.ASSETS = ROOT+"/blender/assets"; TEX = ROOT+"/blender/textures"
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene

# ---------- planting becomes real plant assets: the builders record where each plant goes ----------
class Film(kit.MB):
    def __init__(self): super().__init__(); self.rec = []; self.asset = None
    def add(self, o, dx=0, dy=0, dz=0, rot=0, sc=1.0, scz=None):
        c, s = math.cos(rot)*sc, math.sin(rot)*sc
        if getattr(o, "asset", None): self.rec.append((o.asset, dx, dy, dz, rot, sc)); return self
        for a, x, y, z, r, k in getattr(o, "rec", []): self.rec.append((a, x*c-y*s+dx, x*s+y*c+dy, z*sc+dz, r+rot, k*sc))
        super().add(o, dx, dy, dz, rot, sc, scz); return self
    def mirrored(self, ax):
        o = super().mirrored(ax); o.rec = [(a, -x if ax == 0 else x, -y if ax == 1 else y, z, -r, k) for a, x, y, z, r, k in self.rec]; return o
kit.MB = Film
import tower, site_parts; tower.WH = tower.H-.16; importlib.reload(tower); tower.WH = tower.H-.16; importlib.reload(site_parts)
def token(name): m = Film(); m.asset = name; return m
_blob = site_parts.blob
def blob(seed, mat, sub=1, squash=.8, rough=.35): return token("shrub%d" % (seed % 4)) if mat.startswith("leaf") else _blob(seed, mat, 3, squash, rough)
def palm(seed, h=7.0):
    """date palm with individual leaflets"""
    rng = random.Random(seed); t = Film(); lean = rng.uniform(-.3, .3)*min(1, h/5); c = lambda z: lean*(z/h)**2; big = h > 3; n = 44 if big else 22
    rows = [[(c(z)+r*math.cos(a*math.pi/6), r*math.sin(a*math.pi/6), z) for a in range(12)] for z, r in [(h*k/26, (.30 if k == 0 else .19+.02*math.cos(k*2.2))*(1 if big else .28)) for k in range(27)]]; t.grid(rows, "trunk", closed=True)
    for i in range(n):
        az = i*2.39996+rng.uniform(-.12, .12); up = kit.lerp(1.35, -.65, (i/(n-1))**.8); L = rng.uniform(2.9, 3.6); f = Film(); seg = 34; P = []; x = z = 0; ang = up
        for k in range(seg+1): P.append((x, z)); x += L/seg*math.cos(ang); z += L/seg*math.sin(ang); ang -= .032+.0011*k
        m = "leaf_dark" if i > n*.62 else "leaf"
        for k in range(seg):
            (x0, z0), (x1, z1) = P[k], P[k+1]; u = k/seg; f.face([(x0, -.012, z0), (x1, -.010, z1), (x1, .010, z1), (x0, .012, z0)], "leaf_lime")
            if u < .12: continue
            ll = .62*math.sin(math.pi*min(1, .16+u*.86))**.65; w = .017
            for s in (-1, 1):
                d = rng.uniform(.85, 1.1)*ll; mx, mz, ex, ez = x0+d*.36, z0+.07*d-.02, x0+d*.80, z0-.20*d-.10*u
                f.face([(x0-w, 0, z0), (x0+w, 0, z0), (mx+w, s*d*.55, mz), (mx-w, s*d*.55, mz)][::s], m); f.face([(mx-w, s*d*.55, mz), (mx+w, s*d*.55, mz), (ex, s*d*.95, ez)][::s], m)
        t.add(f, c(h), 0, h, az)
    return t
site_parts.blob, site_parts.palm, site_parts.tree = blob, palm, lambda seed: token("tree")
import interiors; importlib.reload(interiors); interiors.blob, interiors.palm = blob, lambda seed, h=1: token("indoor")
from tower import *; from site_parts import *; from interiors import *

# ---------- photo plants ----------
lib = bpy.data.collections.new("Assets")
def load(folder):
    with bpy.data.libraries.load(f"{look.ASSETS}/models/{folder}/{folder}.blend", link=False) as (src, dst): dst.objects = list(src.objects)
    return [o for o in dst.objects if o and o.type == "MESH" and "LOD" not in o.name.replace("LOD0", "")]
def prep(folder, height, keep=None, whole=False):
    """list of single meshes, standing on the origin, scaled to a height"""
    out = []; obs = load(folder)
    if whole:                                              # trunk, branches and leaves come as separate objects
        obs = [o for o in obs if o.name == f"{folder}_LOD0" or "trunk" in o.name]
        for o in obs: sc.collection.objects.link(o)
        bpy.context.view_layer.update(); print(folder, [(o.name, len(o.data.polygons)) for o in obs])
        with bpy.context.temp_override(active_object=obs[0], object=obs[0], selected_objects=obs, selected_editable_objects=obs): bpy.ops.object.join()
        obs = obs[:1]; sc.collection.objects.unlink(obs[0])
    for o in obs[:keep]:
        me = o.data.copy(); me.transform(o.matrix_world); co = [v.co for v in me.vertices]; lo = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co))); hi = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
        k = height/max(.01, hi.z-lo.z); me.transform(Matrix.Scale(k, 4) @ Matrix.Translation(-Vector(((lo.x+hi.x)/2, (lo.y+hi.y)/2, lo.z)))); out.append(me)
    print(folder, len(out), [len(m.polygons) for m in out]); return out
PL = dict(tree=prep("jacaranda_tree", 6.2, 1, True), indoor=prep("pachira_aquatica_01", 3.1, 2), shrub0=prep("shrub_02", 1.5), shrub1=prep("calathea_orbifolia_01", 1.5), shrub2=prep("shrub_04", 1.7), shrub3=prep("fern_02", 1.25))
rngp = random.Random(8)
def plant_out(rec, parent=None, z=0, col=None):
    n = 0
    for a, x, y, zz, r, k in rec:
        me = rngp.choice(PL[a]); o = bpy.data.objects.new("pl", me); (col or C).objects.link(o); o.parent = parent; dz = -.45*k if a.startswith("shrub") else 0
        o.matrix_basis = Matrix.Translation((x, y, zz+dz+z)) @ Matrix.Rotation(r+rngp.random()*6.28, 4, "Z") @ Matrix.Scale(k*rngp.uniform(.9, 1.15), 4); n += 1
    return n

# ---------- tower ----------
C = bpy.data.collections.new("Film"); sc.collection.children.link(C); M = look.materials(TEX)
def put(name, mb, parent=None, z=0, plants=True):
    o = bpy.data.objects.new(name, mb.mesh(name, M)); C.objects.link(o); o.parent = parent; o.location.z = z
    if plants and mb.rec: plant_out(mb.rec, parent, z)
    return o
def empty(n, parent=None): e = bpy.data.objects.new(n, None); C.objects.link(e); e.parent = parent; return e
rng = random.Random(42); P = plants(); G = {n: empty(n) for n in ("Site", "Podium", "Amenity", "Terrace", "Facade", "Crown")}; front = Film()
for nm, fn in (("Site", site), ("Podium", podium), ("Amenity", amenity), ("Terrace", terrace)):
    a, b = fn(P, rng, front) if nm == "Podium" else fn(P, rng); put(nm+"_S", a, G[nm]); put(nm+"_P", b, G[nm]) if b.f else plant_out(b.rec, G[nm])
put("Lobby_Front", lobby_front(), G["Podium"]); ENTRY = [put("Entry_W", sliding_leaf(-1.27, 0), G["Podium"]), put("Entry_E", sliding_leaf(0, 1.27), G["Podium"])]
put("Ribs", ribs(), G["Facade"]); put("Fins", fins(), G["Facade"]); petals, trim = crown(); TRIM = put("Trim", trim, G["Crown"]); PET = []
for b, hinge, inward in petals:
    b.v = [(x-hinge[0], y-hinge[1], z-hinge[2]) for x, y, z in b.v]; o = put("Petal", b, G["Crown"]); o.location = hinge; PET.append((o, Vector((-inward[1], inward[0], 0)).normalized(), (math.atan2(hinge[0], -hinge[1])/math.pi+1)/2))

def rooms(seed):
    """what you glimpse behind the glass: ceilings, party walls, curtains and lamps, different on every plate"""
    r = random.Random(seed); f = Film(); top = H-.17
    for sx in (-1, 1):
        for sy in (-1, 1):
            cuts = [(5.4, 8.6), (8.6, 13.2), (13.2, 18.5)]
            for x0, x1 in cuts:
                lit = r.choice(("lit_a", "lit_b", "lit_c", "lit_a", "lit_c", "unlit", "unlit")); X0, X1 = sorted((sx*x0, sx*x1)); y = sy*r.uniform(1.2, 2.4)
                f.box(X0, X1, *sorted((y, y+sy*.1)), 0, top, "plaster", bottom=False); f.box(X0-.05, X0+.05, *sorted((y, sy*6.45)), 0, top, "plaster", bottom=False); f.face([(X1, min(y, sy*6.5), top-.02), (X0, min(y, sy*6.5), top-.02), (X0, max(y, sy*6.5), top-.02), (X1, max(y, sy*6.5), top-.02)], "plaster")
                if lit != "unlit":
                    for k in range(2): cx = kit.lerp(X0, X1, .3+.4*k); cy = sy*4.4; f.box(cx-.35, cx+.35, cy-.35, cy+.35, top-.06, top-.03, lit)
                f.box(kit.lerp(X0, X1, .25), kit.lerp(X0, X1, .75), *sorted((sy*4.6, sy*3.7)), 0, .75, r.choice(("linen", "walnut", "linen_dark")), bottom=False)
                for e in (0, 1):
                    if r.random() < .7: w = r.uniform(.4, 1.3); a = X0+.1 if e == 0 else X1-.1-w; curtain_panel(f, a, a+w, sy*6.35, top)
    for s in (-1, 1): f.box(-4.5, 4.5, *sorted((s*6.0, s*5.9)), 0, top, "plaster", bottom=False) if r.random() < .5 else None; f.box(-3.5, 3.5, *sorted((s*5.2, s*4.9)), top-.06, top-.03, "lit_b")
    return f
def curtain_panel(f, x0, x1, y, h):
    n = max(6, int((x1-x0)/.06)); f.grid([[(kit.lerp(x0, x1, i/n), y+.03*math.sin(i*1.5), z) for i in range(n+1)] for z in (.02, h)], "sheer")
LV = {}; VAR = []
for i in range(7):
    s = floor_shell(100+i, P=P); s.add(rooms(300+i)); VAR.append((s.mesh(f"Plate{i}", M), s.rec))
ref = floor_shell(200, True, P); ref.add(rooms(350)) if False else None; REF = (ref.mesh("Refuge_P", M), ref.rec); t45, t40 = floor_shell(132, P=P, tour=True), floor_shell(200, True, P, tour=True)
for i in range(N):
    L = TOP_L-N+1+i; e = empty(f"L{L}"); me, rec = (t45.mesh("T45", M), t45.rec) if L == 45 else (t40.mesh("T40", M), t40.rec) if L == 40 else REF if L == 30 else VAR[(i*5+i//3) % 7]
    o = bpy.data.objects.new(f"Level{L}", me); C.objects.link(o); o.parent = e; plant_out(rec, e); e.location.z = AZ+i*H; LV[L] = e
IN = {}
for nm, fn in (("Apartment", apartment), ("Refuge", refuge), ("Lobby", lobby), ("Hall45", lift_hall_45), ("Cab", cab)):
    z = fn(); e = empty(nm); z._sync(); IN[nm] = e; names = sorted(set(z.parts))
    for pn in names:
        q = Film(); keep = [i for i, p in enumerate(z.parts) if p == pn]; used = {}
        for i in keep:
            q.f.append(tuple(used.setdefault(v, len(used)) for v in z.f[i])); q.m.append(z.m[i]); q.s.append(z.s[i]); q.uv.append(None)
        q.v = [z.v[v] for v in used]; IN[pn if nm == "Cab" and pn != "static" else nm+"_s"] = put(f"{nm}_{pn}", q, e)
    plant_out([(a, x, y, zz+(L45 if nm in ("Apartment", "Hall45") else AZ+27*H if nm == "Refuge" else 0), r, k) for a, x, y, zz, r, k in z.rec], e)
print("rooms", list(IN), f"{time.time()-t00:.0f}s")

# ---------- room lighting ----------
LAMPS = []
ROOM = None
def lamp(kind, loc, power, size=(1, 1), to=None, color=(1, .80, .60)):
    d = bpy.data.lights.new("l", kind); d.energy = power; d.color = color; o = bpy.data.objects.new("l", d); o.location = loc; C.objects.link(o)
    if kind == "AREA": d.shape = "RECTANGLE"; d.size, d.size_y = size; o.visible_camera = False; o.visible_glossy = False
    else: d.shadow_soft_size = size[0]
    if to: o.rotation_euler = (Vector(to)-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.parent = IN.get(ROOM); LAMPS.append(o); return o
ROOM = "Apartment"; L40 = AZ+27*H
for x in (10.6, 14.6, 17): lamp("AREA", (x, -3.5, L45+CEIL-.04), 34, (1.4, 2.4)); lamp("AREA", (x, 3.2, L45+CEIL-.04), 34, (1.4, 2.4))
lamp("POINT", (13.35, -1.45, L45+1.45), 16, (.12,)); lamp("AREA", (8.86, -3.6, L45+.62), 12, (1.2, .2), (12, -3.6, L45+.4), (1, .40, .12))
for y in (2.6, 3.5, 4.4): lamp("POINT", (11.2, y, L45+1.60), 9, (.06,))
ROOM = "Lobby"; lamp("AREA", (0, -6.2, LH-.4), 900, (7, 6)); lamp("POINT", (0, -6.2, 6.4), 420, (.9,)); lamp("AREA", (5.9, -4.6, 3), 60, (1, 3)); lamp("AREA", (-4.8, -6.2, 4.2), 90, (2.5, 2.5))
for x in (-5, 5): lamp("AREA", (x, -1.4, 10), 260, (3, .6), (x, 0, 3))
lamp("AREA", (0, 3.2, 2.9), 90, (.9, 5.6)); ROOM = "Hall45"; lamp("AREA", (0, 3.2, L45+2.6), 90, (.9, 5.6)); ROOM = "Refuge"
for x, y in ((10.5, 3), (14.5, 3.4), (14.5, -3.4), (17, 0)): lamp("AREA", (x, y, L40+2.66), 42, (.5, 2.6))
ROOM = "Cab"; lamp("AREA", (3.52, 1.43, 2.42), 34, (1.2, 1.2)); ROOM = None
CRN = [lamp("AREA", (x, y, ZC+.7), 700, (3, 2), (x*1.4, y*1.6, ZC+8), (1, .72, .42)) for x in (-8, 0, 8) for y in (-3.5, 3.5)]; ENT = [lamp("AREA", (0, s*14.2, 4.2), 160, (8, 2)) for s in (-1, 1)]
for sx in (-1, 1):                                         # warm strips under each terrace pergola
    for y in (-2.2, 0, 2.2): lamp("AREA", (sx*15.9, y, ZT+2.5), 26, (3.4, .25), color=(1, .74, .48))
UP = [lamp("SPOT", (sx*12.4, sy*13.8, 15.2), 5200, (.15,), (sx*11, sy*9.2, 70), (1, .74, .46)) for sx in (-1, 1) for sy in (-1, 1)]
for u in UP: u.data.spot_size = math.radians(34); u.data.spot_blend = .8

# ---------- private peninsula, bay and the skyline across the water ----------
e = 9000; W = Film(); W.face([(-e, -e, -2.4), (e, -e, -2.4), (e, e, -2.4), (-e, e, -2.4)], "x"); wo = bpy.data.objects.new("Sea", W.mesh("Sea", {"x": look.water()})); C.objects.link(wo)
M["park"] = look.park(); S = Film(); shore = kit.rounded(-168, 168, -56, 150, 46, 14); walk = kit.rounded(-160, 160, -48, 142, 40, 14)
S.prism(shore, -7, -.14, "stone_fin", "paving", bottom=False); S.face([(*p, -.11) for p in kit.rounded(-151, 151, -39.5, 133, 33, 14)], "park")
for p, q in zip(shore, shore[1:]+shore[:1]): S.bar((*p, .28), (*q, .28), .55, .9, "stone_fin"); S.bar((*p, 1.22), (*q, 1.22), .06, .05, "alu_grey")
for x0, x1, y0, y1 in ((-128, -50, -32.2, -25), (50, 128, -32.2, -25), (-128, -50, 25, 32.2), (50, 128, 25, 32.2), (-135, -128, -32.2, 32.2), (128, 135, -32.2, 32.2), (-4, 4, 32.2, 152)): S.box(x0, x1, y0, y1, -.12, -.075, "asphalt", bottom=False)
S.box(-6, 6, 148, 1150, -.9, -.06, "concrete")
for k in range(24): S.box(-5, 5, 176+k*40, 179+k*40, -8, -.9, "concrete")
for s_ in (-1, 1): S.box(*sorted((s_*5.6, s_*5.9)), 148, 1150, -.06, .95, "alu_white")
put("Land", S); pm = [palm(s, h) for s, h in ((31, 8.4), (32, 9.8), (33, 7.6))]; pme = [m.mesh(f"palm{i}", M) for i, m in enumerate(pm)]; rc = random.Random(17)
for i, (x, y) in enumerate(kit.even(walk+walk[:1], 8.6)):
    if y < -40 and abs(x) < 13: continue
    o = bpy.data.objects.new("qp", pme[i % 3]); C.objects.link(o); o.location = (x, y, -.15); o.rotation_euler.z = i*1.7; o.scale = (rc.uniform(1, 1.2),)*3
tn = 0
while tn < 210:                                            # parkland trees, clear of the site, roads and the tower's foot
    x, y = rc.uniform(-146, 146), rc.uniform(-36, 128)
    if abs(x) < 52 and y < 41 or (abs(y) > 22 and abs(y) < 35 and abs(x) < 138) or (124 < abs(x) < 139 and abs(y) < 36) or (abs(x) < 8 and y > 30): continue
    o = bpy.data.objects.new("st", PL["tree"][0]); C.objects.link(o); o.location = (x, y, -.15); o.rotation_euler.z = rc.random()*6; o.scale = (rc.uniform(1.0, 1.75),)*3; tn += 1
for k in range(260):
    x, y = rc.uniform(-148, 148), rc.uniform(-38, 130)
    if abs(x) < 52 and y < 41 or (20 < abs(y) < 36) or abs(x) < 8: continue
    o = bpy.data.objects.new("sh", rc.choice(PL[f"shrub{k%4}"])); C.objects.link(o); o.location = (x, y, -.3); o.scale = (rc.uniform(1, 2.2),)*3; o.rotation_euler.z = k
WALLS = [look.city(f"city{i}", *a) for i, a in enumerate((((.58, .54, .48), 3.4, 3.4), ((.40, .40, .40), 1.7, 3.6, (.07, .12), .07), ((.64, .61, .57), 4.4, 3.3, (.16, .22)), ((.34, .30, .27), 2.6, 3.5, (.12, .18)), ((.18, .21, .24), 1.5, 3.8, (.04, .08), .05), ((.30, .34, .37), 1.5, 3.9, (.03, .06), .04)))]
def block(r, tall):
    """podium, shaft with setbacks, plant room and sometimes a spire"""
    f = Film(); w, d = r.uniform(24, 40), r.uniform(22, 36); pod = min(tall*.3, r.uniform(8, 18)); f.box(-w/2, w/2, -d/2, d/2, 0, pod, "x"); k, z0 = r.uniform(.68, .9), pod
    for s in sorted(r.uniform(.5, .95) for _ in range(r.choice((0, 1, 2))))+[1]: f.box(-w*k/2, w*k/2, -d*k/2, d*k/2, z0, max(z0+3, tall*s), "x"); z0 = max(z0+3, tall*s); k *= r.uniform(.72, .9)
    f.box(-w*k/3, w*k/3, -d*k/3, d*k/3, z0, z0+r.uniform(3, 8), "x")
    if tall > 190 and r.random() < .6: f.prism([(1.1*math.cos(a), 1.1*math.sin(a)) for a in (0, 1.57, 3.14, 4.71)], z0, z0+r.uniform(22, 55), "x")
    return f.mesh("block", {"x": r.choice(WALLS)})
low = [block(rc, rc.uniform(16, 42)) for _ in range(14)]; mid = [block(rc, rc.uniform(50, 120)) for _ in range(16)]; high = [block(rc, rc.uniform(130, 330)) for _ in range(18)]; nb = 0; L2 = Film()
for a0, a1, r0 in ((-98, 98, 1080),):                      # an arc of shoreline from west through north to east; the south stays open sea
    for ring in range(13):
        r_ = r0+ring*62; n = int(math.radians(a1-a0)*r_/54)
        for k in range(n):
            a = math.radians(kit.lerp(a0, a1, (k+.5)/n)+rc.uniform(-.5, .5)); x, y = r_*math.sin(a), r_*math.cos(a)
            if rc.random() < .14 or r_ > 1060+1500*min(1, (100-abs(math.degrees(a)))/24): continue
            core_ = sum(h*math.exp(-((math.degrees(a)-c)/w_)**2) for c, w_, h in ((-38, 15, 1), (22, 11, .8), (74, 13, .6)))*math.exp(-((ring-4.5)/4.5)**2); me = rc.choice(high if rc.random() < core_*.62 else mid if rc.random() < .22+core_*.5 else low)
            o = bpy.data.objects.new("blk", me); C.objects.link(o); o.location = (x, y, -.5); o.rotation_euler.z = -a+rc.choice((0, math.pi/2)); nb += 1
pts = [(1035*math.sin(math.radians(a)), 1035*math.cos(math.radians(a))) for a in range(-102, 103, 3)]; far = [((1040+1560*min(1, (102-abs(a))/24))*math.sin(math.radians(a)), (1040+1560*min(1, (102-abs(a))/24))*math.cos(math.radians(a))) for a in range(102, -103, -3)]
L2.prism((pts+far)[::-1], -6, -.5, "x", bottom=False); lo = bpy.data.objects.new("shore", L2.mesh("shore", {"x": look.city("city_ground", (.20, .21, .15), 400, 400)})); C.objects.link(lo)
print("city", nb, "objects", len(C.objects), f"{time.time()-t00:.0f}s")

SUN_AZ, SUN_EL = 62, 13; sc.world = look.sky(SUN_AZ, 139); sd = bpy.data.lights.new("sun", "SUN"); sd.angle = math.radians(.8); sun = bpy.data.objects.new("sun", sd); C.objects.link(sun)

POST = look.post(sc)
# ---------- time-dependent state ----------
sm = lambda t: (lambda u: u*u*(3-2*u))(max(0, min(1, t))); span = lambda b, a, z: sm((b-a)/(z-a)); out3 = lambda t: 1-(1-max(0, min(1, t)))**3
F0, F1 = 1.25, 3.85; STEP = (F1-F0)/33; cut_nodes = []
for nm in ("Ribs", "Fins"):                                # ribs grow: metal is transparent above the cut height
    o = bpy.data.objects[nm]
    for i, m in enumerate(list(o.data.materials)):
        m2 = m.copy(); g = look.Nodes(m2.node_tree); out = next(n for n in m2.node_tree.nodes if n.type == "OUTPUT_MATERIAL"); src = out.inputs[0].links[0].from_socket; v = g.n("ShaderNodeValue"); v.outputs[0].default_value = 500; cut_nodes.append(v)
        x = g.n("ShaderNodeMixShader", {0: g.math("GREATER_THAN", g.n("ShaderNodeSeparateXYZ", {0: g.n("ShaderNodeNewGeometry").outputs["Position"]}).outputs[2], v.outputs[0])}); g.l.new(src, x.inputs[1]); g.l.new(g.n("ShaderNodeBsdfTransparent").outputs[0], x.inputs[2]); g.l.new(x.outputs[0], out.inputs[0]); o.data.materials[i] = m2
def flat(o, show): o.hide_render = not show; [flat(c, show) for c in o.children]
def grow(o, t): flat(o, t > .002); o.scale.z = max(.002, t)
def build(b):
    b = min(b, 5.15); grow(G["Podium"], span(b, .35, 1.15)); a = span(b, .95, 1.4); grow(G["Amenity"], a); G["Amenity"].location.z = PZ*(1-a)
    for L, e in LV.items():
        t = (b-F0-(L-13)*STEP)/.34; flat(e, t > 0); k = out3(t); e.scale = (.72+.28*k, .72+.28*k, 1); e.location.z = AZ+(L-13)*H+(1-k)*11
    flat(G["Facade"], b > 1.1)
    for v in cut_nodes: v.outputs[0].default_value = 500 if b >= 5.15 else 14+span(b, 1.2, 4.35)*118
    t = span(b, 3.8, 4.2); flat(G["Terrace"], t > .002); G["Terrace"].location.z = (1-t)*9; flat(G["Crown"], b > 4.1); r = span(b, 4.1, 4.3); TRIM.scale.z = max(.002, r); TRIM.location.z = ZC*(1-r)
    for o, ax, when in PET: k = out3((b-4.2-when*.4)/.5); o.hide_render = k <= 0; o.scale = (max(.002, .35+.65*k),)*3; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Quaternion(ax, (1-k)*1.35)
    for l in CRN+UP: l.hide_render = b < 4.6
dusk_mix = sc.world.node_tree.nodes["dusk"].inputs[0]
def dusk(b): return span(b, 17.5, 21.5)*.30+span(b, 27.9, 29.5)*.62
def light(b):
    n = dusk(b); dusk_mix.default_value = n; el = SUN_EL-n*13; az = math.radians(SUN_AZ); d = Vector((-math.sin(az)*math.cos(math.radians(el)), -math.cos(az)*math.cos(math.radians(el)), math.sin(math.radians(el))))
    sun.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); sd.energy = 10.5*(1-min(1, n*1.35))**1.2; sd.color = (1, .66-.2*n, .36-.2*n); k = .35+.65*n
    for nm in ("lit_a", "lit_b", "lit_c", "light"): M[nm].node_tree.nodes["power"].inputs[1].default_value = M[nm]["base"]*(.45+4.6*n)
    for w_ in WALLS: w_.node_tree.nodes["city_power"].outputs[0].default_value = .05+.40*n
    for l in CRN: l.data.energy = 26000*max(0, n-.1)**1.3
    for l in UP: l.data.energy = 60000*max(0, n-.12)
    hz = tuple(kit.lerp(a, b_, min(1, n*1.1)) for a, b_ in zip((.80, .545, .36), (.105, .058, .060)))+(1,)
    for c in look.AIR: c.default_value = hz
    POST["bloom"].default_value = .18+.2*n
    for l in ENT: l.data.energy = 40+260*n
    return n
DOORS = [(25.1, 25.6, 1), (27.5, 27.85, 0), (29.65, 30.0, 1)]
def inside(b, lift):
    IN["Cab"].location.z = lift; o = 0
    for a, z, to in DOORS: o += (to-o)*span(b, a, z)
    IN["Door_S"].location.y, IN["Door_N"].location.y = -o*.57, o*.57; e = span(b, 21.2, 22.1)*(1-span(b, 24.2, 25)); ENTRY[0].location.x, ENTRY[1].location.x = -e*1.2, e*1.2
    ride = 27.92 < b < 29.6                                # inside the closed cab nothing else is visible, and the shaft must not be
    for L, e in LV.items(): flat(e, not ride and b > F0+(L-13)*STEP)
    flat(IN["Apartment"], b > 4.4); flat(IN["Hall45"], b > 4.4); flat(IN["Refuge"], b > 3.4); flat(IN["Lobby"], b > 1.0); flat(IN["Cab"], b > 18)

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); C.objects.link(cam); sc.camera = cam; cam.data.sensor_fit = "VERTICAL"; cam.data.clip_end = 6000; dg = None
def shoot(b, pose):
    x, y, z, yaw, pitch, fov = pose; cam.location = (x, -z, y); ya, pi = math.radians(yaw), math.radians(pitch); d = Vector((math.sin(ya)*math.cos(pi), math.cos(ya)*math.cos(pi), math.sin(pi)))
    cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = d.to_track_quat("-Z", "Y"); cam.data.angle_y = math.radians(fov); close = 7 < b < 18.2 or 21.8 < b < 32.2; cam.data.clip_start = .06 if close else 1; cam.data.dof.use_dof = close; cam.data.dof.aperture_fstop = 4.0
    if close: ok, hit, *_ = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), cam.location+d*.25, d); cam.data.dof.focus_distance = max(1.6, min(40, (hit-cam.location).length if ok else 40))

# ---------- render ----------
sc.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.refresh_devices()
for d in pr.devices: d.use = d.type == "METAL"
cy = sc.cycles; cy.device = "GPU"; cy.samples = int(ENV("SPP", "12")); cy.use_adaptive_sampling = True; cy.adaptive_threshold = float(ENV("NOISE", ".03")); cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; cy.denoising_use_gpu = True; cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transparent_max_bounces = (int(v) for v in ENV("BOUNCE", "6,3,3,16").split(",")); cy.sample_clamp_indirect = 6; cy.caustics_reflective = cy.caustics_refractive = False; cy.blur_glossy = .5
sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y = (int(v) for v in ENV("RES", "1600x900").split("x")); sc.render.resolution_percentage = 100; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.render.image_settings.file_format = "PNG"
def expose(b): return -.30+.65*span(b, 7.2, 7.9)*(1-span(b, 8.9, 9.6))+.35*span(b, 14.6, 15.1)*(1-span(b, 18.4, 19))+.80*span(b, 10.6, 11.4)*(1-span(b, 13.6, 14.2))+.75*span(b, 15.7, 16.4)*(1-span(b, 17.6, 18.1))+.45*span(b, 22.1, 23)*(1-span(b, 31.2, 31.8))+1.35*span(b, 31.2, 32.2)
DEPTH = ENV("DEPTH")                                       # DEPTH=1: distance maps instead of pictures, so the page can draw views between frames
if DEPTH:
    vl = sc.view_layers[0]; vl.use_pass_z = True; cy.samples = 1; cy.use_denoising = cy.use_adaptive_sampling = False; cy.max_bounces = 0; cy.pixel_filter_type = "BOX"; cy.filter_width = .02; sc.view_settings.view_transform = "Raw"; sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_mode = "BW"; sc.render.image_settings.color_depth = "32"
    t = bpy.data.node_groups.new("depth", "CompositorNodeTree"); t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); rl, go = t.nodes.new("CompositorNodeRLayers"), t.nodes.new("NodeGroupOutput"); rl.scene = sc; t.links.new(rl.outputs["Depth"], go.inputs[0]); sc.compositing_node_group = t
out = ENV("OUT", "/tmp"); os.makedirs(out, exist_ok=True); FR = json.load(open(ENV("FRAMES"))); BLUR = not ENV("BYBEAT") and not DEPTH; cam.rotation_mode = "QUATERNION"; sc.render.use_motion_blur = BLUR; sc.render.motion_blur_shutter = .45
def moving(k):
    """key the camera on its neighbours so fast moves blur like a real shutter"""
    cam.animation_data_clear(); q0 = None
    for t, j in ((0, max(0, k-1)), (2, min(len(FR)-1, k+1)), (1, k)):
        f = FR[j]; shoot(f["b"], f["pose"]); e_ = LEVEL(FR[k]["lift"]-f["lift"]) if 27.9 < FR[k]["b"] < 29.6 else 0; cam.location.z += e_; q = cam.rotation_quaternion.copy()
        if q0 and q.dot(q0) < 0: q.negate()
        q0 = q0 or q; cam.rotation_quaternion = q; cam.keyframe_insert("location", frame=t); cam.keyframe_insert("rotation_quaternion", frame=t)
    sh = SHIFT[k] if SHIFT else 2.0; cap = .22+2.6*span(FR[k]["b"], 32.0, 32.8); sc.render.motion_blur_shutter = max(.01, min(.5, cap/max(.05, sh)))   # blur at most this percent of the picture: rooms stay crisp, the last sweep flows
    sc.frame_set(1)
WEB = ENV("FRAMES").replace(".json", ".web.json"); SHIFT = json.load(open(WEB))["shift"] if os.path.exists(WEB) else None; PICK = [int(v) for v in ENV("PICK", "").split(",") if v]
LEVEL = float                                              # inside the lift the cab rides along, so its walls must not smear
for k, fr in enumerate(FR):
    p = f"{out}/d{k:04d}.exr" if DEPTH else f"{out}/{ENV('PREFIX', 'f')}{fr['b']:.3f}.png" if ENV("BYBEAT") else f"{out}/f{k:04d}.png"
    if (PICK and k not in PICK) or os.path.exists(p) and not ENV("FORCE"): continue
    t = time.time(); build(fr["b"]); light(fr["b"]); inside(fr["b"], fr["lift"]); bpy.context.view_layer.update(); moving(k) if BLUR else shoot(fr["b"], fr["pose"]); sc.view_settings.exposure = expose(fr["b"]); cam.data.dof.use_dof = cam.data.dof.use_dof and not DEPTH; sc.view_settings.exposure = 0 if DEPTH else sc.view_settings.exposure; sc.render.filepath = p; bpy.ops.render.render(write_still=True); print(f"FRAME {fr['b']:.2f} {time.time()-t:.1f}s total {time.time()-t00:.0f}s", flush=True)
