"""Tower parts. Metres, Z up, south (the drawn elevation) faces -Y."""
import math, random
from kit import MB, smooth, lerp, rounded, resample, even, cell_uv

PZ, AZ = 14.4, 18.0                 # podium roof, amenity ceiling
N, TOP_L = 33, 45                   # typical floors, top level number
ZT, ZC, ZTOP = 115.8, 120.8, 130.0  # terrace, crown base, tip
H = (ZT - AZ) / N
REFUGE = (30, 40)

# ---------- plan outlines (right half, south side -> north side) ----------
def wing_path(inset=0.0, x_in=5.2, r=3.2):
    """open polyline round the east wing from (x_in,-y) to (x_in,+y)"""
    x1, y1 = 20.2 - inset, 8.0 - inset; r = max(.4, r - inset*.6); p = [(x_in, -y1)]
    for a in range(0, 91, 10):
        t = math.radians(a - 90); p.append((x1-r+r*math.cos(t), -y1+r+r*math.sin(t)))
    for a in range(0, 91, 10):
        t = math.radians(a); p.append((x1-r+r*math.cos(t), y1-r+r*math.sin(t)))
    return p + [(x_in, y1)]

def wing_slab_path():
    """slab edge, with the planted end balcony of the plan"""
    p = wing_path(); k = 1 + 10
    bump = [(20.2,-4.4),(20.8,-4.25),(21.15,-3.7),(21.15,3.7),(20.8,4.25),(20.2,4.4)]
    return p[:k] + bump + p[k:]

def seg_frame(p, q):
    dx, dy = q[0]-p[0], q[1]-p[1]; L = math.hypot(dx, dy) or 1
    return dx/L, dy/L, dy/L, -dx/L     # tangent, outward normal (path runs CCW)

def glazed(mb, path, z0, z1, step, rng, row=None, spandrel=.42, mull=.07, depth=.16, frame="alu_grey", sp="spandrel", pane="glass", skip=None):
    """unitised curtain wall: textured pane, spandrel band, mullion per module"""
    pts = even(path, step)
    for p, q in zip(pts, pts[1:]):
        r = rng.randrange(3) if row is None else row; uv = cell_uv(r, rng.randrange(8), rng.random() < .5)
        if not (skip and skip((p[0]+q[0])/2, (p[1]+q[1])/2)): mb.face([(*p,z0),(*q,z0),(*q,z1-spandrel),(*p,z1-spandrel)], pane, uv)
        if spandrel: mb.face([(*p,z1-spandrel),(*q,z1-spandrel),(*q,z1),(*p,z1)], sp)
        tx, ty, nx, ny = seg_frame(p, q); w = mull/2
        a, b = (p[0]-tx*w, p[1]-ty*w), (p[0]+tx*w, p[1]+ty*w)
        c, d = (b[0]+nx*depth, b[1]+ny*depth), (a[0]+nx*depth, a[1]+ny*depth)
        for s, e in ((b,c),(c,d),(d,a)): mb.face([(*e,z0),(*s,z0),(*s,z1),(*e,z1)], frame)

def balustrade(mb, path, z, h=1.05, rail="alu_white", posts=True, step=1.4):
    pts = resample(path, step)
    for p, q in zip(pts, pts[1:]):
        mb.face([(*p,z),(*q,z),(*q,z+h),(*p,z+h)], "balustrade")
        mb.bar((*p,z+h+.05), (*q,z+h+.05), .07, .05, rail)
    if posts:
        for p in pts[::2]: mb.box(p[0]-.025, p[0]+.025, p[1]-.025, p[1]+.025, z, z+h, rail, bottom=False)

def offset_in(path, d):
    out = []
    for i, p in enumerate(path):
        a, b = path[max(i-1,0)], path[min(i+1,len(path)-1)]; _, _, nx, ny = seg_frame(a, b); out.append((p[0]-nx*d, p[1]-ny*d))
    return out

def cut(path, x_min):
    return [p for p in path if p[0] >= x_min]

# ---------- typical / refuge floor ----------
def floor_shell(seed, refuge=False, P=None, tour=False):
    """tour: the two storeys the story camera flies through (clear glass / open bays on the east wing)"""
    rng = random.Random(seed); h = MB(); slab = wing_slab_path()
    outline = slab + [(5.2, 6.9), (4.0, 6.9), (4.0, -6.9), (5.2, -6.9)]
    h.prism(outline, -.16, 0, "concrete", "floor")
    for p, q in zip(slab, slab[1:]):                       # bright curved slab edge
        _, _, nx, ny = seg_frame(p, q)
        h.prism([(p[0]-nx*.05,p[1]-ny*.05),(p[0]+nx*.07,p[1]+ny*.07),(q[0]+nx*.07,q[1]+ny*.07),(q[0]-nx*.05,q[1]-ny*.05)], -.30, .10, "alu_white")
    wall = wing_path(1.45); bay = lambda x, y: abs(y) > 6 and 13.4 < x < 16.1
    if tour and not refuge: pass
    elif refuge:                                             # open, louvred refuge level
        pts = even(wall, 1.5)
        for p, q in zip(pts, pts[1:]):
            if tour and bay((p[0]+q[0])/2, p[1]): continue
            for k in range(7): h.bar((*p, .95+k*.27), (*q, .95+k*.27), .16, .05, "champagne")
            h.face([(*p,0),(*q,0),(*q,.62),(*p,.62)], "spandrel")
            h.box(p[0]-.06, p[0]+.06, p[1]-.06, p[1]+.06, 0, H-.16, "alu_grey", bottom=False)
    else:
        glazed(h, wall, 0, H-.16, 1.45, rng)
    bal = offset_in(slab, .08)
    balustrade(h, [(13.2,-7.92)] + cut(bal, 13.0) + [(13.2,7.92)], 0)
    for s in (-1, 1):
        balustrade(h, [(5.25, s*7.92), (9.4, s*7.92)][::-s], 0, posts=False)
        for x in (13.3, 16.2):                             # balcony party fins
            h.box(x-.07, x+.07, min(s*6.55, s*7.75), max(s*6.55, s*7.75), 0, H-.16, "stone", bottom=False)
        h.box(20.55, 21.0, min(s*1.2, s*3.5), max(s*1.2, s*3.5), 0, .5, "planter", bottom=False)
        if P: shrub_row(h, rng, 20.65, 20.9, *sorted((s*1.4, s*3.3)), .42, P["small"], 6)
    h.sym(0)
    if tour and not refuge:
        w = MB(); glazed(w, wall, 0, H-.16, 1.45, rng); h.add(w.mirrored(0))
        glazed(h, wall, 0, H-.16, 1.45, rng, spandrel=.2, pane="clear", skip=bay)
    for s in (-1, 1):                                      # central low-iron curtain wall
        c = MB(); top = tour and not refuge and s > 0
        glazed(c, [(-4.6,-6.95),(4.6,-6.95)], -.16, H-.16, 1.15, rng, row=3, spandrel=.30, mull=.06, depth=.22, frame="alu_white", sp="glass_band", pane="clear" if top else "glass", skip=(lambda x, y: 0 < x < 1.15) if top else None)
        h.add(c if s < 0 else c.mirrored(1))
    h.box(-4.0, 4.0, -6.9, 6.9, -.16, 0, "floor")
    if refuge and not tour: refuge_fitout(h)
    if not tour: core(h)                                   # tour storeys get their rooms from interiors.py
    return h

WH = 2.35                                                  # cut-plan wall height
def wall(h, x0, y0, x1, y1, t=.2, m="wall_dark"):
    h.box(min(x0,x1)-t/2, max(x0,x1)+t/2, min(y0,y1)-t/2, max(y0,y1)+t/2, 0, WH, m, bottom=False)

def stair(h, x0, x1, y0, y1):
    """scissor fire stair inside a shaft"""
    n, w, my = 9, (x1-x0-1.8)/9, (y0+y1)/2
    for i in range(n):
        x = x0+.9+i*w; h.box(x, x+w, y0+.15, my-.1, 0, .15*(i+1), "core", bottom=False)
        h.box(x, x+w, my+.1, y1-.15, 0, .15*(2*n-i)*.82, "core", bottom=False)
    h.box(x0+.9, x1-.9, my-.06, my+.06, 0, 1.9, "alu_grey", bottom=False)

def core(h):
    """lift lobby, 2x4 lifts, two fire stairs and shafts, from the refuge plan"""
    c = MB()
    for x in (2.4, 4.6, 6.8): wall(c, x, .2, x, 5.1)
    for y in (.2, 2.65, 5.1): wall(c, 2.4, y, 6.8, y)
    for i in range(2):
        for j in range(2):
            cx, cy = 3.5+i*2.2, 1.43+j*2.45
            c.box(cx-.85, cx+.85, cy-.95, cy+.95, .02, 2.1, "core", bottom=False)
            c.box(cx-.5, cx+.5, cy-.55, cy+.55, 2.1, 2.16, "light", bottom=False)
    for y in (1.43, 3.88):                                 # lift doors, stair doors
        c.box(2.26, 2.3, y-.55, y+.55, 0, 2.1, "alu_grey", bottom=False); c.box(2.25, 2.262, y-.01, y+.01, 0, 2.1, "wall_dark", bottom=False)
    c.box(1.1, 2.1, -1.02, -.97, 0, 2.1, "champagne", bottom=False); c.box(8.48, 8.53, -3.4, -2.4, 0, 2.1, "champagne", bottom=False)
    for x in (.8, 6.8): wall(c, x, -1.1, x, -5.8)
    for y in (-1.1, -5.8): wall(c, .8, y, 6.8, y)
    stair(c, .9, 6.7, -5.7, -1.2)
    for y in (-2.6, -4.2): wall(c, 6.8, y, 8.4, y, .12)
    wall(c, 8.4, -5.9, 8.4, -1.1); wall(c, 8.4, 1.2, 8.4, 5.1); wall(c, 6.8, -1.1, 8.4, -1.1, .12); wall(c, 6.8, 5.1, 8.4, 5.1, .12)
    h.add(c.sym(0)); wall(h, -.8, -3.4, .8, -3.4, .12)

def refuge_fitout(h):
    c = MB()
    for a in ((11.8,-5.9,11.8,-1.1),(8.4,-1.1,11.8,-1.1)): wall(c, *a)
    for i in range(3): c.box(9.0+i*.95, 9.75+i*.95, -5.4, -4.4, 0, 1.7, "alu_grey", bottom=False)
    for s in (-1, 1):                                      # corner seating rooms
        wall(c, 15.4, s*3.1, 18.4, s*3.1, .12); wall(c, 15.4, s*3.1, 15.4, s*4.6, .12)
        c.box(16.0, 17.8, min(s*5.3,s*5.9), max(s*5.3,s*5.9), 0, .45, "timber", bottom=False)
        c.box(16.5, 17.3, min(s*4.1,s*4.8), max(s*4.1,s*4.8), 0, .40, "stone", bottom=False)
        for x in (9.4, 13.6): c.box(x, x+2.6, s*5.6-.25, s*5.6+.25, 0, .45, "timber", bottom=False)
        c.box(17.0, 17.4, s*1.6-.2, s*1.6+.2, 0, H-.2, "concrete", bottom=False)
    for y in (-.6, 1.6): c.box(12.6, 15.2, y, y+.5, 0, .45, "timber", bottom=False)
    h.add(c.sym(0))

# ---------- continuous parametric ribs ----------
def rib_edges(z):
    top = smooth((z-40)/80); xi, xo = 7.7 + 2.5*top, 13.2
    return xi, xo
def rib_pt(t, z):
    """surface point of the east rib: t 0 inner .. 1 outer"""
    xi, xo = rib_edges(max(z, 26)); x = lerp(xi, xo, t)
    s = smooth((27-z)/12.6); xb = 11.4 + 2.2*t/.5 if t <= .5 else 13.6 + 4.4*(t-.5)/.5
    y = -(8.25 + 1.15*math.sin(math.pi*t)*(1-s)) ; y = lerp(y, -12.75, smooth((24-z)/9.6))
    return lerp(x, xb, s), y
def zs(a, b, step):
    n = max(1, round((b-a)/step)); return [lerp(a, b, i/n) for i in range(n+1)]

def ribs():
    r = MB(); top = 119.8; lv = zs(PZ, 34, .8) + zs(34, top, 3.4)[1:]
    for t0, t1, z0 in ((0, .5, PZ), (.5, 1, 19.5)):        # champagne infill skin
        Z = [z for z in lv if z >= z0]; T = [lerp(t0, t1, i/6) for i in range(7)]
        r.grid([[(*rib_pt(t, z), z) for t in T] for z in Z], "champagne", lambda a, b: (b/6, Z[a]/4))
    for t, flip in ((0, 1), (1, 0)):                       # returns to the facade
        Z = [z for z in lv if z >= (PZ if t == 0 else 19.5)]
        rows = [[(*rib_pt(t, z), z), (rib_pt(t, z)[0], -6.6, z)][::1 if flip else -1] for z in Z]
        r.grid([x[::-1] for x in rows], "champagne", sm=False)
    for i in range(9):                                     # raised fins, alternating finish
        t = i/8; p = [(*rib_pt(t, z), z) for z in lv]; edge = i in (0, 8)
        p = [(x, y-.42, z) for x, y, z in p]
        r.sweep_xz(p, .34 if edge else .17, .55, "alu_white" if edge or i == 4 else "champagne_light")
    for i in (1.5, 3.5, 5.5):                              # integrated light lines
        p = [(*rib_pt(i/8, z), z) for z in lv if z > 21]; r.sweep_xz([(x, y-.05, z) for x, y, z in p], .16, .08, "light")
    xi, xo = rib_edges(top); r.box(xi-.25, xo+.25, -10.0, -6.4, top, top+.35, "alu_white")
    for x, w, m in ((11.5,.34,"alu_white"),(12.1,.2,"champagne_light"),(12.7,.34,"alu_white"),(13.3,.2,"champagne_light"),(13.75,.34,"alu_white")):
        r.box(x-w/2, x+w/2, -13.25, -12.2, 0, PZ+.1, m)    # trunk down the podium
    r.box(11.4, 13.8, -12.8, -11.6, 0, PZ, "champagne")
    frame = [(4.95, -8.5, z) for z in zs(PZ, 119.2, 5)]    # white frame that opens into the crown
    n0 = len(frame)                                        # ...following the outer petal's inner edge to its tip
    for i in range(0, 19):
        v = i/18; frame.append((lerp(4.95, 13.1, v**1.75), -8.5 - .9*v*v, lerp(ZC+.5, 128.3, v)))
    r.sweep_xz(frame, .55, .45, "alu_white", taper=[1]*n0 + [1-.72*i/18 for i in range(19)]); r.box(4.75, 5.2, -8.2, -6.8, PZ, 121, "alu_white")
    r.sym(0); r.sym(1); return r

def fins():
    """slim vertical aluminium fins over the central glazing"""
    f = MB()
    for i in range(-3, 4): f.box(i*1.15-.04, i*1.15+.04, -7.55, -7.1, PZ, ZC+.2, "alu_grey")
    return f.sym(1)

# ---------- terrace and crown ----------
def shrub_row(plant, rng, x0, x1, y0, y1, z, S, n):
    for _ in range(n):
        s = rng.uniform(.35, .62); plant.add(rng.choice(S), rng.uniform(x0,x1), rng.uniform(y0,y1), z+s*.45, rng.random()*6, s, s*rng.uniform(.8,1.25))

def terrace(P, rng):
    t, g = MB(), MB(); slab = wing_path(-.05); z = ZT
    t.prism(slab + [(5.2,6.9),(4,6.9),(4,-6.9),(5.2,-6.9)], z-.16, z, "concrete", "paving")
    for p, q in zip(slab, slab[1:]):
        _, _, nx, ny = seg_frame(p, q)
        t.prism([(p[0]-nx*.28,p[1]-ny*.28),(p[0]+nx*.1,p[1]+ny*.1),(q[0]+nx*.1,q[1]+ny*.1),(q[0]-nx*.28,q[1]-ny*.28)], z-.5, z+.45, "alu_white")
    balustrade(t, [(13.4,-7.93)] + cut(offset_in(slab, .12), 13.4) + [(13.4,7.93)], z+.45, .85, "alu_grey")
    wallp = [(13.1,-6.9),(13.1,6.9)]; r2 = random.Random(5)
    glazed(t, wallp, z, ZC+.2, 1.4, r2, row=3, spandrel=.5)
    for s in (-1, 1):
        b = MB(); glazed(b, [(5.2,-6.95),(10.2,-6.95)], z, ZC+.4, 1.2, r2, row=3, spandrel=.4); t.add(b if s < 0 else b.mirrored(1))
        c = MB(); glazed(c, [(-4.6,-6.95),(4.6,-6.95)], z-.16, ZC+.3, 1.15, r2, row=3, spandrel=.3, mull=.06, depth=.22, frame="alu_white", sp="glass_band")
        if s > 0: c = c.mirrored(1)
        t.add(c)
        t.box(14.0, 18.6, *sorted((s*6.2, s*7.2)), z, z+.65, "planter", bottom=False)
        shrub_row(g, rng, 14.2, 18.4, *sorted((s*6.3, s*7.1)), z+.65, P["shrubs"], 15)
        for x in (14.8, 17.2): g.add(rng.choice(P["trees"]), x, s*6.6, z+.6, rng.random()*6, .52)
    t.box(18.4, 19.4, -3.6, 3.6, z, z+.65, "planter", bottom=False); shrub_row(g, rng, 18.5, 19.3, -3.5, 3.5, z+.65, P["shrubs"], 13)
    for x in (14.2, 17.6):                                 # pergola and loungers
        for y in (-2.6, 2.6): t.box(x-.07, x+.07, y-.07, y+.07, z, z+2.6, "timber", bottom=False)
    for i in range(12): t.box(13.9, 17.9, -2.7+i*.48, -2.6+i*.48, z+2.6, z+2.78, "timber")
    for y in (-1.5, 0, 1.5): t.box(15.0, 16.9, y-.35, y+.35, z+.15, z+.4, "stone")
    t.sym(0); g.sym(0)
    t.box(-13.1, 13.1, -6.9, 6.9, ZC, ZC+.3, "concrete", bottom=True)
    t.box(-6, 6, -3.4, 3.4, ZC+.3, ZC+3.6, "spandrel"); t.box(-6.2, 6.2, -3.6, 3.6, ZC+3.6, ZC+3.85, "alu_white")
    for x in (-9.6, 9.6): t.box(x-1.6, x+1.6, -2.4, 2.4, ZC+.3, ZC+2.2, "alu_grey")
    return t, g

def blade(tip, zt, root, base_x, y0, lean, z0=ZC+.5, z_root=ZC+.5):
    """one crown petal: near-vertical outer edge, concave inner edge, curling outward"""
    b = MB(); nv, nu = 18, 8; rows = []
    for i in range(nv+1):
        v = i/nv; xo = lerp(base_x, tip, v**.6); xi = lerp(root, tip, v**1.75); row = []
        for j in range(nu+1):
            u = j/nu; x = lerp(xi, xo, u); z = lerp(lerp(z_root, z0, u), zt, v)
            row.append((x, y0 - lean*v*v - .45*math.sin(math.pi*u)*(1-v), z))
        rows.append(row)
    uvf = lambda a, j: (rows[min(a,nv)][min(j,nu)][0]/2, rows[min(a,nv)][min(j,nu)][2]/2)
    b.grid(rows, "screen", uvf)
    back = [[(x, y+.16, z) for x, y, z in reversed(r)] for r in rows]
    b.grid(back, "screen", lambda a, j: (back[a][j][0]/2, back[a][j][2]/2))
    for e in (0, nu): b.sweep_xz([(r[e][0], r[e][1]-.07, r[e][2]) for r in rows], .13, .28, "champagne_light" if e == 0 else "alu_grey")
    return b

def crown():
    """returns (petals, trim); a petal is (mesh builder, hinge point, inward direction)"""
    c, petals = MB(), []
    def quad(b, hx, hy, dx, dy, mirror_x=True):
        for sx in ((1, -1) if mirror_x else (1,)):
            for sy in (1, -1):
                m = b if sx > 0 else b.mirrored(0); m = m if sy > 0 else m.mirrored(1)
                petals.append((m, (sx*hx, sy*hy, ZC+.5), (sx*dx, sy*dy)))
    for tip, zt, root, bx, y, lean in ((13.15,128.2,5.0,13.0,-8.0,.9),(10.7,129.5,3.6,11.0,-7.75,.75),(7.9,129.4,2.0,8.8,-7.5,.6),(5.0,129.5,.5,6.2,-7.25,.45),(2.3,127.6,0,3.6,-7.05,.35)):
        quad(blade(tip, zt, root, bx, y, lean), (root+bx)/2, y, 0, 1)
    # petals closing the east and west ends
    for tip, zt, root, bx, y, lean in ((8.3,128.0,2.2,7.2,-13.25,.5),(4.4,128.9,.3,4.8,-13.0,.4)): quad(MB().add(blade(tip, zt, root, bx, y, lean), rot=math.pi/2), -y, (root+bx)/2, -1, 0)
    half = blade(0.0, ZTOP, 0.0, 1.7, -6.85, .3); half.sym(0); quad(half, 0, -6.85, 0, 1, False)
    c.box(0, 13.3, -8.55, -6.9, ZC+.2, ZC+.52, "alu_white"); c.box(12.9, 13.75, -8.0, 0, ZC+.2, ZC+.52, "alu_white")
    c.sym(0); c.sym(1); return petals, c
