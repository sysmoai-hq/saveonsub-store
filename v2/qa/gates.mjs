// Browser quality gates for the v2 preview (run against `python v2/serve.py`).
//   node v2/qa/gates.mjs --base http://127.0.0.1:8765 --axe /path/to/axe.min.js --out gates.csv [--shots DIR]
// Needs Playwright (devDependency of the QA machine, not of the site) and a local copy of axe-core. Nothing here ships to visitors.
import { createRequire } from 'node:module';
import fs from 'node:fs';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const arg = (name, def) => { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : def; };
const base = arg('base', 'http://127.0.0.1:8765'), axePath = arg('axe', ''), out = arg('out', 'gates.csv'), shots = arg('shots', '');
const widths = arg('widths', '320,360,390,768,1024,1280,1536').split(',').map(Number);
const PAGES = [
  ['home', 'en', '/'], ['home', 'bn', '/bn'], ['all', 'en', '/all'], ['all', 'bn', '/bn/all'],
  ['category', 'en', '/c/ai-assistants'], ['category', 'bn', '/bn/c/ai-assistants'],
  ['product', 'en', '/p/chatgpt-plus'], ['product', 'bn', '/bn/p/chatgpt-plus'], ['product-on-request', 'en', '/p/cursor'], ['product-on-request', 'bn', '/bn/p/cursor'],
  ['prices', 'en', '/prices'], ['prices', 'bn', '/bn/prices'], ['offers', 'en', '/offers'], ['offers', 'bn', '/bn/offers'],
  ['students', 'en', '/students'], ['students', 'bn', '/bn/students'], ['how-to-order', 'en', '/how-to-order'], ['how-to-order', 'bn', '/bn/how-to-order'],
  ['about', 'en', '/about'], ['about', 'bn', '/bn/about'], ['contact', 'en', '/contact'], ['contact', 'bn', '/bn/contact'], ['faq', 'en', '/faq'], ['faq', 'bn', '/bn/faq'],
  ['guide', 'en', '/blog/chatgpt-plus-price-in-bangladesh'], ['guide', 'bn', '/blog/claude-pro-bangladesh-kivabe-kinben'], ['guide-index', 'en', '/blog/'],
  ['search', 'en', '/search?q=chatgtp'], ['search', 'bn', '/bn/search?q=%E0%A6%9A%E0%A7%8D%E0%A6%AF%E0%A6%BE%E0%A6%9F%E0%A6%9C%E0%A6%BF%E0%A6%AA%E0%A6%BF%E0%A6%9F%E0%A6%BF'],
  ['notfound', 'en', '/no-such-page'], ['styleguide', 'en', '/v2-styleguide'], ['styleguide', 'bn', '/bn/v2-styleguide'],
  ['pseudo-home', 'en-XA', '/xa/'], ['pseudo-product', 'en-XA', '/xa/p/chatgpt-plus'],
];
const rows = [['template', 'lang', 'width', 'gate', 'result', 'value']];
const add = (t, l, w, gate, ok, value) => rows.push([t, l, w, gate, ok ? 'PASS' : 'FAIL', String(value).replace(/[\r\n,]+/g, ' ')]);
const axeSrc = axePath ? fs.readFileSync(axePath, 'utf8') : '';
if (shots) fs.mkdirSync(shots, { recursive: true });
const browser = await chromium.launch();
for (const [tpl, lang, path] of PAGES) {
  for (const w of widths) {
    const ctx = await browser.newContext({ viewport: { width: w, height: w < 700 ? 780 : 900 }, deviceScaleFactor: 1 });
    const page = await ctx.newPage();
    const hosts = new Set(), errors = [];
    page.on('request', (r) => hosts.add(new URL(r.url()).host));
    page.on('console', (m) => { if (m.type() === 'error' && !/404 \(Not Found\)|status of 404/.test(m.text())) errors.push(m.text().slice(0, 120)); });
    page.on('pageerror', (e) => errors.push(String(e).slice(0, 120)));
    await page.addInitScript(() => { window.__cls = 0; new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; }).observe({ type: 'layout-shift', buffered: true }); });
    await page.goto(base + path, { waitUntil: 'networkidle' });
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(250);
    const m = await page.evaluate(() => {
      const de = document.documentElement;
      const small = [...document.querySelectorAll('a[href],button,input,summary')].filter((el) => {
        const r = el.getBoundingClientRect(); if (!r.width || !r.height) return false;
        const cs = getComputedStyle(el); if (cs.display === 'inline' && el.closest('p,li,td,th,dd,small,blockquote,.prose')) return false; // links inside running text are exempt (WCAG 2.5.8 inline exception)
        if (el.closest('.label__name')) { const c = el.closest('.label').getBoundingClientRect(); return c.height < 44 || c.width < 44; } // stretched link: the whole label is the target
        return r.height < 44 || r.width < 44;
      }).map((el) => (el.className || el.tagName) + ':' + Math.round(el.getBoundingClientRect().width) + 'x' + Math.round(el.getBoundingClientRect().height));
      const h1 = document.querySelector('h1'), h1s = h1 ? getComputedStyle(h1) : null;
      return { sw: de.scrollWidth, cw: de.clientWidth, cls: window.__cls, small, robots: (document.querySelector('meta[name=robots]') || {}).content || '',
        fonts: [...document.fonts].filter((f) => f.status === 'loaded').map((f) => f.family.replace(/"/g, '')), lang: de.lang,
        h1lh: h1s ? parseFloat(h1s.lineHeight) / parseFloat(h1s.fontSize) : 0, h1clip: h1 ? h1.scrollHeight > h1.clientHeight + 1 : false };
    });
    add(tpl, lang, w, 'no-horizontal-scroll', m.sw <= m.cw, `${m.sw}/${m.cw}`);
    add(tpl, lang, w, 'layout-shift-zero', m.cls < 0.001, m.cls.toFixed(4));
    add(tpl, lang, w, 'no-third-party-host', [...hosts].every((h) => h === new URL(base).host), [...hosts].join(' '));
    add(tpl, lang, w, 'no-console-error', errors.length === 0, errors.join(' | ') || 'none');
    add(tpl, lang, w, 'noindex', /noindex/.test(m.robots), m.robots);
    add(tpl, lang, w, 'targets-44px', m.small.length === 0, m.small.slice(0, 4).join(' ') || 'none');
    if (m.lang.startsWith('bn')) {
      add(tpl, lang, w, 'bangla-font-loaded', m.fonts.includes('Noto Bengali V2'), [...new Set(m.fonts)].join(' '));
      add(tpl, lang, w, 'bangla-heading-not-clipped', !m.h1clip && m.h1lh >= 1.35, `line-height ${m.h1lh.toFixed(2)}`);
    }
    if (axeSrc) {
      await page.evaluate(axeSrc);
      const res = await page.evaluate(async () => { const r = await window.axe.run(document, { resultTypes: ['violations'] }); return r.violations.map((v) => ({ id: v.id, impact: v.impact, n: v.nodes.length, sel: v.nodes[0].target.join(' ') })); });
      const bad = res.filter((v) => v.impact === 'serious' || v.impact === 'critical');
      add(tpl, lang, w, 'axe-serious-critical', bad.length === 0, bad.map((v) => `${v.id}(${v.n}) ${v.sel}`).join(' | ') || `0 (minor/moderate: ${res.length - bad.length})`);
    }
    if (shots && [360, 390, 768, 1280].includes(w)) await page.screenshot({ path: `${shots}/v2-${tpl}-${lang}-${w}.png`, fullPage: true });
    await ctx.close();
  }
  // once per page: no JavaScript, reduced motion, dark scheme
  const nojs = await browser.newContext({ viewport: { width: 390, height: 780 }, javaScriptEnabled: false });
  const p1 = await nojs.newPage(); await p1.goto(base + path, { waitUntil: 'load' });
  const n = await p1.evaluate(() => ({ h1: !!document.querySelector('h1'), links: document.querySelectorAll('main a[href]').length, menu: !!document.querySelector('details.menu summary') || innerWidth >= 896 }));
  add(tpl, lang, 390, 'works-without-javascript', n.h1 && n.menu && (n.links > 0 || tpl === 'search'), `h1=${n.h1} native-menu=${n.menu} links=${n.links}`);
  await nojs.close();
  const rm = await browser.newContext({ viewport: { width: 390, height: 780 }, reducedMotion: 'reduce', colorScheme: 'dark' });
  const p2 = await rm.newPage(); await p2.goto(base + path, { waitUntil: 'load' });
  const anim = await p2.evaluate(() => document.getAnimations().length);
  add(tpl, lang, 390, 'reduced-motion-no-animation', anim === 0, `${anim} running animations`);
  if (axeSrc) {
    await p2.evaluate(axeSrc);
    const dark = await p2.evaluate(async () => (await window.axe.run(document, { runOnly: ['color-contrast'] })).violations.reduce((a, v) => a + v.nodes.length, 0));
    add(tpl, lang, 390, 'dark-mode-contrast', dark === 0, `${dark} contrast failures`);
  }
  await rm.close();
  console.log(tpl, lang);
}
await browser.close();
fs.writeFileSync(out, rows.map((r) => r.join(',')).join('\n') + '\n');
const fails = rows.filter((r) => r[4] === 'FAIL');
console.log(`gates: ${rows.length - 1} checks, ${fails.length} failed -> ${out}`);
process.exit(fails.length ? 1 : 0);
