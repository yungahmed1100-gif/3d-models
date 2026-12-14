"""Run inside Blender after build.py: saves the .blend and writes the uncompressed GLB."""
import bpy, os
ROOT = globals().get("ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(ROOT + "/model", exist_ok=True)
for o in bpy.context.view_layer.objects: o.select_set(False)
objs = list(bpy.data.collections["Parametric Tower"].objects)
for o in objs: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=ROOT + "/model/tower-source.glb", export_format="GLB", use_selection=True,
    export_yup=True, export_extras=True, export_cameras=False, export_lights=False, export_animations=False, export_apply=False)
for o in objs: o.select_set(False)
import sys; sys.path.insert(0, ROOT + "/blender"); import kit
if not os.environ.get("NOSAVE"): kit.portable(ROOT + "/blender/parametric-tower.blend")
print("ok", os.path.getsize(ROOT + "/model/tower-source.glb"))
