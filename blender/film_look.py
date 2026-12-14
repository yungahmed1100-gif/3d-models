"""Photoreal materials, sky and post for the path-traced film."""
import bpy, math, os
import numpy as np
ASSETS = None                                              # set by film.py
WARM = (1.0, .70, .40)

class Nodes:
    """tiny helper so shader graphs read top to bottom"""
    def __init__(self, tree): self.t = tree; self.l = tree.links
    def n(self, kind, _in=None, **props):
        x = self.t.nodes.new(kind)
        for k, v in props.items(): setattr(x, k, v)
        for k, v in (_in or {}).items():
            s = x.inputs[k]
            if isinstance(v, bpy.types.NodeSocket): self.l.new(v, s)
            elif v is not None: s.default_value = v
        return x
    def math(self, op, a, b=0.0, clamp=False):
        x = self.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if isinstance(v, bpy.types.NodeSocket): self.l.new(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[0]
    def mixc(self, f, a, b, mode="MIX"):
        x = self.n("ShaderNodeMix", data_type="RGBA", blend_type=mode); s = [i for i in x.inputs if i.enabled]
        for k, v in zip(s, (f, a, b)):
            if isinstance(v, bpy.types.NodeSocket): self.l.new(v, k)
            else: k.default_value = v if not isinstance(v, tuple) else (*v, 1) if len(v) == 3 else v
        return next(o for o in x.outputs if o.enabled)

def fresh(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); g = Nodes(m.node_tree); return m, g, g.n("ShaderNodeOutputMaterial")

def img(path, data=False):
    i = bpy.data.images.load(path, check_existing=True)
    if data: i.colorspace_settings.name = "Non-Color"
    return i

def coords(g, scale, rot=(0, 0, 0)):
    c = g.n("ShaderNodeTexCoord"); return g.n("ShaderNodeMapping", {"Vector": c.outputs["Object"], "Scale": (1/scale,)*3, "Rotation": rot}).outputs[0]

def pbr(name, tex=None, size=2.0, tint=None, tint_f=0.0, col=(.5, .5, .5), rough=.5, rough_k=1.0, metal=0.0, bump=.6, rot=(0, 0, 0), coat=0.0, sheen=0.0, sat=1.0, val=1.0, sss=0.0):
    """box-projected photo texture in real-world size, optionally tinted"""
    m, g, out = fresh(name); b = g.n("ShaderNodeBsdfPrincipled"); g.l.new(b.outputs[0], out.inputs[0]); b.inputs["Metallic"].default_value = metal
    if tex:
        v = coords(g, size, rot); t = lambda k, d: g.n("ShaderNodeTexImage", {"Vector": v}, image=img(f"{ASSETS}/tex/{tex}_{k}.jpg", d), projection="BOX", projection_blend=.15)
        c = g.n("ShaderNodeHueSaturation", {"Saturation": sat, "Value": val, "Color": t("diff", False).outputs[0]}).outputs[0]
        if tint: c = g.mixc(tint_f, c, tint, "MULTIPLY") if tint_f <= 1 else g.mixc(1.0, c, tint, "COLOR")
        g.l.new(c, b.inputs["Base Color"]); g.l.new(g.math("MULTIPLY", t("rough", True).outputs[0], rough_k, True), b.inputs["Roughness"])
        if bump: g.l.new(g.n("ShaderNodeNormalMap", {"Strength": bump, "Color": t("nor", True).outputs[0]}).outputs[0], b.inputs["Normal"])
    else:
        n = g.n("ShaderNodeTexNoise", {"Vector": coords(g, 1), "Scale": 1.7, "Detail": 6.0}); k = g.n("ShaderNodeMapRange", {"Value": n.outputs[0], "From Min": .3, "From Max": .7, "To Min": .93, "To Max": 1.05})
        g.l.new(g.mixc(1.0, (*col, 1), g.n("ShaderNodeCombineColor", {0: k.outputs[0], 1: k.outputs[0], 2: k.outputs[0]}).outputs[0], "MULTIPLY"), b.inputs["Base Color"])
        r = g.n("ShaderNodeMapRange", {"Value": n.outputs[0], "From Min": .3, "From Max": .7, "To Min": rough*.85, "To Max": min(1, rough*1.18)}); g.l.new(r.outputs[0], b.inputs["Roughness"])
    b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .12; b.inputs["Sheen Weight"].default_value = sheen; return m

def glass(name, tint=(.93, .97, .98), base=.06, gain=1.0):
    """thin architectural glazing: reflects by angle, never blocks light"""
    m, g, out = fresh(name); f = g.n("ShaderNodeFresnel", {"IOR": 1.52}); k = g.math("ADD", g.math("MULTIPLY", f.outputs[0], gain), base, True)
    x = g.n("ShaderNodeMixShader", {0: k}); g.l.new(g.n("ShaderNodeBsdfTransparent", {0: (*tint, 1)}).outputs[0], x.inputs[1]); g.l.new(g.n("ShaderNodeBsdfGlossy", {"Roughness": .003, "Color": (.96, .98, 1, 1)}).outputs[0], x.inputs[2]); g.l.new(x.outputs[0], out.inputs[0]); return m

def emit(name, col, strength):
    m, g, out = fresh(name); e = g.n("ShaderNodeEmission", {0: (*col, 1), 1: strength}); e.name = "power"; g.l.new(e.outputs[0], out.inputs[0]); m["base"] = strength; return m

def leaf(name, col, var=.25):
    m, g, out = fresh(name); o = g.n("ShaderNodeObjectInfo"); n = g.n("ShaderNodeTexNoise", {"Vector": coords(g, 1), "Scale": 2.5})
    c = g.n("ShaderNodeHueSaturation", {"Color": (*col, 1), "Hue": g.math("ADD", .485, g.math("MULTIPLY", o.outputs["Random"], .03)), "Value": g.math("ADD", 1-var, g.math("MULTIPLY", n.outputs[0], var*2))}).outputs[0]
    b = g.n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .42}); t = g.n("ShaderNodeBsdfTranslucent", {0: c}); x = g.n("ShaderNodeMixShader", {0: .28}); g.l.new(b.outputs[0], x.inputs[1]); g.l.new(t.outputs[0], x.inputs[2]); g.l.new(x.outputs[0], out.inputs[0]); return m

def screen(name, mask):
    """crown metal with real perforations cut by the mask image"""
    m, g, out = fresh(name); t = g.n("ShaderNodeTexImage", image=mask); h = g.n("ShaderNodeSeparateColor", {0: t.outputs[0]}).outputs[0]
    b = g.n("ShaderNodeBsdfPrincipled", {"Base Color": (.60, .50, .41, 1), "Metallic": .85, "Roughness": .34}); x = g.n("ShaderNodeMixShader", {0: g.math("GREATER_THAN", h, .45)}); g.l.new(b.outputs[0], x.inputs[1]); g.l.new(g.n("ShaderNodeBsdfTransparent").outputs[0], x.inputs[2]); g.l.new(x.outputs[0], out.inputs[0]); return m

AIR = []                                                  # haze colour nodes, one per distant material
def air(g, shader, out, reach=1500.0, start=260.0):
    """aerial perspective inside the material, so it stays noise-free and thins out with height"""
    d = g.n("ShaderNodeCameraData").outputs["View Distance"]; z = g.n("ShaderNodeSeparateXYZ", {0: g.n("ShaderNodeNewGeometry").outputs["Position"]}).outputs[2]
    far = g.math("SUBTRACT", 1.0, g.math("POWER", 2.71828, g.math("DIVIDE", g.math("MAXIMUM", g.math("SUBTRACT", d, start), 0.0), -reach))); k = g.math("MULTIPLY", far, g.math("POWER", 2.71828, g.math("DIVIDE", z, -420.0)), True); k = g.math("MULTIPLY", k, g.n("ShaderNodeLightPath").outputs["Is Camera Ray"])
    c = g.n("ShaderNodeRGB"); AIR.append(c.outputs[0]); x = g.n("ShaderNodeMixShader", {0: k}); g.l.new(shader, x.inputs[1]); g.l.new(g.n("ShaderNodeEmission", {0: c.outputs[0], 1: 1.0}).outputs[0], x.inputs[2]); g.l.new(x.outputs[0], out.inputs[0])

def water():
    m, g, out = fresh("film_water"); v = coords(g, 1); tot = None
    for s, a, st in ((.035, .55, (1, 2.2, 1)), (.16, .28, (1, 1.8, 1)), (.75, .10, (1, 1.4, 1)), (3.2, .03, (1, 1, 1))):
        n = g.n("ShaderNodeTexNoise", {"Vector": g.n("ShaderNodeMapping", {"Vector": v, "Scale": st}).outputs[0], "Scale": s, "Detail": 3.0}); k = g.math("MULTIPLY", n.outputs[0], a); tot = k if tot is None else g.math("ADD", tot, k)
    bp = g.n("ShaderNodeBump", {"Height": tot, "Strength": .55, "Distance": 1.0}); b = g.n("ShaderNodeBsdfPrincipled", {"Base Color": (.012, .045, .055, 1), "Roughness": .045, "IOR": 1.333, "Normal": bp.outputs[0]}); air(g, b.outputs[0], out, 3200.0, 500.0); return m

def city(name, wall, bay=3.4, storey=3.4, frame=(.16, .22), gloss=.12):
    """facade grid from object coordinates: piers, spandrels, dark reflective glazing, a few lit rooms"""
    m, g, out = fresh(name); tc = g.n("ShaderNodeTexCoord"); p = g.n("ShaderNodeSeparateXYZ", {0: tc.outputs["Object"]}); nr = g.n("ShaderNodeSeparateXYZ", {0: tc.outputs["Normal"]}); info = g.n("ShaderNodeObjectInfo")
    ax = g.math("GREATER_THAN", g.math("ABSOLUTE", nr.outputs[0]), .5); u = g.math("ADD", g.math("MULTIPLY", p.outputs[1], ax), g.math("MULTIPLY", p.outputs[0], g.math("SUBTRACT", 1.0, ax)))
    gu, gv = g.math("DIVIDE", g.math("ADD", u, 500.0), bay), g.math("DIVIDE", g.math("ADD", p.outputs[2], 500.0), storey); fu, fv = g.math("FRACT", gu), g.math("FRACT", gv)
    win = g.math("MULTIPLY", g.math("MULTIPLY", g.math("GREATER_THAN", fu, frame[0]), g.math("LESS_THAN", fu, 1-frame[0])), g.math("MULTIPLY", g.math("GREATER_THAN", fv, frame[1]), g.math("LESS_THAN", fv, .92)))
    side = g.math("LESS_THAN", g.math("ABSOLUTE", nr.outputs[2]), .5); win = g.math("MULTIPLY", win, side)
    cell = g.n("ShaderNodeCombineXYZ", {0: g.math("FLOOR", gu), 1: g.math("FLOOR", gv), 2: g.math("MULTIPLY", info.outputs["Random"], 97.0)}); rnd = g.n("ShaderNodeTexWhiteNoise", {"Vector": cell.outputs[0]}, noise_dimensions="3D")
    wallc = g.n("ShaderNodeHueSaturation", {"Color": (*wall, 1), "Value": g.math("ADD", .72, g.math("MULTIPLY", info.outputs["Random"], .5)), "Saturation": .8}).outputs[0]
    b = g.n("ShaderNodeBsdfPrincipled", {"Base Color": g.mixc(win, wallc, (.035, .05, .06, 1)), "Roughness": g.math("ADD", gloss, g.math("MULTIPLY", g.math("SUBTRACT", 1.0, win), .65))})
    lit = g.math("MULTIPLY", win, g.math("GREATER_THAN", rnd.outputs[0], .93)); pw = g.n("ShaderNodeValue"); pw.name = "city_power"; pw.outputs[0].default_value = .15
    e = g.n("ShaderNodeEmission", {0: g.mixc(rnd.outputs[0], (1, .50, .18, 1), (1, .74, .46, 1)), 1: g.math("MULTIPLY", lit, pw.outputs[0])}); s = g.n("ShaderNodeAddShader"); g.l.new(b.outputs[0], s.inputs[0]); g.l.new(e.outputs[0], s.inputs[1]); air(g, s.outputs[0], out); return m

def park():
    """mown lawn with drifts of taller planting and pale gravel walks"""
    m = pbr("film_park", "leafy_grass", 3.0, tint=(.50, .80, .34), tint_f=.8, sat=1.15, val=1.0); g = Nodes(m.node_tree); b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); src = b.inputs["Base Color"].links[0].from_socket; v = coords(g, 1)
    n = g.n("ShaderNodeTexNoise", {"Vector": v, "Scale": .035, "Detail": 5.0}); c = g.mixc(g.n("ShaderNodeMapRange", {"Value": n.outputs[0], "From Min": .40, "From Max": .62}).outputs[0], src, g.mixc(1.0, src, (.55, .62, .38), "MULTIPLY"))
    w = g.n("ShaderNodeTexNoise", {"Vector": v, "Scale": .016, "Detail": 1.0}); path = g.math("LESS_THAN", g.math("ABSOLUTE", g.math("SUBTRACT", w.outputs[0], .5)), .010); g.l.new(g.mixc(path, c, (.50, .43, .34, 1)), b.inputs["Base Color"]); return m

def materials(tex_dir):
    """every name used by tower.py, site_parts.py and interiors.py"""
    mask = img(f"{tex_dir}/screen_night.png", True); M = dict(
        glass=glass("f_glass", (.82, .91, .95), .24, 1.3), glass_band=glass("f_band", (.45, .60, .70), .34, 1.2), clear=glass("f_clear", (.97, .985, .98), .015, .9), balustrade=glass("f_bal", (.90, .965, .94), .04, 1.0),
        spandrel=pbr("f_spandrel", col=(.035, .045, .055), rough=.12, coat=.6), alu_white=pbr("f_white", col=(.78, .765, .735), rough=.36, coat=.2), alu_grey=pbr("f_grey", col=(.30, .31, .32), rough=.30, metal=.9),
        champagne=pbr("f_champ", col=(.50, .375, .275), rough=.34, metal=.85), champagne_light=pbr("f_champ2", col=(.68, .55, .43), rough=.28, metal=.85), screen=screen("f_screen", mask),
        stone=pbr("f_stone", "marble_01", 4.2, sat=.55, val=1.25, rough_k=.9), stone_fin=pbr("f_fin", col=(.66, .59, .50), rough=.6), concrete=pbr("f_conc", "brushed_concrete_03", 2.5, sat=.4, val=1.15), floor=pbr("f_floor", "oak_veneer_01", 2.2), paving=pbr("f_pave", "marble_01", 5.0, sat=.35, val=1.05, rough_k=1.0),
        wall_dark=pbr("f_dark", "beige_wall_001", 2.5), core=pbr("f_core", "brushed_concrete_03", 2.5, sat=.4), timber=pbr("f_timber", "oak_veneer_01", 1.6, tint=(.80, .58, .40), tint_f=.7, val=1.1), planter=pbr("f_planter", "brushed_concrete_03", 2.0, sat=.3, val=1.35), trunk=pbr("f_trunk", col=(.19, .135, .09), rough=.9),
        leaf=leaf("f_leaf", (.075, .155, .035)), leaf_dark=leaf("f_leafd", (.035, .085, .022)), leaf_lime=leaf("f_leafl", (.14, .21, .045)), leaf_in=leaf("f_leafi", (.06, .14, .035)), lawn=pbr("f_lawn", "leafy_grass", 2.2, tint=(.50, .80, .34), tint_f=.8, sat=1.15, val=1.0), asphalt=pbr("f_asphalt", "clean_asphalt", 3.0, rough_k=.85), paint_dark=pbr("f_car", col=(.015, .02, .03), rough=.16, coat=1.0), light=emit("f_light", WARM, 9),
        # interiors
        oak_floor=pbr("i_oak", "laminate_floor_02", 2.4, rough_k=.55, bump=.5, coat=.15), walnut=pbr("i_walnut", "oak_veneer_01", 1.3, tint=(.44, .285, .19), tint_f=.92, sat=.85, rough_k=.75, bump=.4), plaster=pbr("i_plaster", col=(.83, .80, .755), rough=.85),
        marble=marble("i_marble", (.82, .80, .77), (.30, .25, .21)), marble_wall=marble("i_marblew", (.66, .60, .52), (.36, .27, .19), .42), stone_floor=pbr("i_sfloor", "marble_01", 3.0, rough_k=.22, bump=.15, sat=.62, val=1.12, coat=.5), stone_wall=pbr("i_swall", "marble_01", 4.4, bump=.35, sat=.5, val=1.3, rough_k=.8), screed=pbr("i_screed", "terrazzo_tiles", 2.4, sat=.35, val=1.25, rough_k=.5),
        bronze=pbr("i_bronze", col=(.22, .145, .085), rough=.28, metal=1), brass=pbr("i_brass", col=(.72, .52, .31), rough=.22, metal=1), linen=pbr("i_linen", "curly_teddy_natural", .8, sat=.42, val=.98, sheen=.4, bump=1), linen_dark=pbr("i_linend", "poly_wool_herringbone", .35, sat=.3, val=.62, sheen=.4, bump=1),
        clay_fabric=pbr("i_clayf", "curly_teddy_natural", .6, tint=(.62, .27, .14), tint_f=.92, sheen=.6, bump=1), clay=pbr("i_clay", col=(.43, .20, .115), rough=.6), rug=pbr("i_rug", "poly_wool_herringbone", .8, tint=(1, .90, .76), tint_f=1, sat=.5, val=1.9, bump=1.2), pot=pbr("i_pot", "brushed_concrete_03", 1.2, sat=.2, val=1.5), soot=pbr("i_soot", col=(.012, .012, .012), rough=.5), screen_off=pbr("i_tv", col=(.006, .006, .007), rough=.07, coat=1),
        sheer=sheer(), petal=pbr("i_petal", col=(.82, .62, .40), rough=.2, metal=1), lemon=pbr("i_lemon", col=(.80, .52, .05), rough=.4), art=marble("i_art", (.74, .62, .46), (.36, .12, .06), 1.3), shade=emit("i_shade", (1, .70, .42), 1.5), glow=emit("i_glow", (1, .83, .62), 14), glow_soft=emit("i_glows", (1, .78, .52), 7), ember=emit("i_ember", (1, .30, .05), 14), exit=emit("i_exit", (.10, .9, .45), 3),
        lit_a=emit("w_lit_a", (1, .74, .46), 5), lit_b=emit("w_lit_b", (1, .83, .62), 3), lit_c=emit("w_lit_c", (1, .64, .34), 2.4), unlit=pbr("w_unlit", col=(.6, .58, .55), rough=.9)); return M

def marble(name, base, vein, scale=.8):
    m, g, out = fresh(name); v = coords(g, 1); w = g.n("ShaderNodeTexNoise", {"Vector": v, "Scale": 1.1*scale, "Detail": 8.0, "Roughness": .62}); d = g.n("ShaderNodeVectorMath", {0: v, 1: w.outputs["Color"]}, operation="ADD"); tot = None
    for s, wd, k in ((.9, .020, .85), (2.3, .012, .45)):
        n = g.n("ShaderNodeTexNoise", {"Vector": d.outputs[0], "Scale": s*scale, "Detail": 5.0}); r = g.n("ShaderNodeMapRange", {"Value": g.math("ABSOLUTE", g.math("SUBTRACT", n.outputs[0], .5)), "From Min": 0.0, "From Max": wd, "To Min": k, "To Max": 0.0}); tot = r.outputs[0] if tot is None else g.math("MAXIMUM", tot, r.outputs[0])
    cl = g.n("ShaderNodeTexNoise", {"Vector": v, "Scale": .7*scale, "Detail": 6.0}); body = g.mixc(g.math("MULTIPLY", cl.outputs[0], .35), (*base, 1), tuple(x*.78 for x in base)+(1,)); g.l.new(g.n("ShaderNodeBsdfPrincipled", {"Base Color": g.mixc(tot, body, (*vein, 1)), "Roughness": .12, "Coat Weight": .4, "Coat Roughness": .05}).outputs[0], out.inputs[0]); return m

def sheer():
    m, g, out = fresh("i_sheer"); x = g.n("ShaderNodeMixShader", {0: .62}); t = g.n("ShaderNodeMixShader", {0: .55}); g.l.new(g.n("ShaderNodeBsdfDiffuse", {0: (.86, .83, .77, 1)}).outputs[0], t.inputs[1]); g.l.new(g.n("ShaderNodeBsdfTranslucent", {0: (.9, .87, .81, 1)}).outputs[0], t.inputs[2]); g.l.new(g.n("ShaderNodeBsdfTransparent").outputs[0], x.inputs[1]); g.l.new(t.outputs[0], x.inputs[2]); g.l.new(x.outputs[0], out.inputs[0]); return m

# ---------- sky: golden hour blending into dusk ----------
def brightest(path):
    i = img(path); w, h = i.size; a = np.empty(w*h*4, np.float32); i.pixels.foreach_get(a); l = a.reshape(h, w, 4)[..., :3].sum(2); y, x = np.unravel_index(np.argmax(l), l.shape); return 360*(x+.5)/w, 180*(y+.5)/h-90
def sky(sun_az, dusk_az):
    """sun_az: compass-style azimuth of the sun, degrees from south towards west"""
    w = bpy.data.worlds.new("film_sky"); w.use_nodes = True; w.node_tree.nodes.clear(); g = Nodes(w.node_tree); out = g.n("ShaderNodeOutputWorld"); tc = g.n("ShaderNodeTexCoord"); mix = g.n("ShaderNodeMixShader"); mix.name = "dusk"; mix.inputs[0].default_value = 0
    for k, (f, st, az) in enumerate((("qwantani_sunset_puresky", .72, sun_az), ("qwantani_dusk_2_puresky", .10, dusk_az))):
        p = f"{ASSETS}/hdri/{f}.hdr"; u, el = brightest(p)
        # equirect u=180 deg looks along +X after Blender's convention; turn that bearing onto the sun
        want = math.radians(-90-az); have = math.radians(180-u) ; r = g.n("ShaderNodeMapping", {"Vector": tc.outputs["Generated"], "Rotation": (0, 0, -(want-have))}, vector_type="POINT")
        e = g.n("ShaderNodeTexEnvironment", {0: r.outputs[0]}, image=img(p)); b = g.n("ShaderNodeBackground", {0: e.outputs[0], 1: st}); b.name = f"sky{k}"; g.l.new(b.outputs[0], mix.inputs[1+k]); print("sky", f, "sun at", round(u), round(el, 1))
    g.l.new(mix.outputs[0], out.inputs[0]); return w

def post(sc):
    """bloom, distance haze and a gentle grade"""
    t = bpy.data.node_groups.new("film_post", "CompositorNodeTree"); t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); sc.compositing_node_group = t; sc.render.use_compositing = True; g = Nodes(t)
    r = g.n("CompositorNodeRLayers"); r.scene = sc
    gl = g.n("CompositorNodeGlare", {"Type": "Bloom", "Quality": "High", "Threshold": 1.1, "Strength": .22, "Size": .55, "Maximum": 30.0, "Image": r.outputs["Image"]}); ld = g.n("CompositorNodeLensdist", {"Image": gl.outputs[0], "Dispersion": .006, "Fit": True})
    o = g.n("NodeGroupOutput"); g.l.new(ld.outputs[0], o.inputs[0]); return dict(bloom=gl.inputs["Strength"])
