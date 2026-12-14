"""Run after bake.py: writes the story interiors to model/interiors-source.glb."""
import bpy, os, re, sys
ROOT = globals().get("ROOT"); sys.path.insert(0, ROOT + "/blender"); import kit
col = bpy.data.collections["Story Interiors"]
for q in bpy.context.view_layer.objects: q.select_set(False)
for q in col.objects:
    clean = re.sub(r"\.\d{3}$", "", q.name)              # room groups must keep their plain names for the web page
    if clean != q.name and clean not in bpy.data.objects: q.name = clean
    q.select_set(True)
bpy.ops.export_scene.gltf(filepath=ROOT+"/model/interiors-source.glb", export_format="GLB", use_selection=True, export_yup=True, export_extras=False, export_animations=False, export_normals=True)
print("interiors", os.path.getsize(ROOT+"/model/interiors-source.glb"), sorted(q.name for q in col.objects))
if not os.environ.get("DRAFT"): kit.portable(ROOT+"/blender/parametric-tower.blend")
