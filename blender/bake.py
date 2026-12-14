"""Run after build.py: models the interiors, bakes their lighting with Cycles. Export with export_interiors.py."""
import bpy, sys, os, math, random, importlib, time
from mathutils import Vector
import numpy as np
ROOT = globals().get("ROOT"); sys.path.insert(0, ROOT + "/blender")
import kit, tower, site_parts, interiors
for m in (kit, tower, site_parts, interiors): importlib.reload(m)
from interiors import *
DRAFT = os.environ.get("DRAFT"); ONLY = os.environ.get("ONLY")          # ONLY=Refuge re-bakes one zone and keeps the rest
SIZE = {"Refuge": 2048, "Apartment": 4096, "Lobby": 4096, "Hall45": 2048, "Cab": 1024}; SAMPLES = 48 if DRAFT else 320
sc = bpy.context.scene; COLL = "Story Interiors"
old = bpy.data.collections.get(COLL)
if old and ONLY:
    for o in list(old.objects):
        if o.name.startswith(ONLY) or o.name.startswith("Tour_L40"): bpy.data.objects.remove(o)
elif old:
    for o in list(old.objects): bpy.data.objects.remove(o)
    bpy.data.collections.remove(old)
col = old if old and ONLY else bpy.data.collections.new(COLL)
if COLL not in sc.collection.children: sc.collection.children.link(col)

# ---------- procedural materials (only used for baking) ----------
def mat(name, col1, rough=.5, emit=0, kind=None, col2=None, scale=1.0, two=False):
    m = bpy.data.materials.get("int_"+name) or bpy.data.materials.new("int_"+name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N_ = nt.nodes.new
    out, b = N_("ShaderNodeOutputMaterial"), N_("ShaderNodeBsdfPrincipled"); nt.links.new(b.outputs[0], out.inputs[0])
    b.inputs["Roughness"].default_value = rough; b.inputs["Base Color"].default_value = (*col1, 1)
    if emit: b.inputs["Emission Color"].default_value = (*col1, 1); b.inputs["Emission Strength"].default_value = emit
    if not kind: return m
    tc, mp = N_("ShaderNodeTexCoord"), N_("ShaderNodeMapping"); nt.links.new(tc.outputs["Object"], mp.inputs[0])
    ramp = N_("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color = (*col1, 1); ramp.color_ramp.elements[1].color = (*(col2 or col1), 1)
    def noise(s, detail=6, dist=0, src=None):
        n = N_("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = s; n.inputs["Detail"].default_value = detail; n.inputs["Distortion"].default_value = dist; nt.links.new(src or mp.outputs[0], n.inputs["Vector"]); return n
    if kind in ("plank", "grain"):
        g = N_("ShaderNodeMapping"); g.inputs["Scale"].default_value = (14, .9, 1) if kind == "plank" else (12, 12, .8); nt.links.new(tc.outputs["Object"], g.inputs[0])
        n = noise(2.2, 8, .6, g.outputs[0]); ramp.color_ramp.elements[0].position = .3; ramp.color_ramp.elements[1].position = .72; nt.links.new(n.outputs[0], ramp.inputs[0]); last = ramp.outputs[0]
        if kind == "plank":
            br = N_("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 1; br.inputs["Brick Width"].default_value = 1.9; br.inputs["Row Height"].default_value = .19; br.inputs["Mortar Size"].default_value = .0025
            br.inputs["Color1"].default_value = (1,1,1,1); br.inputs["Color2"].default_value = (.72,.70,.68,1); br.inputs["Mortar"].default_value = (.25,.22,.2,1)
            r = N_("ShaderNodeMapping"); r.inputs["Rotation"].default_value = (0,0,math.pi/2); nt.links.new(tc.outputs["Object"], r.inputs[0]); nt.links.new(r.outputs[0], br.inputs["Vector"])
            mx = N_("ShaderNodeMixRGB"); mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; nt.links.new(last, mx.inputs[1]); nt.links.new(br.outputs[0], mx.inputs[2]); last = mx.outputs[0]
    elif kind == "marble":
        n = noise(.9*scale, 10, 1.6); v = N_("ShaderNodeMath"); v.operation = "ABSOLUTE"; s = N_("ShaderNodeMath"); s.operation = "SUBTRACT"; s.inputs[1].default_value = .5; nt.links.new(n.outputs[0], s.inputs[0]); nt.links.new(s.outputs[0], v.inputs[0])
        ramp.color_ramp.elements[0].position = 0; ramp.color_ramp.elements[1].position = .055; nt.links.new(v.outputs[0], ramp.inputs[0]); last = ramp.outputs[0]
    elif kind == "tile":
        n = noise(3, 9, .4); ramp.color_ramp.elements[0].position = .3; ramp.color_ramp.elements[1].position = .7; nt.links.new(n.outputs[0], ramp.inputs[0])
        br = N_("ShaderNodeTexBrick"); br.offset = 0; br.inputs["Scale"].default_value = 1; br.inputs["Brick Width"].default_value = 1.2*scale; br.inputs["Row Height"].default_value = 1.2*scale; br.inputs["Mortar Size"].default_value = .004
        for k, c in (("Color1",(1,1,1,1)),("Color2",(.93,.92,.9,1)),("Mortar",(.55,.5,.45,1))): br.inputs[k].default_value = c
        nt.links.new(tc.outputs["Object"], br.inputs["Vector"]); mx = N_("ShaderNodeMixRGB"); mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; nt.links.new(ramp.outputs[0], mx.inputs[1]); nt.links.new(br.outputs[0], mx.inputs[2]); last = mx.outputs[0]
    else:                                                  # cloth / soft mottling
        n = noise(26*scale, 4); ramp.color_ramp.elements[0].position = .35; ramp.color_ramp.elements[1].position = .65; nt.links.new(n.outputs[0], ramp.inputs[0]); last = ramp.outputs[0]
    nt.links.new(last, b.inputs["Base Color"]); return m
WARM = (1, .78, .52)
M = dict(oak_floor=mat("oak_floor",(.30,.175,.085),.4,0,"plank",(.50,.33,.185)), walnut=mat("walnut",(.13,.065,.032),.45,0,"grain",(.25,.135,.07)),
    plaster=mat("plaster",(.80,.77,.72),.9), marble=mat("marble",(.42,.36,.31),.25,0,"marble",(.82,.79,.74)), marble_wall=mat("marble_wall",(.56,.48,.40),.3,0,"marble",(.70,.64,.56),.62),
    stone_floor=mat("stone_floor",(.56,.50,.43),.3,0,"tile",(.72,.67,.59)), stone_wall=mat("stone_wall",(.58,.53,.46),.7,0,"tile",(.68,.63,.56),1.0),
    bronze=mat("bronze",(.16,.105,.06),.4), brass=mat("brass",(.50,.335,.19),.35,0,"grain",(.60,.42,.25)), linen=mat("linen",(.66,.61,.53),.95,0,"cloth",(.76,.71,.63)), linen_dark=mat("linen_dark",(.24,.23,.21),.95,0,"cloth",(.33,.31,.28)),
    clay_fabric=mat("clay_fabric",(.42,.20,.115),.95,0,"cloth",(.52,.27,.165)), clay=mat("clay",(.45,.22,.13),.7), rug=mat("rug",(.50,.44,.36),1,0,"cloth",(.66,.60,.51),.35), pot=mat("pot",(.62,.58,.52),.8), soot=mat("soot",(.018,.017,.016),.7), screen_off=mat("screen_off",(.012,.013,.015),.15),
    sheer=mat("sheer",(.84,.81,.75),1), petal=mat("petal",(.78,.56,.34),.3,.55), leaf=mat("leaf",(.10,.20,.06),.7), leaf_dark=mat("leaf_dark",(.05,.115,.04),.7), leaf_lime=mat("leaf_lime",(.2,.27,.07),.8), leaf_in=mat("leaf_in",(.13,.22,.08),.8), trunk=mat("trunk",(.2,.14,.09),.9), lemon=mat("lemon",(.75,.5,.06),.5),
    screed=mat("screed",(.46,.43,.39),.5,0,"cloth",(.54,.51,.46),.08), exit=mat("exit",(.12,.85,.42),1,4), art=mat("art",(.42,.20,.11),.9,0,"marble",(.72,.62,.48),.9), shade=mat("shade",(1,.82,.6),1,2.2), glow=mat("glow",(1,.86,.68),1,9), glow_soft=mat("glow_soft",WARM,1,5), ember=mat("ember",(1,.33,.06),1,9))

# ---------- zones ----------
zones = {k: f() for k, f in {"Apartment": apartment, "Lobby": lobby, "Hall45": lift_hall_45, "Cab": cab, "Refuge": refuge}.items() if ONLY in (None, k)}; objs = {}
for nm, z in zones.items():
    me = z.mesh(nm, M); a = me.attributes.new("part", "INT", "FACE"); names = sorted(set(z.parts)); a.data.foreach_set("value", [names.index(p) for p in z.parts])
    o = bpy.data.objects.new(nm, me); o["parts"] = names; col.objects.link(o); objs[nm] = o; print(nm, len(me.polygons), names)
bpy.context.view_layer.update()

def light(name, kind, loc, energy, size=(1,1), target=None, color=(1,.86,.7)):
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = color
    if kind == "AREA": d.shape = "RECTANGLE"; d.size, d.size_y = size
    if kind == "POINT": d.shadow_soft_size = size[0]
    o = bpy.data.objects.new(name, d); o.location = loc; col.objects.link(o); tmp.append(o)
    if target: o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat("-Z","Y").to_euler()
tmp = []
for x in (10.5, 14.5, 17): light("ap", "AREA", (x,-3.5,L45+CEIL-.03), 34, (2,3)); light("ap", "AREA", (x,3.2,L45+CEIL-.03), 34, (2,3)); light("up", "AREA", (x,-3.5,L45+1.9), 11, (2.4,4), (x,-3.5,L45+3)); light("up", "AREA", (x,3.2,L45+1.9), 11, (2.4,4), (x,3.2,L45+3))
light("lamp","POINT",(13.35,-1.45,L45+1.45),14,(.12,)); light("fire","AREA",(8.85,-3.6,L45+.65),9,(1.2,.3),(12,-3.6,L45+.5),(1,.42,.14))
for y in (2.6,3.5,4.4): light("pend","POINT",(11.2,y,L45+1.62),7,(.06,))
light("lob","AREA",(0,-6.2,LH-.3),560,(9,8)); light("lob2","POINT",(0,-6.2,6.4),210,(1.2,)); light("lob3","POINT",(0,-6.2,4.2),120,(1.0,))
for x in (-5,5): light("wash","AREA",(x,-1.6,9.5),160,(3,1),(x,0,4))
light("desk","AREA",(5.9,-4.6,3.0),34,(1,3)); light("sofa","AREA",(-4.8,-6.2,3.4),55,(3,3))
for zz, hh in ((0,2.9),(L45,2.62)): light("hall","AREA",(0,3.2,zz+hh),75,(1.6,6))
L40 = AZ+27*H
for x, y in ((10.5,3),(14.5,3.4),(14.5,-3.4),(17,0)): light("ref","AREA",(x,y,L40+2.68),30,(2,2.6)); light("refup","AREA",(x,y,L40+1.9),8,(2,3),(x,y,L40+3))
light("refc","AREA",(7.7,.05,L40+2.4),12,(1,1))
light("cab","AREA",(3.52,1.43,2.42),26,(1.2,1.2)); light("sun","SUN",(0,0,200),2.6,target=(85*.55,125*.55,200-120*.42),color=(1,.80,.58))
w = bpy.data.worlds.new("bake_world"); w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.62,.74,.95,1); bg.inputs[1].default_value = 1.15; keep_world = sc.world; sc.world = w

hidden = []                                                # tower shell blocks light except where the tour versions are open
for o in bpy.data.collections["Parametric Tower"].objects:
    if not o.hide_render and o.type == "MESH" and (o.name.startswith(("Level_44","Level_45","Level_43","Podium_Front","Podium_Structure","Site_Planting","Podium_Planting")) is False or o.name in ("Level_45","Podium_Front")): o.hide_render = True; hidden.append(o)
ceil = kit.MB(); ceil.box(6.8,18.7,-6.5,6.5,L40+2.76,L40+2.84,"plaster"); ceil.box(8.4,18.7,-6.5,6.5,L45+CEIL+.02,L45+CEIL+.1,"plaster"); ceil.box(-2.4,2.4,-1.1,6.9,L45+CEIL+.02,L45+CEIL+.1,"plaster"); ceil.box(-7.6,7.6,-12,7,LH+.02,LH+.1,"plaster"); co = bpy.data.objects.new("blocker", ceil.mesh("blocker", M)); col.objects.link(co); tmp.append(co)

# ---------- bake ----------
sc.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.refresh_devices()
for d in pr.devices: d.use = True
sc.cycles.device = "GPU"; sc.cycles.samples = SAMPLES; sc.cycles.max_bounces = 8; sc.cycles.diffuse_bounces = 6; sc.cycles.sample_clamp_indirect = 8; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
b = sc.render.bake; b.use_pass_direct = b.use_pass_indirect = b.use_pass_color = True; b.margin = 6; b.use_clear = True
TEX = ROOT + "/blender/textures"
def film(x):                                               # soft filmic shoulder, then sRGB
    x = np.maximum(x*1.05, 0); y = np.where(x < .55, x, .55+.45*(1-np.exp(-(x-.55)/.45))); return np.where(y <= .0031308, 12.92*y, 1.055*np.power(np.maximum(y,1e-6), 1/2.4)-.055)
def ready(o):
    for q in bpy.context.view_layer.objects: q.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
def upscale(a, k):
    if k == 1: return a
    n = a.shape[0]; c = np.clip((np.arange(n*k)+.5)/k-.5, 0, n-1); i = np.minimum(c.astype(int), n-2); f = (c-i).astype(np.float32)
    t = a[i]*(1-f)[:, None, None] + a[i+1]*f[:, None, None]; return t[:, i]*(1-f)[None, :, None] + t[:, i+1]*f[None, :, None]
def denoise(a):
    """OpenImageDenoise through the compositor, in a throwaway scene"""
    n = a.shape[0]; im = bpy.data.images.new("dn_in", n, n, alpha=False, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"
    q = np.ones((n, n, 4), np.float32); q[..., :3] = a; im.pixels.foreach_set(q.ravel()); im.update(); path = bpy.app.tempdir+"dn"
    s2 = bpy.data.scenes.new("dn"); s2.render.resolution_x = s2.render.resolution_y = n; s2.render.resolution_percentage = 100; s2.render.image_settings.file_format = "OPEN_EXR"; s2.render.image_settings.color_depth = "32"
    s2.camera = bpy.data.objects.new("dncam", bpy.data.cameras.new("dncam")); s2.collection.objects.link(s2.camera); s2.view_settings.view_transform = "Standard"
    t = bpy.data.node_groups.new("dn", "CompositorNodeTree"); t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); s2.compositing_node_group = t; s2.render.use_compositing = True
    i, d, o_ = t.nodes.new("CompositorNodeImage"), t.nodes.new("CompositorNodeDenoise"), t.nodes.new("NodeGroupOutput"); i.image = im
    t.links.new(i.outputs[0], d.inputs["Image"]); t.links.new(d.outputs[0], o_.inputs[0]); s2.render.filepath = path; bpy.ops.render.render(write_still=True, scene=s2.name)
    r_ = bpy.data.images.load(path+".exr"); z = np.empty(n*n*4, np.float32); r_.pixels.foreach_get(z); z = z.reshape(n, n, 4)[..., :3]
    print("   denoise: mean", round(float(a.mean()),3), "->", round(float(z.mean()),3), "noise", round(float(np.abs(np.diff(a, axis=0)).mean()),4), "->", round(float(np.abs(np.diff(z, axis=0)).mean()),4))
    bpy.data.images.remove(r_); bpy.data.images.remove(im); bpy.data.scenes.remove(s2); bpy.data.node_groups.remove(t); return z
final = {}
for nm, o in objs.items():
    t = time.time(); size = SIZE[nm]//(2 if DRAFT else 1); ready(o)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin_method="FRACTION", margin=5/size, rotate=True); bpy.ops.object.mode_set(mode="OBJECT")
    half = size if size <= 1024 else size//2
    def run(kind, px, spp, light=False):                   # light: irradiance only; otherwise colour or emission
        im = bpy.data.images.new("bake_"+nm, px, px, alpha=False, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"
        for m in o.data.materials: n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.name = "bake_target"; n.image = im; m.node_tree.nodes.active = n
        b.use_pass_direct = b.use_pass_indirect = light; b.use_pass_color = not light; sc.cycles.samples = spp; b.margin = 8 if light else 12
        bpy.ops.object.bake(type=kind); a = np.empty(px*px*4, np.float32); im.pixels.foreach_get(a)
        for m in o.data.materials: m.node_tree.nodes.remove(m.node_tree.nodes["bake_target"])
        bpy.data.images.remove(im); return a.reshape(px, px, 4)[..., :3]
    irr = denoise(run("DIFFUSE", half, SAMPLES, True)); irr = upscale(irr, size//half)
    px = film(irr*run("DIFFUSE", size, 4) + run("EMIT", size, 4))
    fin = kit.image("int_"+nm, px[::-1], TEX); final[nm] = fin; print(f"baked {nm} {size}px {time.time()-t:.0f}s mean {px.mean():.2f}", flush=True)
for o in tmp: bpy.data.objects.remove(o)
for o in hidden: o.hide_render = False
sc.world = keep_world
try: sc.render.engine = "BLENDER_EEVEE"
except TypeError: pass

# ---------- unlit meshes split by part ----------
def unlit(name, image):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o, bgd, t = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeTexImage"); t.image = image; nt.links.new(t.outputs[0], bgd.inputs[0]); nt.links.new(bgd.outputs[0], o.inputs[0]); return m
root = bpy.data.objects.get("Interiors") if ONLY else None
if not root: root = bpy.data.objects.new("Interiors", None); col.objects.link(root)
for nm, o in objs.items():
    src, names = o.data, list(o["parts"]); part = np.zeros(len(src.polygons), int); src.attributes["part"].data.foreach_get("value", part); uv = src.uv_layers.active.data; mt = unlit("baked_"+nm, final[nm]); o.name = nm+"_source"; grp = bpy.data.objects.new(nm, None); col.objects.link(grp); grp.parent = root
    for i, pn in enumerate(names):
        mb = kit.MB()
        # keep shared vertices so smooth shading and file size survive
        remap = {}
        for p in src.polygons:
            if part[p.index] != i: continue
            f = []
            for li in p.loop_indices:
                vi = src.loops[li].vertex_index
                if vi not in remap: remap[vi] = len(mb.v); mb.v.append(tuple(src.vertices[vi].co))
                f.append(remap[vi])
            mb.f.append(tuple(f)); mb.m.append("x"); mb.s.append(p.use_smooth); mb.uv.append([tuple(uv[li].uv) for li in p.loop_indices])
        q = bpy.data.objects.new(f"{nm}_{pn}", mb.mesh(f"{nm}_{pn}", {"x": mt})); col.objects.link(q); q.parent = grp
    bpy.data.objects.remove(o)
T = {m.name: m for m in bpy.data.materials}; T["clear"] = kit.material("clear", (.75,.86,.92), .04, .0, alpha=.12)
P = site_parts.plants()
def live(name, mb, z=0):
    if ONLY and name != "Tour_L40": return
    q = bpy.data.objects.new(name, mb.mesh(name, T)); q.location.z = z; q.parent = root; col.objects.link(q)
live("Tour_L45", floor_shell(132, P=P, tour=True), L45); live("Tour_L40", floor_shell(200, True, P, tour=True), AZ+27*H)
live("Lobby_Front", lobby_front()); live("Entry_W", sliding_leaf(-1.27,0)); live("Entry_E", sliding_leaf(0,1.27))
print("interiors built")
if not DRAFT: kit.portable(ROOT+"/blender/parametric-tower.blend")
