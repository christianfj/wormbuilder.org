# wormbuilder.org

The static website of the Laboratory of Synthetic Genome Biology (Christian Frøkjær-Jensen, KAUST): the tools (transgene builder, piRNAi, PATC), the MosTI documentation,
the cell-specific promoters and the MosSCI legacy site. It replaces a WordPress site. Plain HTML and CSS, no scripts (apart from a few lines that forward old
`/old/?page_id=N` links), no cookies, nothing loaded from other servers.

* `docs/`: the site as published (GitHub Pages, "Deploy from a branch", folder `/docs`). Includes the images, PDFs and plasmid maps of the old site, under their old paths.
* `src/`: the hand-written pages (`src/pages/*.html`) and the stylesheet.
* `content/wordpress/`: a snapshot (REST API, 2026-12-07) of the pages of the old WordPress site, from which MosTI, the plasmid page, the 34 promoter pages,
  the publication list and the legacy site were made.
* `tools/build.py` rebuilds `docs/` (`python3 tools/build.py`; it downloads missing images from the old site once, into `content/media/`, which is not kept in git).
  `tools/check_links.py` checks that every internal link and image points to a file.
  `SITE_HOST=...` sets the custom domain written to `docs/CNAME` (default `www.wormbuilder.org`).

The live apps (`apps.wormbuilder.org`, until 7 May 2027) are not part of this repository; the tools are archived at Zenodo (see the About page).

## Editing the text of a page
Never edit `docs/` by hand: it is rebuilt from `src/`. To change the wording of a page, edit its file in `src/pages/` (`home.html`, `about.html`, `transgenebuilder.html`, `pirnai.html`, `patc.html`;
plain HTML: paragraphs are `<p>...</p>`, italics `<em>...</em>`, bold `<strong>...</strong>`, links `<a href="...">text</a>`), then run `sh tools/update.sh` and follow what it prints
(it rebuilds, checks all links, and shows the `git` commands that publish the change). The publication list is in `src/publications_new.html` (2023 to 2026) and, for older papers, in `content/wordpress/`.
