#!/usr/bin/env python3
"""Assemble a modular Pandoc article and render requested formats."""
import argparse
import pathlib
import re
import shutil
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paper', type=pathlib.Path)
    parser.add_argument('--formats', default='html,docx,pdf', help='comma-separated: html,docx,pdf')
    args = parser.parse_args()
    root = args.paper.resolve()
    formats = list(dict.fromkeys(args.formats.split(',')))
    if not formats or any(f not in ('html', 'docx', 'pdf') for f in formats):
        parser.error('formats must be html, docx, or pdf')
    for tool in ['pandoc'] + (['xelatex'] if 'pdf' in formats else []):
        if not shutil.which(tool):
            raise ValueError(f'missing required tool: {tool}')
    metadata = (root / 'metadata.yaml').read_text(encoding='utf-8').strip()
    if not re.match(r'\A---\s*\n.*\n---\s*\Z', metadata, re.S):
        raise ValueError('metadata.yaml must contain a complete YAML front matter block')
    files = sorted((root / 'sections').glob('*.md'))
    if not files:
        raise ValueError('no Markdown files in sections/')
    body = '\n\n'.join(f.read_text(encoding='utf-8').strip() for f in files) + '\n'
    def table(m):
        return (root / 'tables' / (m.group(1) + '.md')).read_text(encoding='utf-8').strip()
    body = re.sub(r'<!-- TABLE ([A-Za-z0-9_-]+) -->', table, body)
    appendix = re.search(r'(?m)^# Appendix\s+\{\.unnumbered\}\s*$', body)
    refs = '# References {.unnumbered}\n\n::: {#refs}\n:::\n\n'
    if appendix:
        body = body[:appendix.start()] + refs + body[appendix.start():]
    else:
        body += '\n' + refs
    sections = {}
    count = 0
    for heading in re.finditer(r'(?m)^# (.+)$', body):
        line = heading.group(1)
        if '.unnumbered' in line:
            continue
        count += 1
        found = re.search(r'#sec:([\w-]+)', line)
        if found:
            key = found.group(1)
            if key in sections:
                raise ValueError(f'duplicate section id: {key}')
            sections[key] = count
    def section(m):
        key = m.group(1) or m.group(2)
        if key not in sections:
            raise ValueError(f'unknown or unnumbered section id: {key}')
        return f'Section {sections[key]}'
    body = re.sub(r'\[@sec:([\w-]+)\]|(?<![\w])@sec:([\w-]+)', section, body)
    parts = re.split(r'(?m)(?=^# Appendix\s+\{\.unnumbered\}\s*$)', body, maxsplit=1)
    def number(text, prefix):
        tables = iter(range(1, 10000))
        figures = iter(range(1, 10000))
        text = re.sub(r'(?m)^: (?!Table (?:A)?\d+\.)', lambda m: f': Table {prefix}{next(tables)}. ', text)
        return re.sub(r'!\[(?!Figure (?:A)?\d+\.)', lambda m: f'![Figure {prefix}{next(figures)}. ', text)
    normal = number(parts[0], '') + (number(parts[1], 'A') if len(parts) == 2 else '')
    # Raster siblings are more portable for Word and browser viewing.
    def raster(m):
        path = root / m.group(1)
        png = path.with_suffix('.png')
        if not png.exists():
            raise ValueError(f'HTML/DOCX needs a PNG sibling for {path}')
        return '](' + str(pathlib.PurePosixPath(m.group(1)).with_suffix('.png')) + m.group(2)
    if 'html' in formats or 'docx' in formats:
        normal = re.sub(r'\]\((figures/[^)\s]+\.pdf)([^)]*\))', raster, normal, flags=re.I)
    latex = parts[0]
    if len(parts) == 2:
        latex += re.sub(r'(?m)^(# Appendix\s+\{\.unnumbered\})\s*$',
            lambda m: m.group(1) + '\n\n```{=latex}\n\\setcounter{table}{0}\\setcounter{figure}{0}\n\\renewcommand{\\thetable}{A\\arabic{table}}\\renewcommand{\\thefigure}{A\\arabic{figure}}\n```', parts[1], count=1)
    build = root / 'build'
    build.mkdir(exist_ok=True)
    (build / 'paper.md').write_text(metadata + '\n\n' + normal, encoding='utf-8')
    (build / 'paper_latex.md').write_text(metadata + '\n\n' + latex, encoding='utf-8')
    warnings = []
    failed = []
    for fmt in formats:
        source = 'paper_latex.md' if fmt == 'pdf' else 'paper.md'
        command = ['pandoc', 'build/' + source, '--citeproc', '--number-sections', '--resource-path=.:figures', '-o', 'build/paper.' + fmt]
        if fmt == 'html':
            command += ['--standalone', '--toc', '--mathjax']
        if fmt == 'pdf':
            command += ['--pdf-engine=xelatex', '-V', 'geometry:margin=2.5cm']
        # Remove the previous target so failure cannot leave a stale artifact.
        (build / ('paper.' + fmt)).unlink(missing_ok=True)
        result = subprocess.run(command, cwd=root, text=True, capture_output=True)
        warnings.append(f'[{fmt}]\n{result.stderr}')
        if result.returncode:
            failed.append(fmt)
        else:
            print(f'Built {build / ("paper." + fmt)}')
    (build / 'warnings.txt').write_text('\n'.join(warnings), encoding='utf-8')
    for warning in warnings:
        if warning.strip().split('\n', 1)[-1].strip():
            print(warning, file=sys.stderr)
    if failed:
        raise ValueError('Pandoc failed for: ' + ', '.join(failed))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError) as exc:
        print(f'build error: {exc}', file=sys.stderr)
        sys.exit(1)
