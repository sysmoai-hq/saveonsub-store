<!doctype html>
<html lang="{{lang}}" dir="{{dir}}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{title}}</title>
<meta name="description" content="{{description}}">
<meta name="robots" content="noindex,nofollow">
<link rel="canonical" href="{{canonical}}">
<meta name="v2-template" content="{{template}}">
<meta name="v2-live-hreflang" content="{{hreflang}}">
<meta name="theme-color" content="#082034">
{{preload}}
<style>{{css}}</style>
<link rel="icon" href="{{asset}}brand/favicon-32.png" sizes="32x32">
{{jsonld}}
</head>
<body>
<a class="skip" href="#main">{{t.nav.skip}}</a>
<p class="preview-flag">{{t.preview.flag}}</p>
<header class="hdr">
<div class="wrap hdr__in">
<a class="logo" href="{{home}}" aria-label="SaveOnSub: {{t.nav.home}}"><picture><source srcset="{{asset}}brand/wordmark-reverse-600w.png" media="(prefers-color-scheme: dark)"><img src="{{asset}}brand/wordmark-full-color-600w.png" width="600" height="200" alt="SaveOnSub.com" data-brand-lock="2026-08-19-approved" fetchpriority="high"></picture></a>
<nav class="nav" aria-label="{{t.nav.main}}"><ul>{{nav}}</ul></nav>
<a class="hdr__lang" href="{{switch_href}}" lang="{{switch_lang}}" hreflang="{{switch_lang}}" aria-label="{{t.nav.language}}: {{switch_name}}">{{switch_name}}</a>
<a class="btn btn--accent hdr__wa" href="{{wa_hello}}" rel="noopener">{{icon_chat}}{{t.cta.whatsapp}}</a>
<details class="menu"><summary class="menu-btn">{{icon_menu}}<span>{{t.nav.menu}}</span></summary>
<div class="drawer"><nav class="wrap" aria-label="{{t.nav.menu}}"><ul>{{drawer}}</ul></nav></div></details>
</div>
</header>
<main id="main">
{{main}}
</main>
<footer class="ftr">
<div class="wrap">
<div class="ftr__grid">
<div><h2>{{t.footer.store}}</h2><ul>{{footer_store}}</ul></div>
<div><h2>{{t.nav.categories}}</h2><ul>{{footer_cats}}</ul></div>
<div><h2>{{t.footer.help}}</h2><ul>{{footer_help}}</ul></div>
<div><h2>{{t.footer.policies}}</h2><ul>{{footer_policies}}</ul></div>
</div>
<p class="ftr__note"><b>{{t.footer.calm}}</b><br>{{t.footer.note}}</p>
</div>
</footer>
<div class="actionbar"><a class="btn btn--ghost" href="{{search_href}}">{{icon_search}}{{t.nav.search}}</a><a class="btn btn--accent" href="{{wa_page}}" rel="noopener">{{icon_chat}}{{wa_page_label}}</a></div>
<script src="{{asset}}v2.js" defer></script>
</body>
</html>
