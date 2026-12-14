"""Podium, amenity level, landscape and street."""
import math, random
from mathutils import noise, Vector
import bmesh
from kit import MB, smooth, lerp, rounded, resample
from tower import PZ, AZ, glazed, balustrade, seg_frame, offset_in, shrub_row, wing_path

X, Y = 25.8, 12.0

# ---------- planting ----------
def blob(seed, mat, sub=1, squash=.8, rough=.35):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); b = MB(); vs = []
    for v in bm.verts:
        k = 1 + rough*noise.noise(v.co*1.7 + Vector((seed*3.1, seed, 0))); vs.append((v.co.x*k, v.co.y*k, v.co.z*k*squash))
    b.v = vs; b.f = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free()
    b.m = [mat]*len(b.f); b.uv = [None]*len(b.f); b.s = [False]*len(b.f); return b

def tree(seed):
    rng = random.Random(seed); t = MB(); h = 3.2
    ring = lambda r, z, x=0: [(x+r*math.cos(a*math.pi/3), r*math.sin(a*math.pi/3), z) for a in range(6)]
    t.grid([ring(.17,0), ring(.12,1.6,.05), ring(.09,h,.1)], "trunk", closed=True)
    for i in range(24):                                    # foliage clumps over a flattened crown
        u = 1 - 1.55*(i+.5)/24; a = i*2.399; r = math.sqrt(max(0, 1-u*u))*1.45*rng.uniform(.8,1.1); s = rng.uniform(.52, .82)
        t.add(blob(seed*40+i, "leaf_dark" if u < -.05 else ("leaf_lime" if i % 7 == 3 else "leaf"), 1, .8, .9), r*math.cos(a), r*math.sin(a), h+.75+u*1.05, i, s)
    return t

def palm(seed, h=7.0):
    rng = random.Random(seed); t = MB(); lean = rng.uniform(-.35,.35)
    c = lambda z: lean*(z/h)**2
    t.grid([[(c(z)+r*math.cos(a*math.pi/4), r*math.sin(a*math.pi/4), z) for a in range(8)]
            for z, r in [(0,.30),(.4,.22),(h*.3,.18),(h*.65,.15),(h,.17),(h+.35,.06)]], "trunk", closed=True)
    for i in range(20):
        az = i*2.399 + rng.uniform(-.15,.15); up = lerp(1.15, -.35, i/19); L = rng.uniform(2.7,3.3); f = MB(); seg = 9
        P = []; x = z = 0; ang = up
        for k in range(seg+1):
            P.append((x, z)); x += L/seg*math.cos(ang); z += L/seg*math.sin(ang); ang -= .17 + .02*k
        for k in range(seg):
            (x0,z0),(x1,z1) = P[k], P[k+1]; w = .62*math.sin(math.pi*min(1,(k+1.2)/(seg+1.2)))**.6
            for s in (-1, 1):
                tip = (x1+.25, s*w, (z0+z1)/2-.16-.1*k/seg); m = "leaf_dark" if i > 12 else "leaf"
                f.face([(x0,0,z0),(lerp(x0,x1,.72),0,lerp(z0,z1,.72)),tip][::s], m)
        t.add(f, c(h), 0, h+.15, az)
    return t

def plants():
    return dict(small=[blob(50+i, m, 1, .9, .7) for i, m in enumerate(("leaf","leaf_dark"))], shrubs=[blob(i, m, 2 if i < 2 else 1, .8, .55) for i, m in enumerate(("leaf","leaf_dark","leaf","leaf_lime"))],
                trees=[tree(i) for i in range(1, 4)], palms=[palm(i, 6.4+i*.5) for i in range(1, 4)])

# ---------- podium ----------
def ring(inset=0.0, r=2.2): return rounded(-X+inset, X-inset, -Y+inset, Y-inset, r, 6)
def closed(p): return p + [p[0]]

def band(mb, z0, z1, out, mat="alu_white", inn=.3):
    mb_o, mb_i = ring(-out), ring(inn); n = len(mb_o)
    for i in range(n):
        j = (i+1) % n; a, b, c, d = mb_o[i], mb_o[j], mb_i[j], mb_i[i]
        mb.face([(*a,z0),(*b,z0),(*b,z1),(*a,z1)], mat); mb.face([(*a,z1),(*b,z1),(*c,z1),(*d,z1)], mat); mb.face([(*d,z0),(*c,z0),(*b,z0),(*a,z0)], mat)

def podium(P, rng, front):
    """front: builder that receives the south entrance glazing and doors, kept separate so it can be swapped"""
    p, g = MB(), MB(); r = random.Random(11)
    o = ring()                                             # two wings either side of the central glazed bay
    east = sorted([q for q in o if q[0] > 7.6], key=lambda q: math.atan2(q[1], q[0])); east = [(7.6,-Y)] + east + [(7.6,Y)]
    west = [(-x, -y) for x, y in east]
    for c in ([(-7.6,-Y),(7.6,-Y)], [(7.6,Y),(-7.6,Y)]):
        for z0, z1 in ((0,4.8),(4.8,9.6),(9.6,14.1)): glazed(front if c[0][1] < 0 else p, c, z0, z1, 1.27, r, row=3, spandrel=.25, mull=.09, depth=.35, frame="alu_grey", sp="glass_band")
    for side in (east, west):
        glazed(p, side, 0, 6.5, 1.5, r, row=3, spandrel=.35, mull=.09, depth=.25)
        glazed(p, side, 6.5, 9.0, 1.5, r, spandrel=.3)
        for s, e in zip(side, side[1:]):                   # stone-clad upper storeys with horizontal fins
            L = math.dist(s, e); p.face([(*s,9),(*e,9),(*e,14),(*s,14)], "stone", [(0,0),(L/3,0),(L/3,1.66),(0,1.66)])
            _, _, nx, ny = seg_frame(s, e)
            for k in range(8):
                z = 9.55 + k*.6
                if abs(z-11.5) > .25: p.bar((s[0]+nx*.12,s[1]+ny*.12,z), (e[0]+nx*.12,e[1]+ny*.12,z), .30, .12, "stone_fin")
    band(p, 13.9, PZ+.05, .65); band(p, 8.75, 9.25, .6)
    for s in (-1, 1):                                      # broken bands either side of the centre glass
        for y in (-1, 1):
            p.box(*sorted((s*7.6, s*(X-2))), *sorted((y*(Y-.1), y*(Y+.5))), 11.35, 11.62, "alu_white"); p.box(*sorted((s*7.6, s*(X-2))), *sorted((y*(Y-.1), y*(Y+.4))), 6.4, 6.62, "alu_white")
            x0, x1 = sorted((s*15.6, s*21.8)); y0, y1 = sorted((y*(Y+.1), y*(Y+1.25)))
            p.box(x0, x1, y0, y1, 9.0, 9.85, "planter"); shrub_row(g, rng, x0+.3, x1-.3, y0+.35, y1-.25, 9.85, P["shrubs"], 16)
            for x in (17.2, 20.2): g.add(palm(rng.randrange(99), 1.1), s*x, y*(Y+.65), 9.8, rng.random()*6, .62)
    arch = MB(); pts = [(24.6-i*.8, -Y-.62, 9.0) for i in range(7)]
    for i in range(1, 17):
        a = i/16*math.pi/2; pts.append((19.8-5.4*math.sin(a), -Y-.62, 9.0*math.cos(a)))
    arch.sweep_xz(pts, .42, .7, "alu_white"); p.add(arch.sym(0).sym(1))
    # entrance: portal, canopy, doors on both long sides
    e = MB(); e.box(-5.2, 5.2, -Y-4.4, -Y, 4.35, 4.7, "alu_white"); e.box(-5.0, 5.0, -Y-4.2, -Y-.1, 4.28, 4.35, "timber")
    for x in (-4.6, 4.6): e.box(x-.13, x+.13, -Y-4.0, -Y-3.74, 0, 4.35, "champagne", bottom=False)
    for x in (-3, 0, 3):
        for y in (-3.2, -1.6): e.box(x-.14, x+.14, -Y+y-.14, -Y+y+.14, 4.24, 4.28, "light")
    d0 = MB()
    for x in (-2.2, 0, 2.2):
        d0.box(x-1.0, x+1.0, -Y-.42, -Y-.3, 0, 2.7, "champagne", bottom=False)
        d0.face([(x-.9,-Y-.44,.08),(x+.9,-Y-.44,.08),(x+.9,-Y-.44,2.6),(x-.9,-Y-.44,2.6)], "spandrel")
        for d in (-.1, .1): d0.box(x+d-.025, x+d+.025, -Y-.52, -Y-.44, .9, 1.7, "alu_white")
    p.add(e.sym(1)); front.add(d0); p.add(d0.mirrored(1))
    top = ring(.2); p.face([(*q, PZ) for q in top], "paving")
    return p, g

def amenity(P, rng):
    """planted roof terrace and the recessed amenity floor under the tower"""
    a, g = MB(), MB(); r = random.Random(21)
    balustrade(a, closed(ring(-.35)), PZ+.05, 1.1, "alu_grey")
    body = rounded(-18.2, 18.2, -6.6, 6.6, 2.4, 6); glazed(a, closed(body), PZ, AZ-.3, 1.5, r, spandrel=.35)
    s = rounded(-20.3, 20.3, -8.0, 8.0, 3.2, 8); a.prism(s, AZ-.46, AZ-.16, "alu_white", "concrete"); a.face([(*q, AZ-.47) for q in reversed(rounded(-19.9, 19.9, -7.6, 7.6, 3, 8))], "timber")
    for x in (7.0, 12.0, 17.4):
        for sx in (-1, 1):
            for y in (-7.2, 7.2): a.box(sx*x-.22, sx*x+.22, y-.22, y+.22, PZ, AZ-.46, "champagne", bottom=False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, x1 = sorted((sx*14.6, sx*24.6)); y0, y1 = sorted((sy*10.2, sy*11.6))
            a.box(x0, x1, y0, y1, PZ, PZ+.6, "planter", bottom=False); shrub_row(g, rng, x0+.3, x1-.3, y0+.3, y1-.3, PZ+.6, P["shrubs"], 30)
            for x in (16.4, 20.2, 23.6): g.add(rng.choice(P["trees"]), sx*x, sy*10.8, PZ+.5, rng.random()*6, rng.uniform(.5,.66))
            x0, x1 = sorted((sx*2.2, sx*6.6)); y0, y1 = sorted((sy*10.5, sy*11.5))
            a.box(x0, x1, y0, y1, PZ, PZ+.6, "planter", bottom=False); shrub_row(g, rng, x0+.3, x1-.3, y0+.25, y1-.25, PZ+.6, P["shrubs"], 12)
            g.add(rng.choice(P["trees"]), sx*3.6, sy*11, PZ+.5, rng.random()*6, .5)
            for x in (9.2, 10.8): a.box(sx*x-.35, sx*x+.35, sy*9.4-.9, sy*9.4+.9, PZ+.2, PZ+.45, "timber")
        x0, x1 = sorted((sx*23.2, sx*24.8)); a.box(x0, x1, -7.5, 7.5, PZ, PZ+.6, "planter", bottom=False); shrub_row(g, rng, x0+.3, x1-.3, -7.2, 7.2, PZ+.6, P["shrubs"], 24)
    return a, g

# ---------- ground ----------
def car(m):
    c = MB(); prof = [(-2.2,.35),(2.2,.35),(2.25,.75),(1.35,.92),(.65,1.42),(-1.1,1.45),(-1.9,.98),(-2.25,.9)]
    for s in (-1, 1): c.face([(x, s*.88, z) for x, z in prof][::-s], m)
    for (x0,z0),(x1,z1) in zip(prof, prof[1:]+prof[:1]):
        gl = {((1.35,.92),(.65,1.42)), ((-1.1,1.45),(-1.9,.98))}
        c.face([(x0,.88,z0),(x0,-.88,z0),(x1,-.88,z1),(x1,.88,z1)][::-1], "spandrel" if ((x0,z0),(x1,z1)) in gl else m)
    for s in (-1, 1):
        c.face([(1.15,s*.89,.95),(.6,s*.89,1.36),(-1.05,s*.89,1.38),(-1.6,s*.89,.98)][::s], "spandrel")
        for x in (-1.4, 1.4):
            o = [(x+.34*math.cos(a*math.pi/5), .34+.34*math.sin(a*math.pi/5)) for a in range(10)]
            c.face([(u, s*.92, w) for u, w in o][::-s], "wall_dark")
    for y in (-.6, .6): c.box(2.2, 2.28, y-.18, y+.18, .62, .74, "light"); 
    return c

def site(P, rng):
    s, g = MB(), MB()
    s.prism(rounded(-50, 50, -38, 38, 6, 8), -1.2, -.06, "concrete", "lawn")
    s.prism(rounded(-33, 33, -22.4, 22.4, 2, 4), -.06, 0, "concrete", "paving", bottom=False)
    for y in (-28.6, 28.6):
        s.box(-50, 50, y-3.6, y+3.6, -.06, -.03, "asphalt", bottom=False)
        for x in range(-48, 49, 6): s.box(x-1.3, x+1.3, y-.07, y+.07, -.03, -.022, "alu_white", bottom=False)
        for q in (-3.75, 3.75): s.box(-50, 50, y+q-.15, y+q+.15, -.06, .09, "stone", bottom=False)
        for k in range(7): s.box(-2.6+k*.8, -2.2+k*.8, y-3.3, y+3.3, -.03, -.02, "alu_white", bottom=False)
    for sy in (-1, 1):
        for x in (-30, -23.4, -8.4, 8.4, 23.4, 30):
            s.prism(rounded(x-1.3, x+1.3, sy*18-1.3, sy*18+1.3, .5, 3), 0, .4, "planter", bottom=False)
            g.add(rng.choice(P["palms"]), x, sy*18, .3, rng.random()*6, rng.uniform(.92,1.12)); shrub_row(g, rng, x-.8, x+.8, sy*18-.8, sy*18+.8, .35, P["shrubs"], 5)
        for x in (-19.5, -15.8, 15.8, 19.5): 
            s.box(x-1.7, x+1.7, sy*15.4-.5, sy*15.4+.5, 0, .5, "planter", bottom=False); shrub_row(g, rng, x-1.5, x+1.5, sy*15.4-.25, sy*15.4+.25, .5, P["shrubs"], 10)
        for x in (-13, 13): s.box(x-1.1, x+1.1, sy*17.6-.25, sy*17.6+.25, .0, .45, "timber", bottom=False)
        for x in (-42, -26.5, -11.2, 11.2, 26.5, 42):
            s.box(x-.05, x+.05, sy*23.2-.05, sy*23.2+.05, 0, 5, "alu_grey", bottom=False); s.box(x-.12, x+.12, *sorted((sy*23.1, sy*24.6)), 4.95, 5.05, "alu_grey"); s.box(x-.1, x+.1, *sorted((sy*23.7, sy*24.5)), 4.92, 4.95, "light")
        for x in (-45, -39.5, 39.5, 45): g.add(rng.choice(P["trees"]), x, sy*rng.uniform(15,20), -.1, rng.random()*6, rng.uniform(1.0,1.35))
    for x in (-46, -40.5, 40, 45.5):
        for y in (-9, -1, 7): g.add(rng.choice(P["trees"]), x+rng.uniform(-1,1), y+rng.uniform(-1,1), -.1, rng.random()*6, rng.uniform(1.0,1.4))
    for sx in (-1, 1): s.box(*sorted((sx*28.2, sx*31.4)), -9, 9, 0, .45, "planter", bottom=False); shrub_row(g, rng, *sorted((sx*28.6, sx*31)), -8.6, 8.6, .45, P["shrubs"], 40)
    for x, y, d, m in ((-34,-30.3,0,"paint_dark"),(-17,-26.9,1,"alu_white"),(12,-30.3,0,"champagne"),(31,-26.9,1,"paint_dark"),(-24,26.9,0,"alu_white"),(20,30.3,1,"paint_dark")):
        s.add(car(m), x, y, -.03, math.pi*d)
    return s, g
