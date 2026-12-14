"""Run inside Blender: rebuilds the whole tower, saves the .blend and exports the GLB."""
import bpy, sys, os, random, math, importlib
ROOT = globals().get("ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + "/blender")
import kit, tower, site_parts
for m in (kit, tower, site_parts): importlib.reload(m)
from tower import *; from site_parts import *
TEX = ROOT + "/blender/textures"; os.makedirs(TEX, exist_ok=True)
COLL = "Parametric Tower"

old = bpy.data.collections.get(COLL)
if old:
    for o in list(old.objects): bpy.data.objects.remove(o)
    bpy.data.collections.remove(old)
bpy.data.orphans_purge(do_recursive=True)
col = bpy.data.collections.new(COLL); bpy.context.scene.collection.children.link(col)

gb, gn = kit.window_atlas(TEX); sb, sn = kit.screen_tex(TEX); st = kit.stone_tex(TEX); m = kit.material
WARM = (1, .72, .42)
M = {k: m(k, *a, **kw) for k, a, kw in (
    ("glass", [(.5,.6,.7), .10, .55], dict(tex=gb, emis=gn, emis_str=.08)), ("glass_band", [(.30,.45,.60), .16, .6], {}),
    ("spandrel", [(.055,.075,.095), .22, .5], {}), ("balustrade", [(.55,.72,.80), .05, .1], dict(alpha=.30)),
    ("alu_white", [(.80,.80,.79), .38, .1], {}), ("alu_grey", [(.36,.38,.40), .35, .8], {}),
    ("champagne", [(.50,.385,.30), .42, .45], {}), ("champagne_light", [(.66,.55,.46), .36, .45], {}),
    ("screen", [(.5,.5,.5), .40, .55], dict(tex=sb, emis=sn, emis_str=.05)), ("stone", [(.74,.70,.64), .75], dict(tex=st)),
    ("stone_fin", [(.66,.61,.55), .7], {}), ("concrete", [(.55,.55,.54), .85], {}), ("floor", [(.74,.67,.57), .6], {}),
    ("paving", [(.56,.54,.50), .85], {}), ("wall_dark", [(.05,.055,.06), .7], {}), ("core", [(.42,.44,.46), .7], {}),
    ("timber", [(.36,.20,.10), .6], {}), ("planter", [(.60,.57,.53), .8], {}), ("trunk", [(.20,.14,.09), .9], {}),
    ("leaf", [(.10,.19,.055), .85], {}), ("leaf_dark", [(.045,.105,.035), .85], {}), ("leaf_lime", [(.20,.27,.07), .85], {}),
    ("lawn", [(.15,.22,.08), .95], {}), ("asphalt", [(.075,.078,.082), .9], {}), ("paint_dark", [(.03,.04,.055), .25, .5], {}),
    ("light", [(.95,.85,.7), .5], dict(emis_col=WARM, emis_str=.3)))}

def empty(name, parent=None, z=0):
    e = bpy.data.objects.new(name, None); e.empty_display_size = .5; col.objects.link(e); e.parent = parent; e.location.z = z; return e
def put(name, data, parent, z=0):
    me = data.mesh(name, M) if isinstance(data, kit.MB) else data
    o = bpy.data.objects.new(name, me); col.objects.link(o); o.parent = parent; o.location.z = z; return o

rng = random.Random(42); P = plants(); root = empty("Tower")
for nm, fn in (("Site", site), ("Podium", podium), ("Amenity", amenity), ("Terrace", terrace)):
    g = empty(nm, root); front = kit.MB(); a, b = fn(P, rng, front) if nm == "Podium" else fn(P, rng); put(nm + "_Structure", a, g); put(nm + "_Planting", b, g)
    if nm == "Podium": put("Podium_Front", front, g)
g = empty("Facade", root); put("Parametric_Ribs", ribs(), g); put("Vertical_Fins", fins(), g)
g = empty("Crown", root); petals, trim = crown(); put("Crown_Trim", trim, g)
for i, (b, hinge, inward) in enumerate(petals):               # origin on the hinge, so a petal can fold
    b.v = [(x-hinge[0], y-hinge[1], z-hinge[2]) for x, y, z in b.v]
    o = put(f"Petal_{i+1:02d}", b, g); o.location = hinge; o["inward"] = [float(inward[0]), float(inward[1])]; o["hinge"] = [float(v) for v in hinge]
floors = empty("Floors", root)
var = [floor_shell(100+i, P=P).mesh(f"Floor_Typical_{'ABCD'[i]}", M) for i in range(4)]; ref = floor_shell(200, True, P).mesh("Floor_Refuge", M)
for i in range(N):
    L = TOP_L - N + 1 + i; o = put(f"Level_{L}", ref if L in REFUGE else var[(i*3 + i//4) % 4], floors, AZ + i*H)
    o["level"] = L; o["ffl_m"] = round(AZ + i*H, 2); o["type"] = "Refuge" if L in REFUGE else "Typical"
dg = bpy.context.evaluated_depsgraph_get(); tot = uniq = 0; seen = set()
for o in col.objects:
    if o.type != "MESH": continue
    o.data.calc_loop_triangles(); n = len(o.data.loop_triangles); tot += n
    if o.data.name not in seen: seen.add(o.data.name); uniq += n; print(o.data.name, n, len(o.data.materials))
print("tris rendered", tot, "unique", uniq, "objects", len(col.objects))
