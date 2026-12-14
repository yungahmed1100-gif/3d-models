# Parametric tower: web 3D model

Built in Blender from drawing A-202 rev D (rear elevation and refuge floor plan).

| Path | What it is |
|---|---|
| `web/dist/` | Finished viewer. Upload this folder to any static host. |
| `model/tower.glb` | Web model, about 2 MB (meshopt + WebP). Needs a loader with meshopt support. |
| `model/tower-source.glb` | Uncompressed model for any other 3D tool. |
| `blender/parametric-tower.blend` | Editable scene. |
| `blender/*.py` | Scripts that generate the geometry. |

## Put it on a site

```html
<iframe src="/tower/?embed" title="3D model of the tower" style="width:100%;height:80vh;border:0" loading="lazy" allowfullscreen></iframe>
```

`?embed` hides the title block and `?nonotes` hides the callouts. Link to a state with
`#level=30`, `#view=crown` (`facade`, `podium`, `entrance`) and `#night=1`.

Serve it over http(s); opening `index.html` from disk will not load the model.

## Use the GLB in your own three.js scene

```js
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
const { scene } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/tower.glb');
scene.getObjectByName('Level_30');   // Level_13 to Level_45; also Crown, Terrace, Facade, Podium, Amenity, Site
```

Units are metres, Y is up, and the south facade faces +Z.

## Rebuild

1. In Blender's scripting tab, run `blender/build.py`, then `blender/export.py`. This replaces the "Parametric Tower" collection, so keep manual edits outside it or in a copy.
2. In `web/`: `npm install`, `npm run compress`, `npm run build`, `npm run serve`.
