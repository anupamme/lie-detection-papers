# Lie-detection papers

Static site for two preprints, served at <https://anupamme.github.io/lie-detection-papers/>.

- `accuracy-audit/`: *What Does Lie-Detection Accuracy Measure? An Identification Audit of Behavioral LLM Deception Benchmarks*
- `benchmarks-identify/`: *What Do Behavioral Lie-Detection Benchmarks Identify? An Empirical Audit of Deception Detection*

## Updating

The paper pages, PDFs and figures are generated from the papers' LaTeX:

```
python3 scripts/build.py --latex   # rebuild each paper's named preprint.pdf, then the site
python3 scripts/build.py           # site only, from the existing preprint.pdf files
python3 -m http.server -d . 8000   # preview at http://localhost:8000/
```

Each paper's text is in `scripts/papers.json` (title, TL;DR, figure captions); abstracts come from the
papers' `sections/abstract.tex`. Requires `pandoc`, `pdftoppm` (poppler) and, with `--latex`, `latexmk`.
Set `PAPERS_ROOT` if the paper directories live elsewhere.

Code and data: <https://github.com/anupamme/adaptive_lie_detector>
