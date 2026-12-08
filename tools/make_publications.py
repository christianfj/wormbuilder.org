#!/usr/bin/env python3
"""One-time helper (2026-12-08): writes src/publications_new.html and src/publications_2016_extra.html from Crossref, for the papers on the
owner's Google Scholar profile that the old publication list did not have. Run again only if the list is to be extended."""
import json, re, html, subprocess, sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def crossref(doi):
    r = subprocess.run(["curl", "-sS", "-m", "40", "https://api.crossref.org/works/" + doi], capture_output=True, text=True)
    return json.loads(r.stdout)["message"]
def initials(given): return "".join(w[0] for w in re.split(r"[\s\-\.]+", given) if w)
def authors(m):
    t = ", ".join(f"{a.get('family','')} {initials(a.get('given',''))}".strip() for a in m["author"])
    return t.replace("Froekjaer-Jensen C", "Frøkjær-Jensen C").replace("Mouridi SE", "El Mouridi S")
def title(m):
    if m["DOI"] == "10.1534/g3.116.034165": return "Analysis of a <em>lin-42</em>/<em>period</em> Null Allele Implicates All Three Isoforms in Regulation of <em>Caenorhabditis elegans</em> Molting and Developmental Timing"
    return re.sub(r"\s+", " ", re.sub(r"<(/?)i>", r"<\1em>", re.sub(r"</?(?!i>)[a-z]+[^>]*>", "", m["title"][0], flags=re.I))).strip().rstrip(".")
def entry(doi, venue=None, year=None, tag=""):
    m = crossref(doi); y = year or m["issued"]["date-parts"][0][0]
    v = venue or ("G3 (Bethesda)" if "g3." in doi else m["container-title"][0])
    return (y, f'<p class="wp-block-paragraph">{title(m)}. {authors(m)}. <strong><em>{html.escape(v)}</em></strong>. ({y}){tag} '
               f'<a href="https://doi.org/{doi}">Link</a>.</p>')
NEW = [("10.1093/nar/gkag1240", "Nucleic Acids Research", 2026, ""),
       ("10.1101/2025.11.13.687974", None, None, None),                  # preprint of the paper above: skipped
       ("10.64898/2026.09.12.26362874", "medRxiv", 2026, " Preprint."),
       ("10.64898/2026.08.08.743475", "bioRxiv", 2026, " Preprint."),
       ("10.1016/j.cub.2026.02.040", "Current Biology", 2026, ""),
       ("10.1126/sciadv.ado4170", "Science Advances", 2025, ""),
       ("10.1101/2024.05.03.592330", "bioRxiv", 2024, " Preprint."),
       ("10.17912/micropub.biology.001150", "microPublication Biology", 2024, ""),
       ("10.17912/micropub.biology.000843", "microPublication Biology", 2023, ""),
       ("10.17912/micropub.biology.000870", "microPublication Biology", 2023, "")]
by = {}
for doi, venue, year, tag in NEW:
    if tag is None: continue
    y, p = entry(doi, venue, year, tag); by.setdefault(y, []).append(p)
out = ""
for y in sorted(by, reverse=True): out += f'<h3 class="wp-block-heading">{y}</h3>\n' + "\n".join(by[y]) + "\n"
open(os.path.join(ROOT, "src", "publications_new.html"), "w").write(out)
extra = "\n".join(entry(d)[1] for d in ("10.7554/eLife.17365", "10.1534/g3.116.034165"))
open(os.path.join(ROOT, "src", "publications_2016_extra.html"), "w").write(extra + "\n")
print(out); print(extra)
