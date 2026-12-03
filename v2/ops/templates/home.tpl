<section class="hero">
<div class="wrap hero__grid">
<div>
<span class="eyebrow">{{t.home.eyebrow}}</span>
<h1>{{h1}}</h1>
<p class="lead">{{t.home.lead}}</p>
<form class="search" action="{{search_href}}" method="get" role="search">
<label class="vh" for="q-home">{{t.home.search_label}}</label>
<input id="q-home" name="q" type="search" placeholder="{{t.home.search_ph}}" autocomplete="off" enterkeyhint="search">
<button class="btn" type="submit">{{t.cta.search}}</button>
</form>
<p class="cluster mt"><a class="btn btn--accent" href="{{all_href}}">{{t.cta.browse}}</a><a class="btn btn--ghost" href="{{wa_hello}}" rel="noopener">{{t.cta.whatsapp}}</a></p>
</div>
<div class="hero__stack" aria-label="{{t.home.featured}}">{{hero_labels}}</div>
</div>
</section>
<section class="section--tight"><div class="wrap">
<span class="eyebrow">{{t.legend.eyebrow}}</span>
<h2>{{t.legend.title}}</h2>
<p class="lead">{{t.legend.intro}}</p>
<ul class="legend">{{legend}}</ul>
</div></section>
{{sheet}}
<section class="section"><div class="wrap">
<h2>{{t.home.featured}}</h2>
<div class="grid grid--cards">{{featured}}</div>
<p class="mt"><a class="btn btn--ghost" href="{{prices_href}}">{{t.cta.all_prices}}</a></p>
</div></section>
<section class="section--tight"><div class="wrap">
<h2>{{t.home.categories}}</h2>
<ul class="cats">{{cats}}</ul>
</div></section>
<section class="section"><div class="wrap">
<span class="eyebrow">{{t.home.story_eyebrow}}</span>
<h2>{{t.home.story_title}}</h2>
<ol class="story" tabindex="0" aria-label="{{t.home.story_title}}">{{story}}</ol>
<p class="muted"><small>{{t.story.note}}</small></p>
</div></section>
<section class="section--tight"><div class="wrap">
<h2>{{t.home.guides}}</h2>
<ul class="results">{{guides}}</ul>
<p class="mt"><a class="btn btn--ghost" href="{{guides_href}}">{{t.home.guides_more}}</a></p>
</div></section>
{{faq}}
<section class="section--tight"><div class="wrap">{{trust}}</div></section>
