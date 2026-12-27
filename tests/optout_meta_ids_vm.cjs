// Synthetic, no-network test: the WhatsApp attribution line must not carry Meta
// cookie ids once the visitor has turned measurement off (or sends GPC/DNT).
// Runs the real assets/measurement.js inside a Node VM.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const src = fs.readFileSync(path.join(root, 'assets/measurement.js'), 'utf8');

const FBC = 'fb.1.1700000000000.TESTCLICK';
const FBP = 'fb.1.1700000000000.123456789';
const WA = 'https://wa.me/8801305869242?text=Hello';

function makeBrowser({ consent = null, gpc = false, dnt = false, windowDnt = false } = {}) {
  const store = new Map(consent ? [['sos_ads_consent_v1', consent]] : []);
  const clicks = [];
  const storage = map => ({
    getItem: k => map.has(k) ? map.get(k) : null,
    setItem: (k, v) => { map.set(k, String(v)); }
  });
  const ctx = {
    URL, URLSearchParams,
    document: {
      cookie: `_fbc=${FBC}; _fbp=${FBP}`, referrer: '',
      addEventListener: (name, fn) => { if (name === 'click') clicks.push(fn); }
    },
    navigator: { globalPrivacyControl: gpc, doNotTrack: dnt ? '1' : '0' },
    doNotTrack: windowDnt ? '1' : undefined,
    location: { pathname: '/p/canva-pro', search: '', href: 'https://saveonsub.com/p/canva-pro' },
    localStorage: storage(store), sessionStorage: storage(new Map()),
    CustomEvent: class { constructor(type, o = {}) { this.type = type; this.detail = o.detail; } },
    dispatchEvent: () => true,
    waLink: text => 'https://wa.me/8801305869242?text=' + encodeURIComponent(text)
  };
  ctx.window = ctx;
  vm.createContext(ctx);
  vm.runInContext(src, ctx, { filename: 'measurement.js' });
  // A real <a href="https://wa.me/...">, clicked the way the page would deliver it.
  const link = {
    href: WA, textContent: 'Order on WhatsApp',
    getAttribute() { return this.href; },
    closest() { return this; }
  };
  const click = () => { clicks.forEach(fn => fn({ target: link })); return text(link.href); };
  return { ctx, store, click };
}

const text = href => new URL(href).searchParams.get('text');

function assertIds(msg, expected, label) {
  assert.ok(msg.includes('[SOS attribution: source=/p/canva-pro'), label + ': source context stays');
  assert.equal(msg.includes('fbc=' + FBC), expected, label + ': fbc');
  assert.equal(msg.includes('fbp=' + FBP), expected, label + ': fbp');
  assert.ok(msg.trim().endsWith(']'), label + ': line stays well formed');
}

for (const [label, opts, expected] of [
  ['default', {}, true],
  ['granted', { consent: 'granted' }, true],
  ['opted out', { consent: 'denied' }, false],
  ['GPC', { gpc: true }, false],
  ['navigator DNT', { dnt: true }, false],
  ['window DNT', { windowDnt: true }, false],
  ['GPC beats grant', { consent: 'granted', gpc: true }, false]
]) {
  const b = makeBrowser(opts);
  assertIds(b.click(), expected, label + ' static link');
  assertIds(text(b.ctx.waLink('Order SOS-1')), expected, label + ' checkout link');
}

// Opting out on a page where a link was already filled in must clean that link too.
const b = makeBrowser();
assertIds(b.click(), true, 'before opt-out');
b.store.set('sos_ads_consent_v1', 'denied');
const after = b.click();
assertIds(after, false, 'same link after opt-out');
assert.ok(after.startsWith('Hello\n\n'), 'customer text is untouched');
assertIds(text(b.ctx.waLink('Order SOS-2')), false, 'new link after opt-out');

process.stdout.write('PASS: WhatsApp attribution honours measurement opt-out\n');
