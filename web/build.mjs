import { build } from 'esbuild';
import { copyFileSync, mkdirSync } from 'node:fs';
mkdirSync('dist', { recursive: true });
await build({ entryPoints: { viewer: 'src/main.js', style: 'src/style.css' }, outdir: 'dist', bundle: true, minify: true, format: 'esm', target: 'es2022', loader: { '.woff2': 'file', '.woff': 'empty' }, assetNames: 'fonts/[name]' });
copyFileSync('src/index.html', 'dist/index.html');
copyFileSync('../model/tower.glb', 'dist/tower.glb');
