"""Story interiors: entrance lobby, L45 apartment, lift lobbies and the lift cab.
Metres, Z up, true building positions. Each zone is one builder whose faces carry a part name."""
import math, random
import bmesh
from kit import MB, lerp, resample, even
from tower import H, AZ, PZ, TOP_L, N, wing_path, glazed, floor_shell, WH
from site_parts import palm, blob, Y as POD_Y

L45 = AZ + (N-1)*H                                         # finished floor level of the apartment
CEIL = 2.70
CAB = (2.42, 4.62, .33, 2.53, 2.5)                         # x0, x1, y0, y1, height
DOOR_Y, DOOR_W, DOOR_H = 1.43, 1.16, 2.2

class Zone(MB):
    def __init__(self): super().__init__(); self.part = "static"; self.parts = []
    def mark(self, name): self._sync(); self.part = name
    def _sync(self): self.parts += [self.part]*(len(self.f)-len(self.parts))
    def rbox(self, x0, x1, y0, y1, z0, z1, mat, r=.04, seg=2):
        """box with rounded edges (upholstery, joinery)"""
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts: v.co = ((x0+x1)/2+v.co.x*(x1-x0), (y0+y1)/2+v.co.y*(y1-y0), (z0+z1)/2+v.co.z*(z1-z0))
        r = min(r, (x1-x0)*.48, (y1-y0)*.48, (z1-z0)*.48)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, segments=seg, profile=.5, affect="EDGES")
        i = len(self.v); bm.verts.index_update(); self.v += [tuple(v.co) for v in bm.verts]
        for f in bm.faces: self.f.append(tuple(i+v.index for v in f.verts)); self.m.append(mat); self.uv.append(None); self.s.append(True)
        bm.free()
    def cyl(self, x, y, z0, z1, r, mat, n=20, r1=None):
        r1 = r if r1 is None else r1; c = [(math.cos(2*math.pi*k/n), math.sin(2*math.pi*k/n)) for k in range(n)]
        self.grid([[(x+a*r, y+b*r, z0) for a, b in c], [(x+a*r1, y+b*r1, z1) for a, b in c]], mat, closed=True)
        self.face([(x+a*r1, y+b*r1, z1) for a, b in c], mat); self.face([(x+a*r, y+b*r, z0) for a, b in reversed(c)], mat)
    def lathe(self, x, y, prof, mat, n=24):
        self.grid([[(x+r*math.cos(2*math.pi*k/n), y+r*math.sin(2*math.pi*k/n), z) for k in range(n)] for r, z in prof], mat, closed=True)
    def slab(self, o, z, mat, up=True): self.face([(*p, z) for p in (o if up else reversed(o))], mat)
    def wall_x(self, x, y0, y1, z0, z1, mat, east=True):
        """single-sided wall plane at x, facing +x (east) or -x"""
        p = [(x,y0,z0),(x,y1,z0),(x,y1,z1),(x,y0,z1)]; self.face(p if east else p[::-1], mat)
    def wall_y(self, y, x0, x1, z0, z1, mat, north=True):
        p = [(x1,y,z0),(x0,y,z0),(x0,y,z1),(x1,y,z1)]; self.face(p if north else p[::-1], mat)

def plant(z, x, y, h, seed, pot=.26):
    z.lathe(x, y, [(pot*.7,0),(pot,.05),(pot*1.12,.46),(pot*1.0,.5),(pot*.9,.46),(0,.45)], "pot"); z.add(palm(seed, h), x, y, .42, seed*1.3, .62)

def chair(z, x, y, rot, mat="linen"):
    c = Zone(); c.rbox(-.24,.24,-.24,.24,.42,.50,mat,.035); c.rbox(-.23,.23,.19,.25,.5,.86,mat,.03)
    for a in (-.2,.2):
        for b in (-.2,.2): c.cyl(a, b, 0, .43, .014, "bronze", 8)
    z.add(c, x, y, 0, rot)

def sofa(z, x0, x1, y0, y1, back, mat="linen"):
    """back: side the backrest is on, one of W E S N"""
    z.rbox(x0+.05,x1-.05,y0+.05,y1-.05,.06,.24,"walnut",.02); z.rbox(x0,x1,y0,y1,.2,.43,mat,.07,3); t = .2
    if back in "WE":
        b0, b1 = (x0, x0+t) if back == "W" else (x1-t, x1); z.rbox(b0,b1,y0,y1,.36,.80,mat,.08,3)
        n = max(2, round((y1-y0)/.95)); s0, s1 = (x0+t, x1) if back == "W" else (x0, x1-t)
        for i in range(n):
            a, b = lerp(y0,y1,i/n), lerp(y0,y1,(i+1)/n); z.rbox(s0,s1,a+.01,b-.01,.40,.55,mat,.06,3)
            c0, c1 = (s0, s0+.2) if back == "W" else (s1-.2, s1); z.rbox(c0,c1,a+.06,b-.06,.52,.86,"linen_dark" if i % 2 else mat,.08,3)
    else:
        b0, b1 = (y0, y0+t) if back == "S" else (y1-t, y1); z.rbox(x0,x1,b0,b1,.36,.80,mat,.08,3)
        n = max(2, round((x1-x0)/.95)); s0, s1 = (y0+t, y1) if back == "S" else (y0, y1-t)
        for i in range(n):
            a, b = lerp(x0,x1,i/n), lerp(x0,x1,(i+1)/n); z.rbox(a+.01,b-.01,s0,s1,.40,.55,mat,.06,3)
            c0, c1 = (s0, s0+.2) if back == "S" else (s1-.2, s1); z.rbox(a+.06,b-.06,c0,c1,.52,.86,"linen_dark" if i % 2 else mat,.08,3)

def curtain(z, pts, h, mat="sheer"):
    """pleated drape along a polyline"""
    p = even(pts, .05); rows = []
    for zz in (.02, h):
        r = []
        for i, q in enumerate(p):
            a, b = p[max(i-1,0)], p[min(i+1,len(p)-1)]; dx, dy = b[0]-a[0], b[1]-a[1]; L = math.hypot(dx,dy) or 1; w = .035*math.sin(i*1.35)
            r.append((q[0]-dy/L*w, q[1]+dx/L*w, zz))
        rows.append(r)
    z.grid(rows, mat); z.grid([r[::-1] for r in rows], mat)

# ---------- apartment (east wing, level 45) ----------
def apartment():
    """camera lane: x 14.3-15.7, straight through from the south balcony door to the north one"""
    z = Zone(); plan = [(8.5,-6.5)] + wing_path(1.50, x_in=8.6)[1:-1] + [(8.5,6.5)]
    z.slab(plan, .012, "oak_floor"); z.slab(plan, CEIL, "plaster", up=False)
    inner = [(8.95,-6.0),(14.0,-6.0),(14.0,-1.2),(8.95,-1.2)]
    for a, b in zip(inner, inner[1:]+inner[:1]): z.bar((*a,CEIL-.005), (*b,CEIL-.005), .07, .02, "glow")           # cove line
    for x in (12.2, 14.9, 17.2):
        for y in (-4.6, -1.6, 1.6, 4.6): z.cyl(x, y, CEIL-.012, CEIL, .05, "glow", 12)
    # west wall: fluted oak with fireplace, entry door, kitchen
    z.wall_x(8.5, -6.5, 6.5, 0, CEIL, "plaster")
    for i in range(46): y = -6.3+i*.108; (z.box(8.5, 8.56, y, y+.07, 0, CEIL, "walnut", bottom=False) if not -4.75 < y < -2.55 else None)
    z.box(8.5, 8.78, -4.75, -2.5, 0, CEIL, "marble", bottom=False); z.box(8.60, 8.79, -4.45, -2.8, .42, .86, "soot"); z.box(8.70, 8.80, -4.3, -2.95, .46, .52, "ember")
    z.rbox(8.79, 8.83, -4.45, -2.8, 1.25, 2.15, "screen_off", .01)
    z.box(8.5, 8.56, -.75, .25, 0, 2.2, "walnut", bottom=False); z.cyl(8.60, .12, .95, 1.2, .012, "bronze", 8)
    # living
    z.rbox(9.7, 13.95, -5.75, -1.35, .012, .035, "rug", .01, 1)
    sofa(z, 12.75, 13.75, -5.35, -2.05, "E"); sofa(z, 10.3, 12.5, -6.2, -5.25, "S")
    z.cyl(11.25, -3.75, .30, .36, .52, "marble", 36); z.cyl(11.25, -3.75, .03, .30, .2, "bronze", 24); z.cyl(11.9, -3.05, .36, .40, .34, "walnut", 32); z.cyl(11.9, -3.05, .03, .36, .03, "bronze", 12)
    z.rbox(11.05,11.4,-3.95,-3.7,.36,.39,"linen_dark",.008,1); z.rbox(11.08,11.36,-3.92,-3.73,.39,.415,"clay",.008,1); z.lathe(11.45,-3.5,[(.04,.36),(.08,.42),(.07,.52),(.03,.58),(.035,.62)],"clay",18)
    z.rbox(10.2,10.95,-2.15,-1.45,.2,.44,"clay_fabric",.09,3); z.rbox(10.2,10.95,-1.55,-1.35,.36,.82,"clay_fabric",.08,3)
    for a in (10.3,10.85):
        for b in (-2.05,-1.5): z.cyl(a,b,0,.22,.015,"bronze",8)
    z.cyl(13.35,-1.45,.01,.04,.16,"bronze",24); z.cyl(13.35,-1.45,.04,1.55,.011,"bronze",8); z.lathe(13.35,-1.45,[(.13,1.82),(.22,1.5)],"shade",28); z.cyl(13.35,-1.45,1.58,1.66,.05,"glow",12)
    plant(z, 9.15, -5.95, 1.0, 3); plant(z, 16.9, -5.2, 1.15, 5, .3)
    z.rbox(16.75,17.55,-3.3,-2.45,.2,.44,"linen",.1,3); z.rbox(17.4,17.6,-3.3,-2.45,.36,.84,"linen",.08,3); z.cyl(17.1,-1.95,.0,.46,.02,"bronze",10); z.cyl(17.1,-1.95,.46,.49,.2,"marble",24)
    for a in (16.85,17.5):
        for b in (-3.2,-2.55): z.cyl(a,b,0,.22,.015,"bronze",8)
    # kitchen
    z.box(8.5, 9.15, 1.1, 5.95, 0, 2.55, "walnut", bottom=False); z.box(9.15,9.162,2.3,4.6,.92,1.45,"marble",bottom=False)
    for y in (1.7,2.3,2.9,3.5,4.1,4.6,5.3): z.box(9.15,9.156,y-.004,y+.004,.1,2.5,"soot",bottom=False)
    z.box(9.15,9.20,2.3,4.6,1.45,1.47,"glow"); z.box(9.15,9.165,4.75,5.3,1.0,1.6,"screen_off",bottom=False)
    z.rbox(10.6, 11.65, 2.0, 5.0, .0, .86, "walnut", .015, 1); z.rbox(10.5, 11.95, 1.95, 5.05, .86, .92, "marble", .012, 1)
    z.box(10.8,11.2,2.5,3.1,.921,.925,"soot",bottom=False); z.cyl(10.7,4.3,.92,1.22,.013,"bronze",10); z.box(10.7,10.92,4.288,4.312,1.2,1.22,"bronze")
    z.lathe(11.45,4.5,[(.05,.93),(.19,.98),(.21,1.03)],"clay",24)
    for k in range(5): z.add(blob(60+k,"lemon",1,.85,.1), 11.45+.08*math.cos(k*1.3), 4.5+.08*math.sin(k*1.3), 1.03, 0, .045)
    for y in (2.45, 3.2, 3.95):
        z.cyl(12.45,y,.62,.70,.19,"linen_dark",24); z.cyl(12.45,y,0,.02,.18,"bronze",24); z.cyl(12.45,y,.02,.62,.02,"bronze",10)
    for y in (2.6, 3.5, 4.4): z.cyl(11.2,y,1.95,CEIL,.006,"bronze",6); z.lathe(11.2,y,[(.03,1.98),(.15,1.80),(.16,1.72)],"bronze",24); z.cyl(11.2,y,1.73,1.76,.12,"glow",20)
    # dining
    z.rbox(16.55,17.55,.7,3.5,.71,.76,"walnut",.02,1)
    for a in (1.2,3.0): z.rbox(16.85,17.25,a-.06,a+.06,0,.71,"walnut",.015,1)
    for y in (1.15,2.1,3.05): chair(z,16.35,y,math.pi/2); chair(z,17.75,y,-math.pi/2)
    z.lathe(17.05,2.1,[(.05,.76),(.09,.86),(.05,1.0),(.06,1.04)],"pot",20)
    for k in range(9): a = k*2.4; z.add(blob(80+k,"leaf_in",1,.9,.4), 17.05+.11*math.cos(a), 2.1+.11*math.sin(a), 1.16+.06*(k%3), 0, .075)
    for y in (1.5,2.1,2.7): z.cyl(17.05,y,1.8,CEIL,.005,"bronze",6); z.add(blob(90,"glow_soft",2,1,0), 17.05, y, 1.72, 0, .11)
    plant(z, 16.9, 5.1, 1.15, 8, .3)
    # drapes gathered at the corners and beside the openings
    for s in (-1, 1):
        curtain(z, [(9.0,s*6.38),(9.9,s*6.38)], CEIL); curtain(z, [(12.6,s*6.38),(13.25,s*6.38)], CEIL); curtain(z, [(16.25,s*6.38),(16.75,s*6.38)], CEIL)
    for s in (-1, 1): curtain(z, [(18.58,s*2.6),(18.58,s*3.1)], CEIL)
    z._sync(); z.v = [(x,y,h+L45) for x, y, h in z.v]; return z

# ---------- refuge floor (east wing, level 40) ----------
def refuge():
    """camera lane: x 13.9-15.3, open bay to open bay"""
    z = Zone(); L40 = AZ + (40-TOP_L+N-1)*H; plan = [(8.4,-6.5)] + wing_path(1.50, x_in=8.6)[1:-1] + [(8.4,6.5)]
    z.slab(plan, .012, "screed"); z.slab(plan, 2.74, "plaster", up=False); z.slab([(6.9,-1.1),(8.4,-1.1),(8.4,1.2),(6.9,1.2)], .012, "screed"); z.slab([(6.9,-1.1),(8.4,-1.1),(8.4,1.2),(6.9,1.2)], 2.5, "plaster", up=False)
    for a, b in (((14.6,-6.3),(14.6,.05)),((14.6,.05),(14.6,6.3)),((14.535,.05),(7.0,.05))): z.bar((*a,.017),(*b,.017),.12,.003,"clay")  # way-out line
    for x in (10.0, 12.4, 16.6): z.box(x-.03, x+.03, (-.9 if x < 12 else -5.4), 5.4, 2.725, 2.74, "glow")
    z.wall_x(8.4, 1.2, 6.5, 0, 2.74, "stone_wall"); z.wall_x(8.4, -1.1, 1.2, 2.5, 2.74, "stone_wall"); z.wall_x(8.4, -6.5, -5.9, 0, 2.74, "stone_wall")
    z.wall_y(-1.1, 6.9, 11.8, 0, 2.74, "stone_wall"); z.wall_y(1.2, 6.9, 8.4, 0, 2.5, "stone_wall", north=False); z.wall_x(11.8, -5.9, -1.1, 0, 2.74, "stone_wall"); z.wall_y(-5.9, 8.4, 11.8, 0, 2.74, "stone_wall", north=False)
    z.wall_x(6.9, -1.1, 1.2, 0, 2.5, "plaster"); z.box(6.9, 6.95, -.5, .6, 0, 2.15, "clay", bottom=False); z.box(6.95,6.98,-.35,.45,1.0,1.05,"bronze"); z.box(6.95, 6.97, -.25, .35, 2.24, 2.42, "exit")
    z.box(11.8, 11.83, -3.4, -2.4, 0, 2.15, "walnut", bottom=False); z.box(11.83,11.85,-2.55,-2.5,.95,1.15,"bronze")
    z.box(8.4, 8.62, 2.0, 2.9, .95, 1.9, "clay"); z.box(8.4, 8.63, 1.95, 2.95, 1.9, 1.93, "glow")
    z.lathe(11.2, 3.5, [(1.25,.0),(1.25,.10)], "soot", 40); z.lathe(11.2, 3.5, [(1.35,.40),(1.35,.46),(.82,.46)], "walnut", 40); z.lathe(11.2, 3.5, [(1.22,.1),(1.22,.40),(1.35,.40)], "pot", 40); z.lathe(11.2, 3.5, [(.82,.46),(.82,.82),(.74,.82),(.72,.7),(0,.7)], "pot", 40)
    z.add(palm(21, 2.0), 11.2, 3.5, .66, 0, .62); z.add(palm(22, 1.3), 11.5, 3.2, .66, 2, .5)
    for x0, x1, y in ((9.0,12.8,6.0),(12.4,13.5,-6.0)): z.rbox(x0,x1,y-.22,y+.22,.36,.45,"walnut",.015,1); z.box(x0+.2,x0+.28,y-.18,y+.18,0,.36,"bronze",bottom=False); z.box(x1-.28,x1-.2,y-.18,y+.18,0,.36,"bronze",bottom=False)
    z.rbox(17.95,18.5,-2.8,2.8,0,.55,"pot",.03,1); z.rbox(17.35,17.85,-2.4,2.4,.36,.45,"walnut",.015,1)
    for y in (-2,0,2): z.box(17.45,17.75,y-.04,y+.04,0,.36,"bronze",bottom=False)
    for k in range(7): z.add(blob(120+k,"leaf" if k%2 else "leaf_dark",2,.9,.55), 18.2, -2.4+k*.8, .72, k, .34)
    for y in (-4.3, 4.3): z.cyl(16.9, y, 0, 2.74, .2, "plaster", 28)
    z._sync(); z.v = [(x,y,h+L40) for x, y, h in z.v]; return z

# ---------- lift hall pieces ----------
def lift_fronts(z, h, hero_open):
    """corridor walls x = +-2.3 with four lift portals; the south-east one is the story's lift"""
    for sx in (-1, 1):
        for y in (DOOR_Y, 3.88):
            hero = sx > 0 and y == DOOR_Y
            if not (hero and hero_open):
                for k in (-1, 1): z.box(*sorted((sx*2.30, sx*2.33)), y+min(0,k)*DOOR_W/2+.004, y+max(0,k)*DOOR_W/2-.004, 0, DOOR_H, "brass", bottom=False)
            for k in (-1, 1): z.box(*sorted((sx*2.22, sx*2.34)), y+k*(DOOR_W/2+.05)-.05, y+k*(DOOR_W/2+.05)+.05, 0, DOOR_H+.1, "bronze", bottom=False)
            z.box(*sorted((sx*2.22, sx*2.34)), y-DOOR_W/2-.1, y+DOOR_W/2+.1, DOOR_H, DOOR_H+.1, "bronze"); z.box(*sorted((sx*2.215, sx*2.225)), y-.12, y+.12, DOOR_H+.03, DOOR_H+.07, "glow")
        ys = [0, DOOR_Y-DOOR_W/2, DOOR_Y+DOOR_W/2, 3.88-DOOR_W/2, 3.88+DOOR_W/2, 6.8]
        for i in (0, 2, 4): z.wall_x(sx*2.3, ys[i], ys[i+1], 0, h, "stone_wall", east=sx < 0)
        for i in (1, 3): z.wall_x(sx*2.3, ys[i], ys[i+1], DOOR_H, h, "stone_wall", east=sx < 0)
        z.box(*sorted((sx*2.22, sx*2.3)), 2.62, 2.69, .95, 1.2, "bronze"); z.box(*sorted((sx*2.21, sx*2.22)), 2.64, 2.67, 1.06, 1.09, "glow")

def lift_hall_45():
    z = Zone(); z.slab([(-2.3,-1.0),(2.3,-1.0),(2.3,6.85),(-2.3,6.85)], .012, "stone_floor"); z.slab([(-2.3,-1.0),(2.3,-1.0),(2.3,6.85),(-2.3,6.85)], CEIL, "plaster", up=False)
    lift_fronts(z, CEIL, True); z.wall_y(-1.0, -2.3, 2.3, 0, CEIL, "walnut")
    for i in range(40): z.box(-2.28+i*.115, -2.21+i*.115, -1.0, -.95, 0, CEIL, "walnut", bottom=False)
    for sx in (-1, 1): z.wall_x(sx*2.3, -1.0, 0, 0, CEIL, "stone_wall", east=sx < 0); z.box(*sorted((sx*2.1, sx*2.17)), -.9, 6.7, CEIL-.015, CEIL, "glow")
    z.box(-.85, .85, -.95, -.6, .72, .78, "marble"); z.box(-.8,-.74,-.92,-.63,0,.72,"bronze",bottom=False); z.box(.74,.8,-.92,-.63,0,.72,"bronze",bottom=False)
    z.lathe(0,-.78,[(.06,.78),(.13,.9),(.1,1.06),(.05,1.14),(.06,1.18)],"clay",24)
    for k in range(7): z.add(blob(70+k,"leaf_in",1,1.1,.5), .13*math.cos(k*2.4), -.78+.06*math.sin(k*2.4), 1.3+.07*(k%3), 0, .11)
    z._sync(); z.v = [(x,y,h+L45) for x, y, h in z.v]; return z

# ---------- entrance lobby ----------
LX, LY0, LY1, LH = 7.45, -POD_Y+.12, 0.0, 13.7
def lobby():
    """camera lane: |x| < 1.5 from the doors to the lifts"""
    z = Zone(); o = [(-LX,LY0),(LX,LY0),(LX,LY1),(-LX,LY1)]
    z.slab(o, .012, "stone_floor"); z.slab(o, LH, "plaster", up=False)
    for a, b in (((-1.9,LY0+.4),(-1.9,6.6)),((1.9,LY0+.4),(1.9,6.6))): z.bar((*a,.016),(*b,.016),.05,.003,"brass")
    for s in (-1, 1):                                      # side walls: stone base, tall walnut fins, light slots
        z.wall_x(s*LX, LY0, LY1, 0, LH, "stone_wall", east=s < 0)
        for i in range(30):
            y = LY0+.5+i*.375; z.box(*sorted((s*(LX-.16), s*LX)), y, y+.12, 3.3, LH, "walnut")
        for i in range(0, 30, 5): y = LY0+.76+i*.375; z.box(*sorted((s*(LX-.02), s*LX)), y-.02, y+.03, 3.3, LH, "glow_soft")
        z.box(*sorted((s*(LX-.22), s*LX)), LY0, LY1, 3.1, 3.3, "brass")
    # rear wall with lift hall portal
    for x0, x1 in ((-LX,-2.3),(2.3,LX)): z.wall_y(LY1, x0, x1, 0, LH, "marble_wall", north=False)
    z.wall_y(LY1, -2.3, 2.3, 3.0, LH, "marble_wall", north=False)
    for k in (-1, 1): z.box(k*2.38-.1, k*2.38+.1, LY1-.28, LY1+.05, 0, 3.12, "brass", bottom=False)
    z.box(-2.48, 2.48, LY1-.28, LY1+.05, 3.0, 3.14, "brass")
    for x in (-5.0,-3.3,3.3,5.0): z.box(x-.015, x+.015, LY1-.02, LY1, 0, LH, "brass", bottom=False)
    z.box(-LX, LX, LY1-.5, LY1-.1, LH-.02, LH, "glow")
    # chandelier: rings of hanging petals, echoing the crown
    rng = random.Random(4)
    for ring, (r, n, zz) in enumerate(((2.5,22,7.0),(1.75,16,6.2),(1.0,10,5.5))):
        for i in range(n):
            a = 2*math.pi*(i+ring*.5)/n; cx, cy = r*math.cos(a), -6.2+r*math.sin(a); L = rng.uniform(1.1,1.5); b = zz+rng.uniform(-.12,.12); w = .17
            t = (-math.sin(a), math.cos(a)); out = (math.cos(a), math.sin(a)); rows = []
            for k in range(6):
                u = k/5; hw = w*math.sin(math.pi*min(1,.12+u*.88))**.7*(1 if u < 1 else .0); off = .16*(1-u)**2
                rows.append([(cx+out[0]*(off+.04*(1-abs(j)))+t[0]*hw*j, cy+out[1]*(off+.04*(1-abs(j)))+t[1]*hw*j, b+L*u) for j in (-1,0,1)])
            z.grid(rows, "petal"); z.grid([q[::-1] for q in rows], "petal"); z.cyl(cx, cy, b+L, LH, .005, "bronze", 5)
        z.add(blob(0,"glow_soft",2,1.3,0), 0, -6.2, 6.0+ring*.75, 0, .17)
    z.cyl(0,-6.2,LH-.08,LH,2.7,"brass",48)
    # reception, east
    z.rbox(4.0,4.75,-6.6,-2.6,0,1.08,"marble",.03,2); z.rbox(3.92,4.9,-6.7,-2.5,1.08,1.13,"walnut",.015,1); z.box(3.97,4.0,-6.5,-2.7,.06,.09,"glow")
    for y in (-5.5,-3.7): z.rbox(4.55,4.58,y-.25,y+.25,1.2,1.52,"screen_off",.008,1); z.cyl(4.6,y,1.13,1.25,.02,"bronze",10)
    z.box(7.2,7.44,-6.6,-2.6,.95,2.6,"walnut"); z.box(7.18,7.2,-6.5,-2.7,2.5,2.53,"glow"); z.lathe(4.35,-2.9,[(.06,1.13),(.12,1.25),(.07,1.42),(.08,1.46)],"clay",24)
    # lounge, west
    z.rbox(-6.7,-2.7,-8.9,-3.2,.012,.035,"rug",.01,1); sofa(z,-6.75,-5.75,-7.9,-4.2,"W"); sofa(z,-5.4,-3.2,-9.2,-8.25,"S","linen_dark")
    for y in (-5.2,-6.7): z.rbox(-3.5,-2.75,y-.4,y+.4,.2,.44,"clay_fabric",.1,3); z.rbox(-2.92,-2.72,y-.4,y+.4,.36,.8,"clay_fabric",.08,3); z.cyl(-3.1,y,0,.2,.2,"bronze",24)
    z.cyl(-4.6,-6.0,.28,.35,.62,"marble",40); z.cyl(-4.6,-6.0,.03,.28,.24,"bronze",24); z.cyl(-4.9,-5.2,.36,.4,.36,"walnut",32); z.cyl(-4.9,-5.2,.03,.36,.03,"bronze",10)
    z.lathe(-4.6,-6.0,[(.05,.35),(.2,.4),(.22,.45)],"clay",28)
    plant(z,-6.8,-9.9,1.9,11,.42); plant(z,-6.8,-2.0,1.7,12,.42); plant(z,6.7,-9.9,1.9,13,.42); plant(z,6.6,-1.3,1.6,14,.4); plant(z,5.2,-9.9,1.2,15,.34)
    # lift hall
    q = [(-2.3,0),(2.3,0),(2.3,6.8),(-2.3,6.8)]; z.slab(q,.012,"stone_floor"); z.slab(q,3.0,"plaster",up=False); lift_fronts(z,3.0,True)
    z.wall_y(6.8,-2.3,2.3,0,3.0,"marble_wall",north=False); z.box(-.95,.95,6.74,6.8,.75,2.35,"art"); z.box(-1.0,1.0,6.75,6.8,.7,2.4,"bronze")
    for sx in (-1,1): z.box(*sorted((sx*2.1,sx*2.17)),.1,6.7,2.985,3.0,"glow")
    z._sync(); return z

# ---------- lift cab ----------
def cab():
    z = Zone(); x0, x1, y0, y1, h = CAB; o = [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    z.slab(o,.014,"stone_floor"); z.slab(o,h,"brass",up=False); z.rbox(x0+.35,x1-.35,y0+.35,y1-.35,h-.03,h+.02,"glow",.02,1)
    z.wall_x(x1,y0,y1,0,h,"walnut",east=False); z.wall_y(y0,x0,x1,0,h,"walnut"); z.wall_y(y1,x0,x1,0,h,"walnut",north=False)
    for k in range(1,4): y = lerp(y0,y1,k/4); z.box(x1-.012,x1,y-.006,y+.006,0,h,"brass",bottom=False)
    for k in range(1,4):
        x = lerp(x0,x1,k/4)
        for y in (y0+.006,y1-.006): z.box(x-.006,x+.006,y-.006,y+.006,0,h,"brass",bottom=False)
    z.box(x1-.09,x1-.05,y0+.15,y1-.15,.92,.96,"brass")
    for y in (y0+.07,y1-.07): z.box(x0+.2,x1-.15,y-.02,y+.02,.92,.96,"brass")
    for a, b in ((x0,y0),(x0,y1)): z.box(a,x1,b-.004,b+.004,0,.09,"bronze",bottom=False)
    c0, c1 = DOOR_Y-DOOR_W/2, DOOR_Y+DOOR_W/2                # front returns and header, with display above the doors
    z.wall_x(x0,y0,c0,0,h,"brass"); z.wall_x(x0,c1,y1,0,h,"brass"); z.wall_x(x0,c0,c1,DOOR_H,h,"brass")
    z.box(x0+.001,x0+.012,c1+.12,c1+.30,.85,1.45,"bronze",bottom=False)
    for k in range(8): z.box(x0+.012,x0+.016,c1+.15+.07*(k%2),c1+.19+.07*(k%2),.95+.11*(k//2),.99+.11*(k//2),"glow")
    z.box(x0-.09,x0,c0,c1,0,.014,"bronze")
    for nm, a, b in (("Door_S",c0,DOOR_Y-.002),("Door_N",DOOR_Y+.002,c1)):
        z.mark(nm); z.box(x0-.06,x0-.02,a,b,.016,DOOR_H,"brass")
    z._sync(); return z

# ---------- live glass and tour versions of existing parts ----------
def lobby_front():
    """clear entrance glazing with an opening where the centre doors slide"""
    f = MB(); r = random.Random(11); c = [(-7.6,-POD_Y),(7.6,-POD_Y)]; hole = lambda x, y: abs(x) < 1.27
    glazed(f, c, 2.8, 4.8, 1.27, r, row=3, spandrel=.25, mull=.09, depth=.35, sp="glass_band", pane="clear")
    glazed(f, c, 0, 2.8, 1.27, r, row=3, spandrel=0, mull=.06, depth=.12, pane="clear", skip=hole)
    for z0, z1 in ((4.8,9.6),(9.6,14.1)): glazed(f, c, z0, z1, 1.27, r, row=3, spandrel=.25, mull=.09, depth=.35, sp="glass_band", pane="clear")
    f2 = MB()                                              # drop the one mullion that stands in the doorway
    for pts, m, uv, s in zip(f.f, f.m, f.uv, f.s):
        p = [f.v[i] for i in pts]
        if all(abs(v[0]) < .2 and v[2] < 2.81 for v in p): continue
        f2.face(p, m, uv, s)
    f2.box(-1.35,1.35,-POD_Y-.16,-POD_Y+.02,2.7,2.84,"champagne"); return f2

def sliding_leaf(x0, x1):
    d = MB(); y = -POD_Y+.06; d.face([(x0+.05,y,.1),(x1-.05,y,.1),(x1-.05,y,2.6),(x0+.05,y,2.6)],"clear")
    for a, b in ((x0,x0+.05),(x1-.05,x1)): d.box(a,b,y-.025,y+.025,.02,2.68,"champagne",bottom=False)
    for a, b in ((.02,.1),(2.6,2.68)): d.box(x0,x1,y-.025,y+.025,a,b,"champagne")
    return d
