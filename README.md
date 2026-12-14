# 3D models

Live at https://3d-models-brown.vercel.app

## Parametric tower

Built in Blender from drawing A-202 rev D (rear elevation and refuge floor plan).

| Path | What it is |
|---|---|
| `public/` | The website: `index.html` (scroll film), `explore/` (tower viewer), `saltline/` (landing page), `models/`. Vercel serves this folder. |
| `web/src/` | Source for the film page (`film.js`, `rail.js`) and the 3D viewer (`main.js`, `stage.js`). |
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

### The scroll film

The home page is a path-traced film of the tower that plays as you scroll: it rises from a waterfront, the camera tours the
roof terrace, a level 45 residence, the level 40 refuge floor and the arrival hall, rides the lift and sweeps out at sunset.
The interiors, peninsula and skyline are an original design, not part of the drawing.

- `web/src/rail.js`: the camera path. `web/src/film.js`: the player. `blender/film.py` and `film_look.py`: scene, light and materials.
- `web/src/film-type.js`: the words. Captions rise word by word; signs are fixed to measured surfaces in the scene (marble wall, stone core, lift doors).
  The height counter is drawn by `film-view.js` so the tower stands in front of it.
- `web/src/film-view.js`: draws the moments between frames. Each frame ships with a distance map (`public/film/*.bin`), so the page can re-project
  the two nearest frames to the exact camera for any scroll position.
- `public/film/`: `tower.mp4` (wide, 480 frames) and `tower-tall.mp4` (phones, 360 frames).
- Skies, plants and most surface textures are CC0 from [Poly Haven](https://polyhaven.com).

### Rebuild

```sh
cd web && npm install && npm run build            # page only, seconds
npm run serve                                     # http://localhost:4173
node check-film.mjs /tmp                          # every screen size, slow networks, old browsers, reduced motion
node check-motion.mjs                             # is the movement continuous?
node check-views.mjs wide ../public/film/tower.bin /tmp   # in-between views against real frames
cd .. && sh film-render.sh wide                   # about 2 hours on an M2; resumable
sh film-render.sh tall                            # about 1 hour
cd blender && ./headless.sh build.py export.py    # the tower model for the 3D viewer, then: cd ../web && npm run compress
```

## Saltline Builders

`public/saltline/index.html` is a self-contained landing page for a fictional builder; its figures are invented.
Photos and video load from Higgsfield, and Lenis and mp4box from unpkg.
