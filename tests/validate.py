#!/usr/bin/env python3
"""Validate the pages, the SVG images and the CSS. Works offline.

Needs xmllint, the W3C DTDs (packages libxml2-utils and w3c-sgml-lib in
Debian and Ubuntu), Java and vnu.jar, the Nu Html Checker, which includes
the W3C CSS validator.

Usage: tests/validate.py path/to/vnu.jar
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(title, command, cwd=ROOT):
    print(f"== {title}", flush=True)
    failed = subprocess.run(command, cwd=cwd).returncode != 0
    print("FAILED" if failed else "OK", flush=True)
    return failed


def css_in_page(text):
    """Return the CSS written inside a page, on the same lines as in the page."""
    lines = [""] * (text.count("\n") + 1)
    blocks = [(m, "{}") for m in re.finditer(r"<style\b[^>]*>(.*?)</style>", text, re.S)]
    blocks += [(m, "x {{{}}}") for m in re.finditer(r'\sstyle="([^"]*)"', text)]
    for match, template in blocks:
        first = text.count("\n", 0, match.start(1))
        for i, line in enumerate(template.format(match[1]).split("\n")):
            lines[first + i] += line + " "
    return "\n".join(lines)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    vnu = ["java", "-jar", str(Path(sys.argv[1]).resolve()), "--css"]
    pages = sorted(p.name for p in ROOT.glob("*.html"))
    images = sorted(f"imagini/{p.name}" for p in ROOT.glob("imagini/*.svg"))
    styles = sorted(p.name for p in ROOT.glob("*.css"))
    if not (pages and images and styles):
        sys.exit("No pages, SVG images or CSS files found.")

    failed = [
        run("XHTML pages, against the DTD each one names",
            ["xmllint", "--noout", "--nonet", "--valid", *pages]),
        run("SVG images, well-formed XML",
            ["xmllint", "--noout", "--nonet", *images]),
        run("CSS files", [*vnu, *styles]),
    ]
    with tempfile.TemporaryDirectory() as folder:
        inline = []
        for page in pages:
            css = css_in_page((ROOT / page).read_text(encoding="utf-8"))
            if css.strip():
                inline.append(f"{page}.css")
                (Path(folder) / inline[-1]).write_text(css, encoding="utf-8")
        if inline:
            failed.append(run("CSS inside the pages", [*vnu, *inline], cwd=folder))
    sys.exit(any(failed))


if __name__ == "__main__":
    main()
