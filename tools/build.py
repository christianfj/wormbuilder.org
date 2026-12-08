#!/usr/bin/env python3
"""Builds the static site into docs/ from content/wordpress/*.json (a snapshot of the old WordPress site) and src/.
   Usage: python3 tools/build.py [--no-media]    (media are downloaded from the old site once, if missing)"""
import json, re, html, os, sys, subprocess, shutil, datetime
from urllib.parse import urlparse, unquote, parse_qs, quote
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs"); SRC = os.path.join(ROOT, "src"); CONT = os.path.join(ROOT, "content", "wordpress")
SUNSET = "7 May 2027"
NO_MEDIA = "--no-media" in sys.argv
main = {p["id"]: p for p in json.load(open(os.path.join(CONT, "main_pages.json")))}
old = {p["id"]: p for p in json.load(open(os.path.join(CONT, "old_pages.json")))}
T = lambda s: html.unescape(re.sub(r"<[^>]+>", "", s)).strip()

# ---------------------------------------------------------------- what is kept
HAND = {"home": "/", "about": "/about/", "transgenebuilder": "/transgenebuilder/", "pirnai": "/piRNAi/", "patc": "/patc/"}
TITLES = {"home": "Wormbuilder", "about": "About", "transgenebuilder": "Transgene builder", "pirnai": "piRNAi", "patc": "PATC"}
CELL_IDS = [i for i, p in main.items() if p["parent"] == 0 and p["slug"] not in
            ("mosti", "sgb2022", "people", "people-old", "people_2023", "publications-2", "laboratory-of-synthetic-genome-biology", "contact-us", "research",
             "gene-builder-app", "patc", "d41d8-contact-us", "d41d8-news") and p["modified"] >= "2024-10-01"]
KEEP_MAIN = {1109: ("mosti", "MosTI: modular safe-harbor transgene insertion"), 1099: ("sgb2022", "SGB lab 2022 plasmid collection")}
for i in CELL_IDS: KEEP_MAIN[i] = (main[i]["slug"], T(main[i]["title"]["rendered"]))
RETIRED_TO_ABOUT = ["people", "people_2023", "people-old", "contact-us", "research", "publications-2", "laboratory-of-synthetic-genome-biology", "d41d8-contact-us"]
RETIRED_TO_HOME = ["d41d8-news", "new-lab-site", "spanish-worm-meeting-2022", "crispr"]
RETIRED_TO_TGB = ["gene-builder-app"]

# old site: slug paths from the hierarchy
def slugpath(i):
    p = old[i]; parts = [p["slug"]]
    while p["parent"] and p["parent"] in old: p = old[p["parent"]]; parts.append(p["slug"])
    return "/".join(reversed(parts))
OLD_HOME = 749
OLD_PAGES = [i for i in old if i not in (32, 749)]
OLD_SLUG2ID = {slugpath(i): i for i in OLD_PAGES}
OLD_SLUG2ID["fluorescent-mapping-strains"] = 182     # a link on the old home page that was already broken
def oldurl(i): return "/old/" if i == OLD_HOME else f"/old/{i}/"

# ---------------------------------------------------------------- link and media handling
media, unresolved = set(), set()
HOSTS = {"wormbuilder.org", "www.wormbuilder.org"}
def rewrite(url, where=""):
    u = html.unescape(url.strip())
    if not u or u.startswith(("#", "mailto:", "tel:", "javascript:", "data:")): return url
    pu = urlparse(u)
    if pu.netloc.lower() == "wormbuilder.dev": return "/patc/" if pu.path.lower().startswith("/patc") else url
    if pu.netloc and pu.netloc.lower() not in HOSTS: return url
    path, q = pu.path or "/", parse_qs(pu.query)
    if "/wp-content/" in path:
        media.add(path.split("?")[0]); return quote(unquote(path), safe="/%")
    if "attachment_id" in q: return None                          # attachment pages do not exist any more: unwrap the link
    if path.startswith("/old"):
        rest = path[4:].strip("/")
        if "page_id" in q:
            i = int(q["page_id"][0]); return oldurl(i) if i in old else (unresolved.add((where, u)) or "/old/")
        if rest == "": return "/old/"
        if rest in OLD_SLUG2ID: return oldurl(OLD_SLUG2ID[rest])
        unresolved.add((where, u)); return "/old/"
    seg = path.strip("/")
    if seg == "": return "/"
    hand = {"piRNAi": "/piRNAi/", "pirnai": "/piRNAi/", "transgenebuilder": "/transgenebuilder/", "patc": "/patc/", "mosti": "/mosti/", "sgb2022": "/sgb2022/"}
    if seg in hand: return hand[seg]
    if seg in RETIRED_TO_ABOUT: return "/about/" + ("#publications" if seg == "publications-2" else "")
    if seg in RETIRED_TO_HOME: return "/"
    if seg in RETIRED_TO_TGB: return "/transgenebuilder/"
    for i, (slug, _) in KEEP_MAIN.items():
        if seg == slug: return f"/{slug}/"
    if seg.startswith("piRNAiLib") or seg.startswith("piRNAi_"): unresolved.add((where, u)); return url
    unresolved.add((where, u)); return url

def clean(h, where=""):
    h = re.sub(r"(?is)<script\b.*?</script>|<style\b.*?</style>|<noscript\b.*?</noscript>", "", h)
    h = re.sub(r"""(?is)<a\b[^>]*\bhref=["'][^"']*attachment_id=[^"']*["'][^>]*>(.*?)</a>""", r"\1", h)
    h = re.sub(r"""\s(?:data-[a-z0-9_-]+|srcset|sizes)=("[^"]*"|'[^']*')""", "", h)
    def attr(m):
        new = rewrite(m.group(3), where)
        return f'{m.group(1)}{m.group(2)}="{new}"' if new is not None else m.group(0)
    h = re.sub(r"""(\s)(href|src)=["']([^"']*)["']""", attr, h)
    h = re.sub(r"\[/?su_[a-z_]+[^\]]*\]", "", h)          # left-over shortcodes of a plugin that is gone
    h = re.sub(r"(?s)<table", '<div class="tablewrap"><table', h); h = h.replace("</table>", "</table></div>")
    return h

# ---------------------------------------------------------------- page template
NAV = [("/", "Home"), ("/transgenebuilder/", "Transgene builder"), ("/piRNAi/", "piRNAi"), ("/patc/", "PATC"), ("/mosti/", "MosTI"),
       ("/promoters/", "Promoters"), ("/old/", "MosSCI legacy"), ("/about/", "About")]
BANNER = (f'The live apps will be switched off on <strong>{SUNSET}</strong>. All tools remain available as Docker images with permanent DOIs: see '
          '<a href="/about/#tools">About</a>. This website stays online.')
def page(path, title, body, narrow=False, description="", extra_head=""):
    cur = lambda href: ' aria-current="page"' if (path == href or (href != "/" and path.startswith(href))) else ""
    nav = "".join(f'<a href="{h}"{cur(h)}>{n}</a>' for h, n in NAV)
    t = html.escape(title + " – Wormbuilder" if title != "Wormbuilder" else "Wormbuilder")
    desc = html.escape(description or "Tools for C. elegans genome engineering from the Laboratory of Synthetic Genome Biology at KAUST.")
    s = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t}</title><meta name="description" content="{desc}"><link rel="stylesheet" href="/style.css">{extra_head}</head>
<body><header class="site"><div class="in"><a class="brand" href="/">Wormbuilder</a><nav>{nav}</nav></div></header>
<div class="banner"><div class="in">{BANNER}</div></div>
<main{' class="narrow"' if narrow else ''}>{body}</main>
<footer class="site">Wormbuilder, Laboratory of Synthetic Genome Biology, KAUST. Static archive, no cookies and no tracking.
 <a href="https://github.com/christianfj/wormbuilder.org">Source</a>. Built {datetime.date.today().isoformat()}.</footer></body></html>'''
    write(path, s)
WRITTEN = {}
def write(path, content):
    key = path.lower()
    if key in WRITTEN: raise SystemExit(f"Two pages for the same path (case-insensitively): {path} and {WRITTEN[key]}")
    WRITTEN[key] = path
    p = os.path.join(OUT, path.lstrip("/"));
    if path.endswith("/"): p = os.path.join(p, "index.html")
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w", encoding="utf-8").write(content)
def redirect(path, to, why=""):
    write(path, f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Moved</title><meta http-equiv="refresh" content="0; url={to}">'
                f'<link rel="canonical" href="https://www.wormbuilder.org{to}"></head><body><p>This page has moved: <a href="{to}">{to}</a>. {why}</p></body></html>')

shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
shutil.copy(os.path.join(SRC, "style.css"), os.path.join(OUT, "style.css"))
open(os.path.join(OUT, "CNAME"), "w").write(os.environ.get("SITE_HOST", "preview.wormbuilder.org") + "\n"); open(os.path.join(OUT, ".nojekyll"), "w").write("")

# ---------------------------------------------------------------- hand-written pages
pubs = clean(main[657]["content"]["rendered"], "publications")
pubs = re.sub(r"(?is)<h3[^>]*>\s*Publications\s*</h3>", "", pubs)
pubs = re.sub(r'(?is)<div class="wp-block-columns[^>]*>\s*<div class="wp-block-column[^>]*>\s*</div>\s*</div>', "", pubs)
pubs = open(os.path.join(SRC, "publications_new.html"), encoding="utf-8").read() + pubs          # 2023-2026 (from the Google Scholar profile, 2026-12-08)
pubs = re.sub(r'(<h3[^>]*>\s*2016\s*</h3>)', lambda m: m.group(1) + "\n" + open(os.path.join(SRC, "publications_2016_extra.html"), encoding="utf-8").read(), pubs, count=1)
for name, path in HAND.items():
    body = open(os.path.join(SRC, "pages", name + ".html"), encoding="utf-8").read().replace("{{PUBLICATIONS}}", pubs)
    page(path, TITLES[name], body, narrow=(name not in ("home", "about")))

# ---------------------------------------------------------------- MosTI, SGB plasmids, cell-specific promoters
for i, (slug, title) in KEEP_MAIN.items():
    body = f"<h1>{html.escape(title)}</h1>" + clean(main[i]["content"]["rendered"], slug)
    if i in CELL_IDS: body = '<p class="small"><a href="/promoters/">← Cell-specific promoters</a></p>' + body
    page(f"/{slug}/", title, body)
cells = sorted(((KEEP_MAIN[i][1], KEEP_MAIN[i][0]) for i in CELL_IDS), key=lambda x: x[0].lower())
page("/promoters/", "Cell-specific promoters",
     "<h1>Cell-specific promoters</h1><p>Short promoters, with their sequence, expression pattern, references and Addgene plasmids, for individual neurons and tissues of <em>C. elegans</em>. "
     "They are the promoters offered in the <a href=\"/transgenebuilder/\">transgene builder</a>.</p>"
     '<ul class="cols">' + "".join(f'<li><a href="/{s}/">{html.escape(t)}</a></li>' for t, s in cells) + "</ul>"
     '<p>Plasmids made in the laboratory: <a href="/sgb2022/">SGB lab 2022 plasmid collection</a>.</p>', narrow=True)

# ---------------------------------------------------------------- retired pages: short redirects
for s in RETIRED_TO_ABOUT: redirect(f"/{s}/", "/about/#publications" if s == "publications-2" else "/about/", "The people, research and contact pages are now part of the About page.")
for s in RETIRED_TO_HOME: redirect(f"/{s}/", "/", "This page is no longer part of the site.")
for s in RETIRED_TO_TGB: redirect(f"/{s}/", "/transgenebuilder/")
# (no forwarders from /PATC/ or /pirnai/: on a case-insensitive file system they would overwrite /patc/ and /piRNAi/)

# ---------------------------------------------------------------- the MosSCI legacy site
def children(pid): return sorted([i for i in OLD_PAGES if old[i]["parent"] == pid], key=lambda i: (old[i]["menu_order"], T(old[i]["title"]["rendered"]).lower()))
CUR = ' aria-current="page"'
def navtree(cur):
    def li(i):
        kids = children(i); a = f'<a href="{oldurl(i)}"{CUR if i == cur else ""}>{html.escape(T(old[i]["title"]["rendered"]))}</a>'
        return f"<li>{a}" + (("<ul>" + "".join(li(k) for k in kids) + "</ul>") if kids else "") + "</li>"
    top = [i for i in OLD_PAGES if old[i]["parent"] in (0, 32)]
    top = sorted(top, key=lambda i: (old[i]["menu_order"], T(old[i]["title"]["rendered"]).lower()))
    return f'<nav class="oldnav" aria-label="MosSCI legacy site"><p><strong><a href="/old/"{CUR if cur == OLD_HOME else ""}>MosSCI legacy site</a></strong></p><ul>' + "".join(li(i) for i in top) + "</ul></nav>"
page_ids_js = json.dumps({str(i): oldurl(i) for i in old if i != 32})
REDIR = ('<script>(function(){var m=location.search.match(/[?&]page_id=(\\d+)/);var map=' + page_ids_js +
         ';if(m&&map[m[1]]&&location.pathname.replace(/\\/$/,"")==="/old"){location.replace(map[m[1]]);}})();</script>')
LEGACY_NOTE = '<p class="small">Legacy site, kept as a reference for the Mos1-based methods (MosSCI, miniMos, MosDEL). It is not being updated. Newer: <a href="/mosti/">MosTI</a>.</p>'
OLD_REDIRECT = {1611: "/patc/"}          # the old PATC page only forwarded to wormbuilder.dev
for i in OLD_PAGES + [OLD_HOME]:
    if i in OLD_REDIRECT:
        redirect(oldurl(i), OLD_REDIRECT[i], "The PATC app is now described on the PATC page."); redirect(f"/old/{slugpath(i)}/", OLD_REDIRECT[i]); continue
    p = old[i]; title = T(p["title"]["rendered"]) or "MosSCI legacy site"
    content = p["content"]["rendered"]
    if i == 431: content = content[:content.find("<div data-test='contact-form'")] + '<p>Write to <a href="mailto:christianfj@gmail.com">christianfj@gmail.com</a>.</p>'
    body = f'<div class="oldwrap">{navtree(i)}<div>{LEGACY_NOTE}<h1>{html.escape(title)}</h1>{clean(content, f"old/{i}")}</div></div>'
    page(oldurl(i), "MosSCI legacy: " + title if i != OLD_HOME else "MosSCI legacy site", body, extra_head=REDIR if i == OLD_HOME else "")
    if i != OLD_HOME and slugpath(i) != str(i): redirect(f"/old/{slugpath(i)}/", oldurl(i))

# ---------------------------------------------------------------- 404 page and media
page("/404.html", "Page not found", '<h1>Page not found</h1><p>This page does not exist (any more). Try the <a href="/">home page</a>, the tools in the menu, or the <a href="/old/">MosSCI legacy site</a>.</p>', narrow=True)
missing = []
if not NO_MEDIA:
    for path in sorted(media):
        dest = os.path.join(OUT, unquote(path).lstrip("/")); os.makedirs(os.path.dirname(dest), exist_ok=True)
        cache = os.path.join(ROOT, "content", "media", unquote(path).lstrip("/"))
        if not os.path.exists(cache):
            os.makedirs(os.path.dirname(cache), exist_ok=True)
            r = subprocess.run(["curl", "-sSL", "-m", "120", "-f", "-o", cache, "https://wormbuilder.org" + quote(unquote(path), safe="/%")], capture_output=True)
            if r.returncode != 0: missing.append(path); 
            if r.returncode != 0 and os.path.exists(cache): os.remove(cache)
        if os.path.exists(cache): shutil.copy(cache, dest)
print(f"pages written; {len(media)} media files referenced, {len(missing)} could not be downloaded")
for m in missing: print("  MISSING", m)
print(f"{len(unresolved)} internal links that could not be mapped:")
for w, u in sorted(unresolved): print("  ", w, "->", u)
