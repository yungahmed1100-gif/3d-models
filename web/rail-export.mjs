// Samples the story's camera rail for Blender. Usage: node rail-export.mjs <out.json> <beat,beat,...|all:count>
import { writeFileSync } from 'node:fs';
import { makeRail, lift } from './src/rail.js';
const [out, spec, aspect = '1.778'] = process.argv.slice(2), rail = makeRail({ aspect: +aspect });
const beats = spec.startsWith('all:') ? Array.from({ length: +spec.slice(4) }, (_, i) => i / (+spec.slice(4) - 1) * rail.end) : spec.split(',').map(Number);
writeFileSync(out, JSON.stringify(beats.map((b) => ({ b, pose: Array.from(rail.at(b)), lift: lift(b) }))));
