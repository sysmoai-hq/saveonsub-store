// Node VM check for the six order pages: values read from browser storage
// must never reach innerHTML as markup. Synthetic data, fake browser, no network.
const assert = require('assert'); const fs = require('fs'); const vm = require('vm'); const path = require('path');
const root = path.resolve(__dirname, '..');
const app = fs.readFileSync(path.join(root, 'assets/app.js'), 'utf8');
const CATALOG = { products: [{ id: 'demo', name: 'demo', icon: '*', request_price: false,
  plans: [{ plan_id: 'demo-1', label: 'demo plan', bdt: 100 }] }] };
const TAG = '<i>t</i>';   // harmless markup; it must come out as text

function run(file, store, pick) {
  const written = [];
  const el = () => { const e = { style: {}, classList: { toggle() {} }, value: '', textContent: '',
    appendChild() {}, setAttribute() {}, prepend() {}, remove() {} };
    Object.defineProperty(e, 'innerHTML', { set(v) { written.push(String(v)); }, get() { return ''; } });
    return e; };
  const els = {};
  const box = s => ({ getItem: k => (k in s ? s[k] : null), setItem: (k, v) => { s[k] = String(v); } });
  const ctx = { CATALOG, localStorage: box(store), sessionStorage: box({}), navigator: {}, console,
    location: { pathname: '/' + file.replace('.html', ''), href: '' },
    document: { documentElement: { lang: file.startsWith('bn/') ? 'bn' : 'en' }, querySelectorAll: () => [],
      querySelector: () => null, addEventListener() {}, createElement: el, body: { appendChild() {} },
      getElementById: id => (id === 'emptynote' ? null : (els[id] = els[id] || el())) },
    setTimeout: () => 0, clearTimeout() {}, setInterval: () => 0, clearInterval() {} };
  ctx.window = ctx; ctx.addEventListener = () => {}; ctx.open = () => ({});
  vm.createContext(ctx); vm.runInContext(app, ctx);
  const html = fs.readFileSync(path.join(root, file), 'utf8');
  const script = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]).find(pick);
  assert.ok(script, file + ': inline script not found');
  vm.runInContext(script, ctx);
  if (file.endsWith('checkout.html')) vm.runInContext('renderCart()', ctx);
  return written.join('\n');
}

const cart = JSON.stringify([{ id: 'demo', plan: 'demo plan', plan_id: 'demo-1', bdt: 100, name: 'demo ' + TAG, qty: 2 }]);
const order = { oid: 'SOS-1' + TAG, kind: 'order', method: 'bKash' + TAG, txn: '', total: '200' + TAG,
  at: '2026-01-01T00:00:00Z', items: [{ name: 'demo ' + TAG, plan: 'demo plan ' + TAG, qty: '2' + TAG, bdt: 100 }] };
const orders = { sos_last_order: JSON.stringify(order), sos_orders: JSON.stringify([order]) };
const good = Object.assign({}, order, { oid: 'SOS-1', method: 'bKash', total: 200,
  items: [{ name: 'demo', plan: 'demo plan', qty: 2, bdt: 100 }] });

for (const [file, store, pick] of [
  ['checkout.html', { sos_cart: cart }, s => s.includes('function renderCart')],
  ['bn/checkout.html', { sos_cart: cart }, s => s.includes('function renderCart')],
  ['order.html', orders, s => s.includes('lastOrder()')],
  ['bn/order.html', orders, s => s.includes('lastOrder()')],
  ['track.html', orders, s => s.includes("getElementById('myorders')")],
  ['bn/track.html', orders, s => s.includes("getElementById('myorders')")],
]) {
  const out = run(file, Object.assign({}, store), pick);
  assert.ok(out.length > 0, file + ': nothing was rendered');
  assert.ok(!out.includes('<i>'), file + ': a stored value reached innerHTML as markup');
  assert.ok(out.includes('&lt;i&gt;'), file + ': the stored text should still be shown, escaped');
  if (!file.endsWith('checkout.html')) {
    // Valid data renders exactly as before: quantity and amounts as plain numbers.
    const ok = run(file, { sos_last_order: JSON.stringify(good), sos_orders: JSON.stringify([good]) }, pick);
    assert.ok(ok.includes('×2'), file + ': quantity missing for a valid order');
    assert.ok(ok.includes('৳200'), file + ': amount missing for a valid order');
  }
}
console.log('stored values escape VM OK');
