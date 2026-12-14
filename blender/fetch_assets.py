"""Downloads the CC0 Poly Haven skies, materials and plants the film uses into blender/assets (not committed)."""
import json, os, sys, urllib.request, concurrent.futures as cf
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets"); UA = {"User-Agent": "archviz-asset-fetch/1.0"}
HDRI = {"qwantani_sunset_puresky": "4k", "qwantani_dusk_2_puresky": "2k"}
TEX = """marble_01 european_walnut_veneer_05 american_walnut_veneer oak_veneer_01 laminate_floor_02 plank_flooring_04 wool_boucle curly_teddy_natural rough_linen
poly_wool_herringbone white_plaster_02 brushed_concrete_03 leafy_grass clean_asphalt concrete_pavers_02 terrazzo_tiles white_sandstone_blocks_02 beige_wall_001 leather_white""".split()
MODELS = "jacaranda_tree pachira_aquatica_01 calathea_orbifolia_01 anthurium_botany_01 fern_02 shrub_02 shrub_04 ceramic_vase_01 ceramic_vase_03 decorative_book_set_01 carved_wooden_plate potted_plant_02".split()
def get(url): return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
def save(url, path):
    if os.path.exists(path) and os.path.getsize(path): return 0
    os.makedirs(os.path.dirname(path), exist_ok=True); b = get(url); open(path, "wb").write(b); return len(b)
jobs = []
for k, r in HDRI.items(): jobs.append((json.loads(get(f"https://api.polyhaven.com/files/{k}"))["hdri"][r]["hdr"]["url"], f"{OUT}/hdri/{k}.hdr"))
for k in TEX:
    f = json.loads(get(f"https://api.polyhaven.com/files/{k}"))
    for m, n in (("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough")):
        if m in f: jobs.append((f[m]["2k"]["jpg"]["url"], f"{OUT}/tex/{k}_{n}.jpg"))
        else: print("no", m, "for", k)
for k in MODELS:
    f = json.loads(get(f"https://api.polyhaven.com/files/{k}"))["blend"]; g = f["1k" if "1k" in f else sorted(f)[0]]["blend"]
    jobs.append((g["url"], f"{OUT}/models/{k}/{k}.blend"))
    for p, i in g.get("include", {}).items(): jobs.append((i["url"], f"{OUT}/models/{k}/{p}"))
with cf.ThreadPoolExecutor(10) as ex: n = list(ex.map(lambda j: save(*j), jobs))
print(len(jobs), "files", round(sum(n)/1e6), "MB new")
