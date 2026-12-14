import { build } from 'esbuild';
import { copyFileSync, mkdirSync } from 'node:fs';
const out = '../public/explore';
mkdirSync(out, { recursive: true }); mkdirSync('../public/models', { recursive: true });
await build({ entryPoints: { viewer: 'src/main.js', style: 'src/style.css' }, outdir: out, bundle: true, minify: true, format: 'esm', target: 'es2022', loader: { '.woff2': 'file', '.woff': 'empty' }, assetNames: 'fonts/[name]' });
copyFileSync('src/index.html', `${out}/index.html`);
copyFileSync('../model/tower.glb', '../public/models/tower.glb');
