# 3D models

Live at https://3d-models-brown.vercel.app

## Parametric tower

Built in Blender from drawing A-202 rev D (rear elevation and refuge floor plan).

| Path | What it is |
|---|---|
| `public/` | The website: `index.html` (scroll story), `explore/` (tower viewer), `saltline/` (landing page), `models/`. Vercel serves this folder. |
| `web/src/` | Source for the story (`story.js`, `rail.js`, `build-up.js`, `interior.js`, `world.js`) and the viewer (`main.js`). |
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

### The scroll story

The home page builds the tower as you scroll, tours the roof terrace, a level 45 apartment, the level 40 refuge floor and the
lobby, then rides the lift back up and pulls out. The camera path is a table in `web/src/rail.js`. The interiors are an original
design, not part of the drawing. Their lighting is baked in Blender.

### Rebuild

```sh
cd blender
./headless.sh build.py export.py                  # tower
./headless.sh bake.py export_interiors.py         # interiors, about 20 minutes (ONLY=Refuge re-bakes one room)
cd ../web && npm install
npm run compress && npm run build                 # writes ../public
npm run serve                                     # http://localhost:4173
node check-story.mjs /tmp http://localhost:4173/  # camera collisions, frame rate, phones, failure cases
```

`build.py` replaces the "Parametric Tower" collection and `bake.py` the "Story Interiors" one, so keep manual edits in a copy.

## Saltline Builders

`public/saltline/index.html` is a self-contained landing page for a fictional builder; its figures are invented.
Photos and video load from Higgsfield, and Lenis and mp4box from unpkg.
