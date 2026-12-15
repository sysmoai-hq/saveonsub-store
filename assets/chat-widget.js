/* SaveOnSub website chat (AI assistant). Published only when ops/CHAT-WIDGET.json
 * is enabled; chat_widget.py injects the tag with data-api and data-wa.
 * Replies are rendered as text, never as HTML. No key, cookie or price lives here. */
(function () {
  'use strict';

  var MAX = 1000, TIMEOUT = 30000, SID = 'sos_chat_session', KEEP = 'sos_chat_keep';

  /* ---- pure helpers (tested in tests/test_chat_widget.py) ---- */
  // Only this store's pages and this store's WhatsApp number may become links.
  function safeUrl(raw, wa) {
    var u;
    try { u = new URL(String(raw), 'https://saveonsub.com'); } catch (e) { return ''; }
    if (u.protocol !== 'https:' || u.username || u.password || u.port) return '';
    if (u.hostname === 'saveonsub.com') return u.href;
    if (u.hostname === 'wa.me' && u.pathname === '/' + wa) return u.href;
    return '';
  }
  // A login code or password typed by mistake must not leave the browser.
  function looksSecret(t) {
    return /(?:\b(?:otp|pin|password|passwd|pass)\b|ওটিপি|পিন|পাসওয়ার্ড|পাসওয়ার্ড)[^\n]{0,20}?[\s:=\-]\S*[0-9০-৯]{3,}/i.test(t) ||
      /[0-9০-৯]{4,8}[^\n]{0,12}(?:\b(?:otp|pin)\b|ওটিপি|পিন)/i.test(t);
  }
  function parts(text, wa) {
    var out = [], last = 0;
    String(text).replace(/https:\/\/[^\s<>"')\]]+/g, function (m, at) {
      var url = m.replace(/[.,;:!?।]+$/, ''), href = safeUrl(url, wa);
      if (!href) return m;
      if (at > last) out.push({ t: text.slice(last, at) });
      out.push({ t: url, href: href }); last = at + url.length;
      return m;
    });
    if (last < text.length) out.push({ t: text.slice(last) });
    return out;
  }
  if (typeof module === 'object' && module.exports) {
    module.exports = { safeUrl: safeUrl, looksSecret: looksSecret, parts: parts };
    return;
  }

  var me = document.currentScript, api = me && me.dataset.api, wa = me && me.dataset.wa;
  if (!api || !wa || !window.fetch || !window.AbortController || !window.crypto || !crypto.getRandomValues) return;

  var bn = (document.documentElement.lang || '').indexOf('bn') === 0;
  var T = bn ? {
    open: 'প্রশ্ন করুন', title: 'সাশ্রয় · AI সহকারী', close: 'বন্ধ করুন', label: 'আপনার প্রশ্ন', ph: 'ChatGPT Plus-এর দাম?',
    send: 'পাঠান', wait: 'উত্তর লেখা হচ্ছে…', human: 'মানুষের সাথে কথা বলুন (WhatsApp)',
    hi: 'হ্যালো! আমি সাশ্রয়, SaveOnSub-এর AI সহকারী (মানুষ নই)। কোন সাবস্ক্রিপশন ভাবছেন, বা কী কাজে লাগবে?',
    note: 'AI ভুল করতে পারে। টিমের লিখিত নিশ্চিতকরণ ছাড়া পেমেন্ট করবেন না। পাসওয়ার্ড, OTP বা PIN লিখবেন না।',
    keep: 'পরের বারের জন্য আমার প্রয়োজন মনে রাখুন', del: 'চ্যাট মুছুন', gone: 'চ্যাট মুছে ফেলা হয়েছে।',
    delFail: 'এখন মোছা গেল না। আবার চেষ্টা করুন, বা WhatsApp-এ জানান।',
    secret: 'মেসেজটি পাঠানো হয়নি। এতে পাসওয়ার্ড, OTP বা PIN আছে মনে হচ্ছে। সেটা বাদ দিয়ে লিখুন।',
    fail: 'এখন উত্তর আনা যাচ্ছে না।', busy: 'অল্প সময়ে অনেক মেসেজ হয়ে গেছে। একটু পরে লিখুন, বা WhatsApp-এ টিমকে লিখুন।', retry: 'আবার চেষ্টা করুন'
  } : {
    open: 'Ask a question', title: 'Shasroy · AI assistant', close: 'Close chat', label: 'Your question', ph: 'ChatGPT Plus price?',
    send: 'Send', wait: 'Writing a reply…', human: 'Talk to a person (WhatsApp)',
    hi: "Hello! I'm Shasroy, SaveOnSub's AI assistant, not a person. Which subscription are you considering, or what do you need it for?",
    note: "AI can make mistakes. Don't pay before our team confirms in writing. Never type a password, OTP or PIN.",
    keep: 'Remember my needs for next time', del: 'Delete chat', gone: 'Chat deleted.',
    delFail: "Couldn't delete it just now. Try again, or tell us on WhatsApp.",
    secret: 'Message not sent. It seems to contain a password, OTP or PIN. Please remove that and try again.',
    fail: "Couldn't get a reply just now.", busy: 'That was a lot of messages in a short time. Wait a little, or message our team on WhatsApp.', retry: 'Try again'
  };

  var CSS = '.fab-chat{right:18px;bottom:76px;background:var(--bg3);color:var(--ink);border:1px solid var(--green)}' +
    '.schat{position:fixed;z-index:10000;right:18px;bottom:18px;width:380px;max-width:calc(100vw - 36px);height:min(600px,calc(100dvh - 100px));display:flex;flex-direction:column;background:var(--bg2);color:var(--ink);border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow-lg);overflow:hidden}' +
    '.schat[hidden]{display:none}.schat-h{display:flex;align-items:center;justify-content:space-between;padding:6px 6px 6px 16px;border-bottom:1px solid var(--line);font-weight:800}.schat-h span{flex:1}.schat a.schat-w{display:inline-flex;align-items:center;min-height:44px;padding:0 10px;color:var(--green2);font-size:14px}' +
    '.schat button{font:inherit;cursor:pointer;min-height:44px;border:0;border-radius:10px;background:none;color:inherit}.schat-x{width:44px;font-size:22px!important}' +
    '.schat-log{flex:1;overflow-y:auto;overscroll-behavior:contain;padding:14px 16px;display:flex;flex-direction:column;gap:10px;font-size:15px;line-height:1.55}' +
    '.schat-m{max-width:88%;padding:9px 13px;border-radius:14px;white-space:pre-wrap;overflow-wrap:anywhere;background:var(--card);align-self:flex-start}' +
    '.schat-m.me{align-self:flex-end;background:var(--sos-teal);color:#fff}.schat-m a{color:var(--green2);text-decoration:underline}' +
    '.schat-a{align-self:flex-start;display:inline-flex;align-items:center;min-height:44px;padding:8px 14px;border:1px solid var(--green);border-radius:10px;color:var(--ink);font-weight:700;text-decoration:none}' +
    '.schat-note{margin:0;font-size:12.5px;line-height:1.5;color:var(--muted)}.schat form{display:flex;gap:8px;padding:10px 12px 4px;border-top:1px solid var(--line)}' +
    '.schat textarea{flex:1;min-width:0;height:46px;max-height:120px;resize:none;padding:11px 12px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:var(--ink);font:inherit;font-size:16px;line-height:1.4}' +
    '.schat form button{padding:0 16px;background:var(--green);color:#04231a;font-weight:800}.schat form button:disabled{opacity:.55;cursor:default}' +
    '.schat-f{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:0 12px;padding:0 12px calc(4px + env(safe-area-inset-bottom));font-size:12.5px;color:var(--muted)}' +
    '.schat-f label{margin:0;font:inherit;display:flex;align-items:center;gap:8px;min-height:44px}.schat-f input{width:18px;height:18px}' +
    '.schat :focus-visible{outline:2px solid var(--green2);outline-offset:2px}' +
    '@media(max-width:760px){.fab-chat{right:12px;bottom:calc(72px + env(safe-area-inset-bottom))}.schat{right:0;left:0;bottom:0;width:auto;max-width:none;height:min(82dvh,640px);border-radius:16px 16px 0 0}}' +
    '@media print{.schat{display:none}}';

  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text) n.textContent = text; return n; }
  function uuid() {
    var b = crypto.getRandomValues(new Uint8Array(16)); b[6] = b[6] & 15 | 64; b[8] = b[8] & 63 | 128;
    return Array.prototype.map.call(b, function (x, i) { return ([4, 6, 8, 10].indexOf(i) >= 0 ? '-' : '') + (x + 256).toString(16).slice(1); }).join('');
  }
  function store(kind, key, val) { // storage can be blocked; the chat still works for this page
    try {
      var s = window[kind];
      if (val === undefined) return s.getItem(key);
      if (val === null) s.removeItem(key); else s.setItem(key, val);
    } catch (e) { /* blocked */ }
    return null;
  }
  function track(name) { try { if (window.sosTrack) window.sosTrack(name); } catch (e) { /* measurement is optional */ } } // event name only, never the words

  var keep = store('localStorage', KEEP) === '1';
  var sid = store(keep ? 'localStorage' : 'sessionStorage', SID) || uuid();
  function saveSid() {
    store('localStorage', SID, keep ? sid : null); store('localStorage', KEEP, keep ? '1' : null);
    store('sessionStorage', SID, keep ? null : sid);
  }

  /* ---- the only place that knows the engine's API ---- */
  function call(path, body) {
    var ctl = new AbortController(), timer = setTimeout(function () { ctl.abort(); }, TIMEOUT);
    body.business_id = 'saveonsub'; body.session_id = sid;
    return fetch(api + '/web/v1/' + path, {
      method: 'POST', mode: 'cors', credentials: 'omit', referrerPolicy: 'no-referrer', signal: ctl.signal,
      headers: { 'content-type': 'application/json' }, body: JSON.stringify(body)
    }).then(function (r) {
      if (!r.ok) { var e = new Error('http'); e.status = r.status; throw e; }
      return r.json();
    }).finally(function () { clearTimeout(timer); });
  }

  var fab = el('button', 'fab fab-chat'), panel, log, box, sendBtn, busy = false;
  fab.type = 'button'; fab.setAttribute('aria-label', T.open + ' (AI)'); fab.setAttribute('aria-expanded', 'false');
  var ico = el('span', '', '💡'); ico.setAttribute('aria-hidden', 'true');
  fab.appendChild(ico); fab.appendChild(el('span', 'fab-t', ' ' + T.open));

  function add(node) { log.appendChild(node); log.scrollTop = log.scrollHeight; return node; }
  function say(text, mine) {
    var m = el('div', 'schat-m' + (mine ? ' me' : ''));
    if (mine) m.textContent = text;
    else parts(text, wa).forEach(function (p) {
      if (!p.href) { m.appendChild(document.createTextNode(p.t)); return; }
      var a = el('a', '', p.t); a.href = p.href; a.rel = 'noopener'; m.appendChild(a);
    });
    return add(m);
  }
  function link(href, label) { var a = el('a', 'schat-a', label); a.href = href; a.target = '_blank'; a.rel = 'noopener'; return add(a); }
  function human() { return link('https://wa.me/' + wa, T.human); }

  function ask(text, id) {
    busy = true; sendBtn.disabled = true;
    var wait = say(T.wait);
    call('chat', { message_id: id, text: text, lang: bn ? 'bn' : 'en', page: location.pathname, consent: keep }).then(function (d) {
      if (!d || typeof d.reply !== 'string' || !d.reply.trim()) throw new Error('empty');
      wait.remove(); say(d.reply);
      var shown = false;
      (Array.isArray(d.actions) ? d.actions : []).slice(0, 3).forEach(function (a) {
        var href = a && safeUrl(a.url, wa);
        if (href && a.label) { link(href, String(a.label).slice(0, 60)); if (href.indexOf('https://wa.me/') === 0) shown = true; }
      });
      if (d.handover && !shown) human();
      if (d.handover) track('chat_handover');
    }).catch(function (e) {
      wait.remove(); say(e.status === 429 ? T.busy : T.fail);
      if (e.status !== 429) {
        var r = add(el('button', 'schat-a', T.retry)); r.type = 'button';
        r.onclick = function () { if (busy) return; r.remove(); ask(text, id); };
      }
      human(); track('chat_error');
    }).then(function () { busy = false; sendBtn.disabled = false; });
  }
  function submit() {
    var text = box.value.trim();
    if (!text || busy) return;
    if (looksSecret(text)) { say(T.secret); return; }
    saveSid(); box.value = ''; say(text, true); track('chat_message'); ask(text, uuid());
  }
  function forget() {
    if (busy) return;
    busy = true;
    call('forget', {}).then(function (d) {
      if (!d || d.ok !== true) throw new Error('forget');
      sid = uuid(); saveSid(); log.textContent = ''; intro(); say(T.gone);
    }).catch(function () { say(T.delFail); human(); }).then(function () { busy = false; });
  }
  function intro() { say(T.hi); add(el('p', 'schat-note', T.note)); }

  function build() {
    panel = el('div', 'schat'); panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-label', T.title); panel.hidden = true;
    var per = el('a', 'schat-w', 'WhatsApp');
    per.href = 'https://wa.me/' + wa; per.target = '_blank'; per.rel = 'noopener'; per.setAttribute('aria-label', T.human);
    var head = el('div', 'schat-h'), x = el('button', 'schat-x', '×'); x.type = 'button'; x.setAttribute('aria-label', T.close); x.onclick = function () { show(false); };
    head.appendChild(el('span', '', T.title)); head.appendChild(per); head.appendChild(x);
    log = el('div', 'schat-log'); log.setAttribute('role', 'log'); log.setAttribute('aria-live', 'polite'); log.tabIndex = 0;
    var form = el('form'); box = el('textarea'); box.rows = 1; box.maxLength = MAX; box.placeholder = T.ph; box.setAttribute('aria-label', T.label);
    sendBtn = el('button', '', T.send); sendBtn.type = 'submit';
    form.appendChild(box); form.appendChild(sendBtn);
    form.onsubmit = function (e) { e.preventDefault(); submit(); };
    box.onkeydown = function (e) { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); submit(); } };
    var foot = el('div', 'schat-f'), lab = el('label'), chk = el('input'), del = el('button', '', T.del);
    chk.type = 'checkbox'; chk.checked = keep; chk.onchange = function () { keep = chk.checked; saveSid(); };
    lab.appendChild(chk); lab.appendChild(document.createTextNode(T.keep));
    del.type = 'button'; del.onclick = forget;
    foot.appendChild(lab); foot.appendChild(del);
    [head, log, form, foot].forEach(function (n) { panel.appendChild(n); });
    panel.onkeydown = function (e) { if (e.key === 'Escape') show(false); };
    document.body.appendChild(panel); intro();
  }
  function show(on) {
    if (on && !panel) build();
    panel.hidden = !on; fab.setAttribute('aria-expanded', String(on));
    if (on) { box.focus(); track('chat_open'); } else fab.focus();
  }
  fab.onclick = function () { show(true); };

  var css = el('style'); css.textContent = CSS; document.head.appendChild(css);
  document.body.appendChild(fab); // before DOMContentLoaded, so app.js hides it on scroll like the other round buttons
})();
