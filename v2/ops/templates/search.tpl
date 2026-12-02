<div class="wrap section--tight">
<h1>{{t.search.title}}</h1>
<form class="search" action="{{search_href}}" method="get" role="search">
<label class="vh" for="q">{{t.search.label}}</label>
<input id="q" name="q" type="search" placeholder="{{t.search.ph}}" autocomplete="off" enterkeyhint="search">
<button class="btn" type="submit">{{t.cta.search}}</button>
</form>
<p class="muted">{{t.search.hint}}</p>
<p id="search-status" role="status" aria-live="polite" data-none="{{t.search.none}}" data-count="{{t.search.count}}"></p>
<ul class="results" id="search-results" data-index="{{index_href}}" data-types="{{types}}"></ul>
<noscript><p>{{t.search.nojs}} <a href="{{all_href}}">{{t.cta.browse}}</a></p></noscript>
</div>
