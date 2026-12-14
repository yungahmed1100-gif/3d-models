"""Packs Blender's distance maps into one small file for the page. Runs inside Blender, which reads EXR:
Blender --background --factory-startup --python web/film-depth.py -- <folder of dNNNN.exr> <frames> <out.bin> [divide]
One byte per point holding nearness (1/distance) against the frame's nearest point: that is what decides how far things shift on
screen, and it is linear across flat surfaces. Stored as the difference from a simple prediction, then gzipped."""
import bpy, gzip, sys, numpy as np
src, n, out, div = (sys.argv[sys.argv.index("--")+1:]+["2"])[:4]; n, div = int(n), int(div); parts, near = [], []
for k in range(n):
    im = bpy.data.images.load(f"{src}/d{k:04d}.exr"); im.colorspace_settings.name = "Non-Color"; (w, h), c = im.size, im.channels; a = np.empty(w*h*c, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    z = a.reshape(h, w, c)[::-1, :, 0][div//2::div, div//2::div]                                     # nearest sample, never an average: averages across an edge are distances where nothing is
    v = 1/np.maximum(z, .05); top = float(np.percentile(v, 99.9)); near.append(top); parts.append(np.round(np.clip(v/top, 0, 1)*255).astype(np.uint8))
v = np.stack(parts).astype(np.int16); up = np.pad(v, ((0, 0), (1, 0), (0, 0)))[:, :-1]; left = np.pad(v, ((0, 0), (0, 0), (1, 0)))[:, :, :-1]; ul = np.pad(v, ((0, 0), (1, 0), (1, 0)))[:, :-1, :-1]
p = up+left-ul; pa, pb, pc = abs(p-left), abs(p-up), abs(p-ul); pred = np.where((pa <= pb) & (pa <= pc), left, np.where(pb <= pc, up, ul))  # the same predictor PNG uses
head = np.array([v.shape[2], v.shape[1], n, 0], np.uint16).tobytes()+np.array(near, np.float32).tobytes(); blob = gzip.compress(head+((v-pred) & 255).astype(np.uint8).tobytes(), 9, mtime=0); open(out, "wb").write(blob); print("PACKED", v.shape, round(len(blob)/1e6, 2), "MB")
