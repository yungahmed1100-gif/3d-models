"""Run inside Blender after build.py: saves the .blend and writes the uncompressed GLB."""
import bpy, os
ROOT = globals().get("ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(ROOT + "/model", exist_ok=True)
for o in bpy.context.view_layer.objects: o.select_set(False)
objs = list(bpy.data.collections["Parametric Tower"].objects)
for o in objs: o.select_set(True)
area = next(a for a in bpy.context.screen.areas if a.type == "VIEW_3D"); region = next(r for r in area.regions if r.type == "WINDOW")
with bpy.context.temp_override(area=area, region=region):
    bpy.ops.export_scene.gltf(filepath=ROOT + "/model/tower-source.glb", export_format="GLB", use_selection=True,
        export_yup=True, export_extras=True, export_cameras=False, export_lights=False, export_animations=False, export_apply=False)
for o in objs: o.select_set(False)
for im in bpy.data.images:                              # portable paths; the textures are packed too
    if im.source == "FILE" and im.filepath_raw: im.filepath_raw = "//textures/" + os.path.basename(im.filepath_raw)
    for pk in im.packed_files: pk.filepath = "//textures/" + os.path.basename(pk.filepath)
bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/blender/parametric-tower.blend")
print("ok", os.path.getsize(ROOT + "/model/tower-source.glb"))
