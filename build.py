#!/usr/bin/env python3
"""Build the Sitrio website from src/ into static HTML.

Usage:
  python3 build.py                      # production build into the repo root
  python3 build.py --out DIR --draft --preview
      --draft    adds the DRAFT banner and highlights items that need a check
      --preview  links end in /index.html so the pages work on any static server

Adding a language: add it to src/languages.json (with a short label for the switch), add src/ui/<code>.json and the five
pages in src/content/<code>/ (home, premium, privacy, terms, help). Each page file is hero HTML, then <!--hero-end-->, then the page body. The language menu, links,
hreflang tags and sitemap pick it up automatically.
"""
import argparse, html, json, os, posixpath, re, shutil, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
SITE = "https://sitrio.app"
PAGES = ["", "premium", "privacy", "terms", "help"]   # "" is the home page
NAV = [("features", "nav_features"), ("premium", "nav_premium"), ("privacy", "nav_privacy"), ("terms", "nav_terms"), ("help", "nav_help")]

def load_json(*parts):
    with open(os.path.join(SRC, *parts), encoding="utf-8") as f:
        return json.load(f)


def page_dir(lang, page):
    """Directory of a page inside the output folder, '' for the site root."""
    parts = [p for p in (lang["prefix"], page) if p]
    return "/".join(parts)


def href(from_dir, to_dir, preview):
    rel = posixpath.relpath(to_dir or ".", from_dir or ".")
    if rel == ".":
        return "index.html" if preview else "./"
    return rel + ("/index.html" if preview else "/")


def split_fragment(text):
    m = re.match(r"\s*<!--title:(.*?)\|desc:(.*?)-->\s*", text, re.S)
    if not m:
        sys.exit("fragment is missing its <!--title:...|desc:...--> header")
    return m.group(1).strip(), m.group(2).strip(), text[m.end():]


def render(lang, langs, ui, page, body_html, title, desc, preview, draft):
    here = page_dir(lang, page)
    css = posixpath.relpath("assets/style.css", here or ".")
    asset = lambda n: posixpath.relpath("assets/" + n, here or ".")
    links = {name: href(here, page_dir(lang, p), preview) for p, name in
             [("", "home"), ("premium", "premium"), ("privacy", "privacy"), ("terms", "terms"), ("help", "help")]}
    links["features"] = links["home"] + "#features"
    for k, v in links.items():
        body_html = body_html.replace("{" + k + "}", v)
    if re.search(r"\{[a-z]+\}", body_html):
        sys.exit("unresolved placeholder in %s/%s" % (lang["code"], page or "home"))
    if "<!--hero-end-->" in body_html:
        hero_html, main_html = body_html.split("<!--hero-end-->", 1)
    else:
        hero_html, main_html = body_html, ""

    nav = "".join(
        '<a href="%s"%s>%s%s</a>' % (links[k], ' aria-current="page"' if k == page else "",
                                     '<span class="dot" aria-hidden="true"></span>' if k == "premium" else "", html.escape(ui[key]))
        for k, key in NAV)

    switch, alts = [], []
    for other in langs:
        target = page_dir(other, page)
        cur = ' aria-current="true"' if other["code"] == lang["code"] else ""
        switch.append('<a href="%s" lang="%s" hreflang="%s"%s>%s</a>' % (
            href(here, target, preview), other["code"], other["code"], cur, html.escape(other["short"])))
        alts.append('<link rel="alternate" hreflang="%s" href="%s">' % (other["code"], SITE + "/" + (target + "/" if target else "")))
    alts.append('<link rel="alternate" hreflang="x-default" href="%s">' % (SITE + "/" + (page + "/" if page else "")))
    canonical = SITE + "/" + (here + "/" if here else "")

    full_title = ("%s · %s" % (ui["site"], title)) if not page else ("%s · %s" % (title, ui["site"]))
    banner = '<div class="draft-banner" role="note">%s</div>' % html.escape(ui["draft_banner"]) if draft else ""
    foot_links = "".join('<a href="%s">%s</a>' % (links[k], html.escape(ui[key])) for k, key in NAV[1:])
    return f"""<!DOCTYPE html>
<html lang="{lang['code']}" dir="{lang['dir']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(full_title)}</title>
<meta name="description" content="{html.escape(desc, quote=True)}">
<meta name="color-scheme" content="light">
<meta name="theme-color" content="#155B55">
<link rel="canonical" href="{canonical}">
{chr(10).join(alts)}
<link rel="icon" type="image/png" href="{asset('favicon.png')}">
<link rel="apple-touch-icon" href="{asset('apple-touch-icon.png')}">
<link rel="stylesheet" href="{css}">
</head>
<body>
<a class="skip" href="#main">{html.escape(ui['skip'])}</a>
{banner}
<div class="band">
<header class="wrap top">
<a class="brand" href="{links['home']}"><img src="{asset('logo-brand.png')}" width="40" height="40" alt=""><span>{html.escape(ui['site'])}</span></a>
<nav class="nav" aria-label="{html.escape(ui['nav_label'])}">{nav}</nav>
<div class="lang" role="group" aria-label="{html.escape(ui['language'])}">{''.join(switch)}</div>
</header>
<div class="wrap">
{hero_html}
</div>
</div>
<main id="main">
{main_html}
</main>
<footer class="foot"><div class="wrap">
<div class="in">
<span><a class="fbrand" href="{links['home']}"><b>{html.escape(ui['site'])}</b></a> · {html.escape(ui['tagline'])} · {html.escape(ui['footer_made'])}</span>
<nav aria-label="{html.escape(ui['footer_nav'])}">{foot_links}<a href="mailto:support@sitrio.app">support@sitrio.app</a></nav>
<p class="disc">{html.escape(ui['footer_disclaimer'])}</p>
</div></div></footer>
<button type="button" class="totop" id="totop" aria-label="{html.escape(ui['to_top'])}" title="{html.escape(ui['to_top'])}" hidden>
<svg viewBox="0 0 48 48" aria-hidden="true"><circle class="trk" cx="24" cy="24" r="21"/><circle class="bar" cx="24" cy="24" r="21"/><path class="arr" d="M24 31V17M17 23.5l7-7 7 7"/></svg>
</button>
<script>
(function(){{var b=document.getElementById('totop');if(!b)return;var bar=b.querySelector('.bar'),C=2*Math.PI*21,tick=false;
bar.style.strokeDasharray=C;
function upd(){{tick=false;var y=window.pageYOffset||document.documentElement.scrollTop,h=document.documentElement.scrollHeight-window.innerHeight,p=h>0?Math.min(1,Math.max(0,y/h)):0;
bar.style.strokeDashoffset=C*(1-p);var show=y>240;if(show){{b.hidden=false;requestAnimationFrame(function(){{b.classList.add('on')}})}}else{{b.classList.remove('on')}}}}
function req(){{if(!tick){{tick=true;requestAnimationFrame(upd)}}}}
b.addEventListener('transitionend',function(){{if(!b.classList.contains('on'))b.hidden=true}});
b.addEventListener('click',function(){{var r=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;window.scrollTo({{top:0,behavior:r?'auto':'smooth'}})}});
window.addEventListener('scroll',req,{{passive:true}});window.addEventListener('resize',req);upd();}})();
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=ROOT)
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--preview", action="store_true")
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    langs = load_json("languages.json")

    os.makedirs(os.path.join(out, "assets"), exist_ok=True)
    shutil.copyfile(os.path.join(SRC, "style.css"), os.path.join(out, "assets", "style.css"))
    for name in ("logo-brand.png", "favicon.png", "apple-touch-icon.png"):
        shutil.copyfile(os.path.join(SRC, "assets", name), os.path.join(out, "assets", name))

    urls = []
    for lang in langs:
        ui = load_json("ui", lang["code"] + ".json")
        for page in PAGES:
            name = page or "home"
            with open(os.path.join(SRC, "content", lang["code"], name + ".html"), encoding="utf-8") as f:
                title, desc, body = split_fragment(f.read())
            d = page_dir(lang, page)
            target = os.path.join(out, d, "index.html")
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "w", encoding="utf-8") as f:
                f.write(render(lang, langs, ui, page, body, title, desc, a.preview, a.draft))
            urls.append(SITE + "/" + (d + "/" if d else ""))

    if not a.preview:
        en = langs[0]
        ui = load_json("ui", en["code"] + ".json")
        nf = render(en, langs, ui, "", '<div class="hero"><h1>%s</h1><p class="sub">%s</p></div>' % (html.escape(ui["not_found_title"]), html.escape(ui["not_found_text"])),
                    ui["not_found_title"], ui["not_found_text"], False, False)
        nf = nf.replace('href="assets/style.css"', 'href="/assets/style.css"')
        nf = re.sub(r'(?:src|href)="(?!https?:|mailto:|data:|/)(assets/[^"]*)"', lambda m: m.group(0).replace('="assets/', '="/assets/'), nf)
        nf = re.sub(r'href="(?!https?:|mailto:|data:|/)([^"#]*)"', lambda m: 'href="/' + m.group(1).lstrip("./") + '"' if m.group(1) not in ("index.html", "./") else m.group(0), nf)
        nf = re.sub(r'<link rel="(canonical|alternate)"[^>]*>\n?', "", nf)
        nf = nf.replace("<head>", '<head>\n<meta name="robots" content="noindex">', 1)
        nf = re.sub(r'href="(index\.html|\./)"', 'href="/"', nf).replace('href="./#', 'href="/#')
        with open(os.path.join(out, "404.html"), "w", encoding="utf-8") as f:
            f.write(nf)
        with open(os.path.join(out, "CNAME"), "w") as f:
            f.write("sitrio.app\n")
        open(os.path.join(out, ".nojekyll"), "w").close()
        with open(os.path.join(out, "robots.txt"), "w") as f:
            f.write("User-agent: *\nAllow: /\nSitemap: %s/sitemap.xml\n" % SITE)
        with open(os.path.join(out, "sitemap.xml"), "w") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                    + "".join("<url><loc>%s</loc></url>\n" % u for u in urls) + "</urlset>\n")
    print("built %d pages into %s" % (len(urls), out))


if __name__ == "__main__":
    main()
