import { chromium } from 'playwright';
const out = process.argv[2], b = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
const errs = [];
async function shot(name, w, h, url, act, o = {}) {
  const p = await b.newPage({ viewport: { width: w, height: h }, reducedMotion: 'reduce', ...o }); p.on('console', (m) => ['error', 'warning'].includes(m.type()) && errs.push(`${name}: ${m.text()}`)); p.on('pageerror', (e) => errs.push(`${name}: ${e.message}`));
  await p.goto('http://localhost:4174/explore/' + url); await p.waitForSelector('html[data-ready]', { timeout: 30000 }); await p.waitForTimeout(700);
  if (act) { await act(p); await p.waitForTimeout(700); } await p.screenshot({ path: `${out}/${name}.png` });
  const sw = await p.evaluate(() => document.documentElement.scrollWidth > innerWidth); if (sw) errs.push(name + ': overflow'); await p.close();
}
await shot('day', 1440, 900, ''); await shot('night', 1440, 900, '#night=1'); await shot('l30', 1440, 900, '#level=30');
await shot('crown', 1440, 900, '#view=crown'); await shot('podium', 1440, 900, '#view=podium');
await shot('phone', 390, 844, '', null, { hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
await shot('facade', 1440, 900, '#view=facade'); await shot('nightbase', 1440, 900, '#view=entrance&night=1');
await shot('phone30', 390, 844, '#level=40', null, { hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
await shot('use', 1280, 720, '', async (p) => {
  const read = () => p.locator('#readout').innerText();
  await p.mouse.click(620, 330); await p.waitForTimeout(300); console.log('click floor ->', (await read()).replace(/\n/g, ' '), p.url().split('/').pop());
  await p.locator('#level').focus(); await p.keyboard.press('ArrowUp'); console.log('arrow up ->', (await read()).replace(/\n/g, ' '));
  const b = await p.locator('#level').boundingBox(); await p.mouse.click(b.x + 20, b.y + b.height * .5); console.log('slider mid ->', (await read()).replace(/\n/g, ' '));
  await p.click('#whole'); await p.waitForTimeout(300); console.log('show all ->', (await read()).replace(/\n/g, ' '));
  await p.click('.pin[aria-label="Parametric facade fins"]'); console.log('card:', await p.locator('#card h2').innerText());
});
{ const p = await b.newPage({ viewport: { width: 1440, height: 900 } }); await p.goto('http://localhost:4174/explore/'); await p.waitForSelector('html[data-ready]');
  console.log('fps while rotating', await p.evaluate(() => new Promise((r) => { let n = 0; const t = performance.now(); const f = () => { n++; performance.now() - t < 3000 ? requestAnimationFrame(f) : r(Math.round(n / 3)); }; f(); }))); await p.close(); }
console.log(errs.length ? errs.join('\n') : 'no errors'); await b.close();
