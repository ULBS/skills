# Composition and build

Requires Python 3 and Pandoc with citeproc; PDF additionally requires XeLaTeX. `pdftoppm` is optional for reviewing PDF pages. Invoke from any directory:

```sh
python3 /home/canti/.agents/skills/ulbs-article/scripts/build_article.py path/to/paper --formats html,docx,pdf
```

Input contract:

- `metadata.yaml` is a complete Pandoc YAML block between `---` delimiters; set e.g. `title`, `author`, `abstract`, `keywords`, `bibliography: refs.bib`. Optional `csl` and bibliography paths are relative to `paper/`.
- Each `sections/*.md` is concatenated in lexical filename order. Use zero-padded names. Add a standalone top-level `# Appendix {.unnumbered}` heading if needed. The assembler places the bibliography before the appendix, or at the end if no appendix exists.
- Tables are full Pandoc Markdown, including a `: Caption` line. A marker `<!-- TABLE name -->` resolves to `tables/name.md`; missing files fail the build. Figures use `![caption](figures/name.pdf)` and a PNG sibling when generating HTML/DOCX. Check graphics formats supported by the selected output.
- Top-level headings may contain `{#sec:id}`; cross-references `[@sec:id]` or `@sec:id` resolve to section numbers based on the assembled order. Unknown or duplicate IDs fail. Unnumbered headings cannot be referenced this way. This is a small substitute for a full cross-reference system; nested references and automatic figure/table cross-references are not implemented.
- HTML and DOCX receive sequential explicit figure and table caption numbers, restarting with A in the appendix. PDF uses LaTeX float numbering with A prefixes in the appendix. Do not manually number captions; do not rely on this simple caption transformer for complex Markdown or nested images. Inspect the results.

`build/paper.md` and `build/paper_latex.md` are assembled variants; requested outputs and `build/warnings.txt` are regenerated. The script exits nonzero on missing inputs, tools, unresolved section references or failed Pandoc commands. Pandoc warnings are retained and printed: review missing citations, missing resources and other warnings rather than treating a successful process as proof of correctness. Use a real CSL style and journal template when required, and validate PDF figure availability and LaTeX packages. Build tools' versions should be recorded for a submission intended to be reproduced later.
