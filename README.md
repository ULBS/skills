# ULBS Skills

Reusable agent skills maintained by ULBS.

## Included skills

- `ulbs-brand` — applies the ULBS visual identity: colors, typography and logo rules.
- `ulbs-lecture-deck` — creates interactive HTML lecture decks with the ULBS look.
- `ulbs-article` — develops research articles from modular Markdown, bibliographic sources, tables and figures, and builds HTML, Word and PDF outputs.
- `ijasitels-template` — converts a manuscript (PDF, Word, Markdown, LaTeX...) into a Word .docx in the official IJASITELS journal template, then validates it.
- `classroom-homework-audit` — audits Google Classroom homework end to end: roster and submissions, repository/archive/notebook evidence, functional verdicts, a public HTML report and per-student emails.

## Use

Clone this repository, then copy or symlink the needed skill folder into the skills directory of your agent harness. These skills use the standard `SKILL.md` layout and work with any harness that supports it; follow that harness's installation and discovery conventions.

`ulbs-brand` has no runtime dependency. 
`ulbs-article` needs Python 3 and Pandoc with citeproc; PDF builds also require XeLaTeX. 
`ulbs-lecture-deck` needs Python 3.8+ to build decks. For browser tests, install Node.js 18+, then run `npm install` and `npx playwright install chromium` inside `ulbs-lecture-deck/`.
`ijasitels-template` needs Python 3 with lxml, PyYAML, Pillow and pdfplumber, plus pandoc and LibreOffice. 
`classroom-homework-audit` needs Python 3, the `composio` CLI with Classroom/Drive/Gmail connections and `git` + `7z`; its `references/setup-scopes.md` covers the one-time OAuth setup.

The skills are released under the MIT License. ULBS logos remain subject to the applicable ULBS brand-use rules.
