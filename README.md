# 3D models

Live at https://3d-models-brown.vercel.app

## Parametric tower

Built in Blender from drawing A-202 rev D (rear elevation and refuge floor plan).

| Path | What it is |
|---|---|
| `public/` | The website: `explore/` (tower viewer), `saltline/` (landing page), `models/`. Vercel serves this folder. |
| `web/src/` | Viewer source. |
| `model/tower.glb` | Web model, about 2 MB (meshopt + WebP). Needs a loader with meshopt support. |
| `model/tower-source.glb` | Uncompressed model for any other 3D tool. |
| `blender/parametric-tower.blend` | Editable scene. |
| `blender/*.py` | Scripts that generate the geometry. |

### Put it on a site

```html
<iframe src="https://3d-models-brown.vercel.app/explore/?embed" title="3D model of the tower" style="width:100%;height:80vh;border:0" loading="lazy" allowfullscreen></iframe>
```

`?embed` hides the title block and `?nonotes` hides the callouts. Link to a state with
`#level=30`, `#view=crown` (`facade`, `podium`, `entrance`) and `#night=1`.

To host it yourself, upload `public/explore/` and `public/models/` side by side. The viewer needs http(s); it will not load from disk.

### Use the GLB in your own three.js scene

```js
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
const { scene } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/models/tower.glb');
scene.getObjectByName('Level_30');   // Level_13 to Level_45; also Crown, Terrace, Facade, Podium, Amenity, Site
```

Units are metres, Y is up, and the south facade faces +Z.

### Rebuild

1. In Blender's scripting tab, run `blender/build.py`, then `blender/export.py`. This replaces the "Parametric Tower" collection, so keep manual edits outside it or in a copy.
2. In `web/`: `npm install`, `npm run compress`, `npm run build`, `npm run serve`.

## Saltline Builders

`public/saltline/index.html` is a self-contained landing page for a fictional builder; its figures are invented.
Photos and video load from Higgsfield, and Lenis and mp4box from unpkg.
