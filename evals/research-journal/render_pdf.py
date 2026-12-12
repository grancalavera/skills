#!/usr/bin/env python3
"""Render each run's journal entry to a PDF, so the eval viewer shows it formatted.

Usage: uv run --with markdown evals/research-journal/render_pdf.py <iteration-dir> <evals.json>

For each <iteration-dir>/<eval>/<config>/outputs/journal, finds the entry for the eval's date and writes
'outputs/1 entry - <name>.pdf' with headless Chrome. The viewer embeds PDFs; it shows .md as plain text.
"""
import html
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CSS = """
body { font: 15px/1.5 -apple-system, Helvetica, sans-serif; max-width: 42em; margin: 2em auto; color: #222; }
h1 { font-size: 1.5em; } h2 { font-size: 1.2em; margin-top: 1.4em; border-bottom: 1px solid #ddd; }
h3 { font-size: 1.05em; margin-bottom: .3em; } ul { padding-left: 1.3em; } li { margin: .15em 0; }
code { background: #f3f3f3; padding: 0 .2em; } a { color: #2a5db0; } .wiki { color: #7a3fb0; }
.callout { border-left: 4px solid #12a3a3; background: #eaf7f7; padding: .4em .8em; margin: .8em 0; border-radius: 4px; }
.callout .ctitle { font-weight: 600; color: #0b7b7b; } .callout.folded .ctitle::after { content: "  (folded in Obsidian)"; font-weight: normal; color: #888; font-size: .85em; }
.callout ul { margin: .3em 0; }
"""


def callouts(text):
    """Turn Obsidian '> [!type](-) Title' blockquotes into styled divs (shown expanded, folded ones marked)."""
    import re
    out, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        m = re.match(r">\s*\[!(\w+)\](-?)\s*(.*)", lines[i])
        if not m:
            out.append(lines[i]); i += 1; continue
        body = []
        i += 1
        while i < len(lines) and lines[i].startswith(">"):
            body.append(lines[i][1:].lstrip(" ") if lines[i] != ">" else ""); i += 1
        inner = markdown.markdown("\n".join(body), extensions=["sane_lists"])
        cls = "callout folded" if m.group(2) else "callout"
        out += ["", f'<div class="{cls}"><div class="ctitle">{html.escape(m.group(3) or m.group(1))}</div>{inner}</div>', ""]
    return "\n".join(out)


def to_html(title, text):
    import re
    text = re.sub(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]",
                  lambda m: f'<span class="wiki">[[{html.escape(m.group(2) or m.group(1))}]]</span>', text)
    text = callouts(text)
    body = markdown.markdown(text, extensions=["tables", "sane_lists"])
    return f"<!DOCTYPE html><meta charset=utf-8><style>{CSS}</style><h1>{html.escape(title)}</h1>{body}"


def main():
    it, evals_path = Path(sys.argv[1]), sys.argv[2]
    evals = json.load(open(evals_path))["evals"]
    for ev in evals:
        for out in sorted((it / ev["name"]).glob("*/outputs")):
            entries = sorted((out / "journal").rglob(f"{ev['date']}*.md"))
            if not entries:
                print(f"{out}: no entry")
                continue
            entry = entries[0]
            with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
                f.write(to_html(entry.stem, entry.read_text()))
            pdf = out / f"1 entry - {entry.stem}.pdf"
            subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                            f"--print-to-pdf={pdf}", f"file://{f.name}"], check=True, capture_output=True)
            print(pdf)


if __name__ == "__main__":
    main()
