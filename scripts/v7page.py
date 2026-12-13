#!/usr/bin/env python3
"""Wrap a v7 body fragment in a page's own <head> + the shared v7 nav and footer.

Usage: python3 scripts/v7page.py site/<page>.html <fragment.html>

Keeps from the existing page: everything in <head> (title, meta, gate script,
PostHog, fonts) except v6 stylesheets, the <body> tag (data-gate-page), and
everything after </main> (the live-prices script, track.js). Replaces the rest.
Idempotent: run it again with a new fragment to rebuild the page.
"""
import re, sys, json, os
page, frag_path = sys.argv[1], sys.argv[2]
# Premier apps live in ONE place: scripts/premier.json (see its "_how").
PREMIER = json.load(open(os.path.join(os.path.dirname(__file__), 'premier.json')))['apps']
FEATURED = next((a for a in PREMIER if a.get('featured')), PREMIER[0])
src = open(page).read()
frag = open(frag_path).read()

head_end = src.index('</head>')
head = src[:head_end]
head = re.sub(r'\s*<link rel="stylesheet" href="/v[67]/[^"]+">', '', head)
head += '\n<link rel="stylesheet" href="/v7/v7.css">\n'
body_tag = re.search(r'<body[^>]*>', src).group(0)
tail = src[src.index('</main>') + len('</main>'):]


def tryurl(a, medium, campaign=None):
    sep = '&amp;' if '?' in a['try'] else '?'
    return f"{a['try'].replace('&', '&amp;')}{sep}utm_source=site&amp;utm_medium={medium}&amp;utm_campaign={campaign or a['campaign']}{a.get('go', '')}"

def gold(line, n=2):
    """Set the last n words in gold (premier.json "gold_words", default 2)."""
    w = line.split()
    return ' '.join(w[:-n]) + ' <em>' + ' '.join(w[-n:]) + '</em>' if len(w) > n else f'<em>{line}</em>'

def postcard(a):
    return (f'<div class="pc"><div class="clip"><video src="{a["clip"]}" poster="{a["clip_poster"]}" autoplay muted loop playsinline preload="metadata" aria-label="{a["clip_alt"]}"></video><span class="tag">{a["clip_tag"]}</span></div>'
            f'<div class="phone"><video src="{a["loop"]}" poster="{a["loop_poster"]}" autoplay muted loop playsinline preload="metadata" aria-label="{a["loop_alt"]}"></video></div></div>'
            f'<p class="small pc-cap">{a["loop_cap"]}</p>')

def featured(a):
    """The home's featured premier app. Filled from scripts/premier.json."""
    beats = ''.join(f'<li>{b.replace("&#10022;", "<span>&#10022;</span>")}</li>' for b in a['beats'])
    return f'''<section class="trip-hero featured" aria-label="Featured app"><div class="wrap">
 <div class="c">
  <p class="eyebrow">Featured app</p>
  <p class="h2 wordmark">{a["name"]}</p>
  <h2 class="h1 fh">{gold(a["line"], a.get("gold_words", 2))}</h2>
  <p class="lede">{a["lede"]}</p>
  <div class="cta"><a class="go" href="{tryurl(a, "home")}" data-soft-tag data-cta="home-try" data-hero-cta>Try it free</a></div>
 </div>
 <div class="b">
  <ul class="beats">{beats}</ul>
  <p class="small sig">&ldquo;{a["founder"]}&rdquo; Michael, Henway&rsquo;s founder. <a class="more" href="{a["page"]}" data-cta="home-app-page">More about {a["name"]}</a></p>
 </div>
 <div class="p">{postcard(a)}</div>
</div></section>'''

def shelf():
    """Every premier app, one card each, for /apps."""
    out = []
    for a in PREMIER:
        out.append(f'''<li class="app-card"><div class="p">{postcard(a)}</div><div class="c">
  <p class="eyebrow">{a["name"]}</p>
  <h2 class="h2">{gold(a["line"], a.get("gold_words", 2))}</h2>
  <p class="lede">{a["lede"]}</p>
  <div class="cta"><a class="go" href="{tryurl(a, "apps")}" data-soft-tag data-cta="apps-try-{a["slug"]}" data-hero-cta>Try it free</a></div>
  <p class="small sig">&ldquo;{a["founder"]}&rdquo; Michael, Henway&rsquo;s founder. <a class="more" href="{a["page"]}">How it works</a></p>
 </div></li>''')
    return '<ul class="shelf-premier">' + ''.join(out) + '</ul>'

def closer(a):
    return (f'<p class="lede" style="margin-left:auto;margin-right:auto">Try {a["name"]}, or make your own app.</p>'
            f'<div class="cta" style="justify-content:center"><a class="go" href="{tryurl(a, "home", "close")}" data-soft-tag data-cta="home-close">Try {a["name"]}</a></div>'
            '<p class="small" style="margin-top:16px"><a class="more" style="border-color:#d9cfbb" href="/method" data-cta="home-close-make">Make your own</a></p>')

frag = frag.replace('<!--premier:closer-->', closer(FEATURED)).replace('<!--premier:featured-->', featured(FEATURED)).replace('<!--premier:shelf-->', shelf())

# which nav item is current
path = '/' + page.split('site/', 1)[-1].replace('index.html', '').replace('.html', '')
path = path.rstrip('/') or '/'
NAV = [('/apps', 'Apps', 'Apps'), ('/method', 'Make your own', 'Make one'), ('/studio', 'Custom builds', 'Custom builds'), ('/pricing', 'Pricing', 'Pricing')]
APP_PAGES = [a['page'] for a in PREMIER]
def links(short=False):
    out = []
    for href, long, small in NAV:
        label = small if short else long
        cur = path == href or (href != '/' and path.startswith(href + '/')) or (href == '/apps' and path in APP_PAGES)
        out.append(f'<a href="{href}"{" aria-current=page" if cur else ""}>{label}</a>')
    return ''.join(out)

nav = ('<header class="top"><div class="wrap"><a class="logo" href="/"><img src="/v6/img/logo-black.png" alt="Henway" width="120" height="30"></a>'
       f'<nav aria-label="Main">{links()}</nav>'
       '<a class="login" href="https://app.henwayai.com/login">Log in</a>'
       f'<a class="go" href="{tryurl(FEATURED, "nav")}" data-soft-tag data-cta="nav-try"><span class="lg">Try {FEATURED["name"]}</span><span class="sm">Try it free</span></a></div>'
       f'<nav class="mnav" aria-label="Main, small screens">{links(True)}</nav></header>')

foot = f'''<footer class="foot"><div class="wrap">
<div><img src="/v6/img/logo-black.png" alt="Henway" width="112" height="28"><p class="small" style="margin-top:10px">Use one. Make one. Or hand it over.</p></div>
<div><b>Product</b><a href="/apps">Apps</a><a href="{FEATURED["page"]}">{FEATURED["name"]}</a><a href="/method">Make your own</a><a href="/get-paid" data-gate="payments">Get paid</a><a href="https://app.henwayai.com/shelf" data-gate="copies">Browse the shelf</a><a href="/pricing">Pricing</a><a href="/trust">Trust</a></div>
<div><b>More</b><a href="/studio">Custom builds</a><a href="/dpa">DPA</a></div>
<div><b>Help</b><a href="/support">Support</a><a href="https://app.henwayai.com/privacy">Privacy</a><a href="https://app.henwayai.com/terms">Terms</a><a href="https://app.henwayai.com/terms#shelf" data-gate="copies">Seller terms</a><a href="https://app.henwayai.com/privacy/delete">Delete my data</a><a href="mailto:support@henwayai.com">Contact</a></div>
<div class="legal">&copy; 2026 Henway LLC. Patent-pending technology. Product names on this site are trademarks of their owners. Henway is not affiliated with any of them and earns nothing when it recommends one.</div>
</div></footer>'''

out = f'{head}</head>\n{body_tag}\n<main>{nav}\n{frag}\n{foot}</main>{tail}'
open(page, 'w').write(out)
print('built', page, path)
