/* SaveOnSub v2 preview: menu toggle and client-side search. Vanilla, no dependency, no storage, no network except the search index. */
(function () {
  "use strict";
  var doc = document;
  var menu = doc.querySelector("details.menu");
  if (menu) {
    doc.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && menu.open) { menu.open = false; menu.querySelector("summary").focus(); }
    });
    doc.addEventListener("click", function (e) { if (menu.open && !menu.contains(e.target)) menu.open = false; });
  }

  /* ---- search: Bangla and English, typo tolerant ---- */
  var BN_DIGITS = "০১২৩৪৫৬৭৮৯";
  /* words that describe intent, not a product: ignored when something else was typed */
  var STOP = ["price", "prices", "bd", "bangladesh", "in", "buy", "subscription", "plan", "dam", "daam", "koto", "দাম", "মূল্য", "বাংলাদেশ", "কত", "কিনব", "কিনবো", "প্ল্যান", "সাবস্ক্রিপশন"];

  function norm(s) {
    s = String(s || "").toLowerCase().normalize("NFC");
    s = s.replace(/[০-৯]/g, function (d) { return String(BN_DIGITS.indexOf(d)); });
    return s.replace(/[^a-z0-9ঀ-৿]+/g, " ").trim();
  }
  /* Damerau-Levenshtein distance with an early exit */
  function dist(a, b, max) {
    var la = a.length, lb = b.length;
    if (Math.abs(la - lb) > max) return max + 1;
    var prev2 = null, prev = [], cur, i, j;
    for (j = 0; j <= lb; j++) prev[j] = j;
    for (i = 1; i <= la; i++) {
      cur = [i];
      var best = cur[0];
      for (j = 1; j <= lb; j++) {
        var cost = a.charCodeAt(i - 1) === b.charCodeAt(j - 1) ? 0 : 1;
        cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost);
        if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) cur[j] = Math.min(cur[j], prev2[j - 2] + 1);
        if (cur[j] < best) best = cur[j];
      }
      if (best > max) return max + 1;
      prev2 = prev; prev = cur;
    }
    return prev[lb];
  }
  function scoreWord(q, words) {
    var best = 0;
    for (var i = 0; i < words.length; i++) {
      var w = words[i], s = 0;
      if (w === q) s = 10;
      else if (w.indexOf(q) === 0) s = 7;
      else if (q.length >= 3 && w.indexOf(q) > 0) s = 4;
      else if (q.length >= 4) {
        var max = q.length >= 7 ? 2 : 1;
        if (dist(q, w.slice(0, Math.max(q.length, Math.min(w.length, q.length + 1))), max) <= max) s = 3;
      }
      if (s > best) best = s;
    }
    return best;
  }
  function search(index, query) {
    var terms = norm(query).split(" ").filter(Boolean);
    var real = terms.filter(function (t) { return STOP.indexOf(t) < 0; });
    if (real.length) terms = real;
    if (!terms.length) return [];
    var out = [];
    index.forEach(function (row) {
      if (!row._w) { row._t = norm(row.t).split(" "); row._w = norm(row.t + " " + row.k).split(" "); row._j = norm(row.t).replace(/ /g, ""); }
      var total = 0;
      for (var i = 0; i < terms.length; i++) {
        var s = Math.max(scoreWord(terms[i], row._t) * 2, scoreWord(terms[i], row._w));
        if (!s && terms[i].length >= 4 && dist(terms[i], row._j.slice(0, terms[i].length + 1), 2) <= 2) s = 3;
        if (!s) return;
        total += s;
      }
      if (row.y === "p") total += 2;
      out.push({ row: row, score: total });
    });
    out.sort(function (a, b) { return b.score - a.score || a.row.t.length - b.row.t.length; });
    return out.slice(0, 24).map(function (x) { return x.row; });
  }
  window.sosV2 = { search: search, norm: norm }; /* exposed for tests */

  var list = doc.getElementById("search-results");
  if (!list) return;
  var input = doc.getElementById("q"), status = doc.getElementById("search-status");
  var types = JSON.parse(list.getAttribute("data-types") || "{}"), index = null, timer;
  function draw() {
    var q = input.value, rows = index && q.trim() ? search(index, q) : [];
    list.textContent = "";
    rows.forEach(function (r) {
      var li = doc.createElement("li"), a = doc.createElement("a"), b = doc.createElement("b"), small = doc.createElement("small");
      a.href = r.u; b.textContent = r.t; small.textContent = types[r.y] || "";
      a.appendChild(b); a.appendChild(small); li.appendChild(a); list.appendChild(li);
    });
    status.textContent = !q.trim() ? "" : rows.length ? status.getAttribute("data-count").replace("{n}", rows.length) : status.getAttribute("data-none");
  }
  var q0 = new URLSearchParams(location.search).get("q");
  if (q0) input.value = q0;
  fetch(list.getAttribute("data-index")).then(function (r) { return r.json(); }).then(function (data) { index = data; draw(); }).catch(function () {});
  input.addEventListener("input", function () { clearTimeout(timer); timer = setTimeout(draw, 120); });
  input.form.addEventListener("submit", function (e) { e.preventDefault(); draw(); });
})();
