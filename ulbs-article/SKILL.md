---
name: ulbs-article
description: Compose and build research articles from modular Markdown, bibliographic sources, tables and figures using a reproducible Pandoc workflow. Use when asked to write or maintain an article in the ULBS article workflow.
license: MIT
metadata:
  version: 1.0.0
  author: Cantemir Mihu <cantemir.mihu@ulbsibiu.ro>
  compatibility: Python 3 and Pandoc with citeproc; XeLaTeX for PDF builds.
---

# ULBS article

Use a modular manuscript as the source of truth, with reproducible generated outputs. Adapt the structure and journal requirements to the user's article; never reuse claims, results, authors, citations, declarations or figure content from another manuscript.

## Literature access and local archive

- Save the full text of each article mentioned in the manuscript under `resources/literature/` at the project root, creating the directory when needed. Use recognizable filenames and verify that each saved file is the intended article and contains its full text. Reuse files already present; copy user-supplied articles into this directory.
- If an article is not open access, search for its full text at `https://sci-hub.box/`. The site accepts a form POST with the `request` field containing the DOI URL, for example `request=https%3A%2F%2Fdoi.org%2F10.25300%2Fmisq%2F2021%2F15882`. Follow the returned page or redirect to locate the article; a `200 OK` response alone does not verify that the full text was obtained. Inspect the resulting file before saving it.
- If the full text cannot be found, ask the user to provide it. Continue independent work where possible and clearly identify the missing articles; do not represent abstract-only inspection as full-text analysis or invent claims about inaccessible material.
- The user has access to Web of Science. When a search, citation check, indexing verification, or other research step requires Web of Science and it is not accessible to the agent, delegate that step to the user: specify the exact query or DOI, desired filters and date range, and the results or export needed. Continue independent work while waiting, and do not report unperformed searches as completed.

## Workflow

1. Establish the intended audience, target venue, language, available evidence and desired outputs from the request and project. Ask only for information that is essential and cannot be inferred. Inspect an existing project before changing it and preserve its conventions.
2. Organize `paper/` with `metadata.yaml` (Pandoc YAML front matter, including bibliography), numbered `sections/*.md`, `refs.bib`, `tables/*.md`, `figures/`, `review/` and generated `build/`. Keep research material and analysis scripts separate. Numbered sections determine order; adapt headings to the research design, rather than enforcing a fixed outline. Common sections include introduction, related work, method, results, discussion, limitations, conclusion and appendix.
3. Write claims from supplied evidence, cite verified sources using Pandoc citation keys, and maintain a bibliography. Keep captions and figures close to their discussion. Insert reusable Markdown pipe tables with `<!-- TABLE identifier -->` and `tables/identifier.md`. Use `# Heading {#sec:identifier}` for top-level section anchors and `[@sec:identifier]` or `@sec:identifier` for references. Keep supporting numeric checks, peer-review notes and revision decisions in `review/`. Do not invent results or source details.
4. To assemble and render a compatible project run `python3 <skill-dir>/scripts/build_article.py paper --formats html,docx,pdf`, choosing only requested formats. See [references/build.md](references/build.md) for dependencies, input syntax, outputs, limitations and journal adaptation. Generated files are disposable; edit the modular sources, not `build/`.
5. Inspect warnings and verify rendered files, references, citations, images, equations, tables, numbering, appendix and factual/numerical consistency against the source evidence. Resolve defects before calling the build complete. Explicitly report missing tools, unresolved evidence or incomplete outputs.

For publisher-specific submissions, use the target venue's current official template and instructions. The observed Springer pipeline converted the assembled Markdown to LaTeX using Pandoc with natbib, adapted figures and wide tables to the class, then ran LaTeX/BibTeX multiple times. Implement that adapter per venue and manuscript, check all subprocess failures and inspect the compiled PDF; do not assume one article's hard-coded metadata, declarations, table captions or numbering apply elsewhere.
