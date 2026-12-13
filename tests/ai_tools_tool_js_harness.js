// Runs the generated /ai-tools/data/tool.js against fake fetch/location/window and prints
// the <h1> it ends up showing for each scenario, as JSON. Used by tests/test_ai_tools_tool_links.py.
const src = require("fs").readFileSync(process.argv[2], "utf8");
function run(hash, search, delay) {
  const listeners = {}, box = { innerHTML: "" }, loc = { hash, search };
  const data = {
    "/ai-tools/data/search.json": { tools: [{ s: "a b", cat: "x", cn: "X", n: "AB" }, { s: "chatgpt", cat: "x", cn: "X", n: "C" }, { s: "claude", cat: "y", cn: "Y", n: "Cl" }], wa: "1", rate: 1 },
    "/ai-tools/data/c/x.json": { tools: [{ slug: "a b", name: "AB", what: {}, uses: {}, limits: {} }, { slug: "chatgpt", name: "ChatGPT", what: {}, uses: {}, limits: {} }] },
    "/ai-tools/data/c/y.json": { tools: [{ slug: "claude", name: "Claude", what: {}, uses: {}, limits: {} }] },
    "/ai-tools/data/prices.json": { prices: [] },
  };
  global.fetch = (u) => new Promise((r) => setTimeout(() => r({ json: () => data[u] }), (delay && delay(u)) || 1));
  global.document = { getElementById: () => box, title: "" };
  global.location = loc;
  global.window = { addEventListener: (n, f) => (listeners[n] = f), scrollTo() {} };
  eval(src);
  return { box, fire: (h) => { loc.hash = h; listeners.hashchange && listeners.hashchange(); } };
}
const h1 = (b) => (b.innerHTML.match(/<h1>(.*?)<\/h1>/) || [, ""])[1];
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  const out = {};
  let r = run("#t=a%20b", ""); await wait(20); out.encoded = h1(r.box);
  r = run("", "?t=chatgpt"); await wait(20); out.oldQuery = h1(r.box);
  r = run("#t=chatgpt", "?t=claude"); await wait(20); out.hashWins = h1(r.box);
  r = run("#t=chatgpt", ""); await wait(20); r.fire("#main"); await wait(20); out.skipLink = h1(r.box);
  r = run("#t=chatgpt", ""); await wait(20); r.fire(""); await wait(20); out.emptyHash = h1(r.box);
  r = run("#t=chatgpt", ""); await wait(20); r.fire("#t=claude"); await wait(20); out.compareWith = h1(r.box);
  r = run("#t=chatgpt", "", (u) => (u.includes("/c/x") ? 50 : 1)); await wait(5); r.fire("#t=claude"); await wait(100); out.race = h1(r.box);
  r = run("#t=nope", ""); await wait(20); out.unknown = h1(r.box);
  console.log(JSON.stringify(out));
})();
