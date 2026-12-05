#!/usr/bin/env python3
"""Build the site from the two papers' sources.

  python3 scripts/build.py              # copy PDFs, render figures, regenerate the paper pages
  python3 scripts/build.py --latex      # also rebuild each paper's named preprint.pdf first

Each paper directory holds main.tex (the anonymous submission) and main_preprint.tex (the named
preprint, built as preprint.pdf; paper 1 first generates its preprint sources with make_preprint.py). Abstracts are converted from the LaTeX with pandoc; paper 2's
\\V{key} number macros are expanded from its generated/numbers.tex, so the page and the PDF agree.
"""

import argparse
import html
import json
import os
import re
import shutil
import subprocess

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAPERS_ROOT = os.environ.get("PAPERS_ROOT", "/Users/mediratta/code/paper_writing/AI-Researcher-align/output")
BASE_URL = "https://anupam-security.github.io/lie-detection-papers"
CODE_URL = ""  # no public code release yet; a paper may set "code" in papers.json
PAPERS = json.load(open(os.path.join(SITE, "scripts", "papers.json"), encoding="utf-8"))


def numbers(paper_dir):
    p = os.path.join(paper_dir, "generated", "numbers.tex")
    if not os.path.exists(p):
        return {}
    out = {}
    for ln in open(p, encoding="utf-8"):
        m = re.match(r"\\expandafter\\def\\csname v@(.+?)\\endcsname\{(.*)\}\s*$", ln)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def abstract_html(paper_dir, p):
    tex = open(os.path.join(paper_dir, p.get("abstract", "sections/abstract.tex")), encoding="utf-8").read()
    for key, text in p.get("cite_text", {}).items():
        tex = re.sub(r"\\cite[tp]?\{%s\}" % re.escape(key), text, tex)
    tex = re.sub(r"\\begin\{abstract\}|\\end\{abstract\}", "", tex)
    V = numbers(paper_dir)
    tex = re.sub(r"\\V\{([^}]*)\}", lambda m: V[m.group(1)], tex)
    tex = tex.replace("\\ensuremath{-}", "−").replace("\\ensuremath{\\times}", "×")
    out = subprocess.run(["pandoc", "-f", "latex", "-t", "html", "--mathml", "--wrap=none"],
                         input=tex, capture_output=True, text=True, check=True).stdout
    return out.strip()


def render_figures(p, paper_dir):
    for fig in p["figures"]:
        src = os.path.join(paper_dir, fig["pdf"])
        dst = os.path.join(SITE, "figures", fig["png"])
        subprocess.run(["pdftoppm", "-png", "-r", "220", "-singlefile", src, dst[:-4]], check=True)


def bibtex(p):
    return (f"@misc{{{p['bibkey']},\n  author       = {{Mediratta, Anupam}},\n"
            f"  title        = {{{p['bibtitle']}}},\n  year         = {{{p['year']}}},\n"
            f"  howpublished = {{\\url{{{BASE_URL}/{p['slug']}/}}}},\n  note         = {{Preprint}}\n}}")


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{short}</title>
<meta name="description" content="{desc}">
<link rel="stylesheet" href="../assets/style.css">
</head>
<body>
<header class="site"><a href="../">Lie-detection papers</a></header>
<main class="paper">
<p class="kicker">Preprint · {month}</p>
<h1>{title}</h1>
<p class="author">Anupam Mediratta · Independent Researcher</p>
<nav class="links">
  <a class="btn primary" href="../pdf/{slug}.pdf">PDF</a>
{code}  <a class="btn" href="../{other_slug}/">Companion paper</a>
  <a class="btn" href="#cite">Cite</a>
</nav>
<section class="tldr">
<h2>In brief</h2>
<ul>
{tldr}
</ul>
</section>
<section>
<h2>Abstract</h2>
<div class="abstract">{abstract}</div>
</section>
{figures}
<section id="cite">
<h2>Cite</h2>
<pre class="bib"><code>{bib}</code></pre>
</section>
</main>
<footer class="site">Preprint versions. Source PDFs are built from the papers' LaTeX; numbers on this page are generated from the same files.</footer>
</body>
</html>
"""


def figure_html(p):
    out = []
    for fig in p["figures"]:
        out.append(f"""<section>
<h2>{html.escape(fig['heading'])}</h2>
<figure>
<img src="../figures/{fig['png']}" alt="{html.escape(fig['alt'])}" loading="lazy">
<figcaption>{html.escape(fig['caption'])}</figcaption>
</figure>
</section>""")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--latex", action="store_true", help="rebuild each paper's preprint.pdf first")
    ap.add_argument("--only", help="build only the paper with this slug; the others are left as they are")
    args = ap.parse_args()
    slugs = [p["slug"] for p in PAPERS]
    for p in PAPERS:
        if args.only and p["slug"] != args.only:
            continue
        d = os.path.join(PAPERS_ROOT, p["dir"])
        if args.latex:
            if os.path.exists(os.path.join(d, "make_preprint.py")):
                subprocess.run(["python3", "make_preprint.py"], cwd=d, check=True)
            subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", "-jobname=preprint", "main_preprint.tex"],
                           cwd=d, check=True, capture_output=True)
        shutil.copyfile(os.path.join(d, "preprint.pdf"), os.path.join(SITE, "pdf", f"{p['slug']}.pdf"))
        render_figures(p, d)
        other = [s for s in slugs if s != p["slug"]][0]
        page = PAGE.format(short=html.escape(p["short"]), desc=html.escape(p["oneliner"]), month=p["month"],
                           title=html.escape(p["title"]), slug=p["slug"], code=(f'  <a class="btn" href="{p.get("code", CODE_URL)}">Code &amp; data</a>\n' if p.get("code", CODE_URL) else ""), other_slug=other,
                           tldr="\n".join(f"<li>{html.escape(t)}</li>" for t in p["tldr"]),
                           abstract=abstract_html(d, p), figures=figure_html(p), bib=html.escape(bibtex(p)))
        os.makedirs(os.path.join(SITE, p["slug"]), exist_ok=True)
        open(os.path.join(SITE, p["slug"], "index.html"), "w", encoding="utf-8").write(page)
        print(f"built {p['slug']}: pdf {os.path.getsize(os.path.join(SITE, 'pdf', p['slug'] + '.pdf'))} bytes")


if __name__ == "__main__":
    main()
