#!/usr/bin/env python3
"""Checks that every internal link and image in docs/ points to a file that exists. Usage: python3 tools/check_links.py"""
import os, re, sys, html
from urllib.parse import urlparse, unquote
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs")
bad, n, pages, ext = [], 0, 0, set()
for d, _, fs in os.walk(ROOT):
    for f in fs:
        if not f.endswith(".html"): continue
        pages += 1; src = os.path.join(d, f); h = open(src, encoding="utf-8").read()
        m = re.search(r'http-equiv="refresh" content="0; url=([^"]+)"', h)          # a redirect stub must not point at itself or at another stub
        if m:
            tgt = os.path.join(ROOT, m.group(1).lstrip("/"), "index.html") if m.group(1).endswith("/") else os.path.join(ROOT, m.group(1).lstrip("/"))
            if os.path.abspath(tgt) == os.path.abspath(src): bad.append((os.path.relpath(src, ROOT), "redirects to itself"))
            elif os.path.exists(tgt) and 'http-equiv="refresh"' in open(tgt, encoding="utf-8").read(): bad.append((os.path.relpath(src, ROOT), "redirects to another redirect: " + m.group(1)))
        for u in re.findall(r"""(?:href|src)=["']([^"']+)["']""", h):
            u = html.unescape(u)
            if u.startswith(("#", "mailto:", "javascript:", "data:")): continue
            pu = urlparse(u)
            if pu.netloc:
                ext.add(pu.netloc); continue
            n += 1; path = unquote(pu.path)
            if not path: continue
            if not path.startswith("/"): path = "/" + os.path.relpath(os.path.join(d, path), ROOT)
            t = os.path.join(ROOT, path.lstrip("/"))
            if os.path.isdir(t): t = os.path.join(t, "index.html")
            if not os.path.exists(t): bad.append((os.path.relpath(src, ROOT), u))
print(f"{pages} pages, {n} internal links checked, {len(bad)} broken; external hosts: {len(ext)}")
for s, u in bad[:40]: print("  BROKEN", s, "->", u)
sys.exit(1 if bad else 0)
