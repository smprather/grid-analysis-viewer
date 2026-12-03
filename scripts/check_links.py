#!/usr/bin/env python3
"""Check that every relative Markdown link in the repository resolves.

A link resolves when its file exists and, if it has a fragment, the target file defines that anchor:
an explicit `<a id="...">` or a heading's slug. Links inside code fences and links to http(s) or
mailto targets are not checked.

Usage
    python3 scripts/check_links.py

Exit status: 0 when every link resolves, 1 otherwise.
"""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {".git", ".venv", "venv", "target", "build", "dist", "node_modules", "__pycache__"}
FENCE = re.compile(r"```.*?```", re.S)
LINK = re.compile(r"\]\(([^)\s]+)\)")


def slug(heading: str) -> str:
    """The anchor a heading gets: lower case, punctuation dropped, spaces to hyphens."""
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


def anchors(text: str) -> set[str]:
    text = FENCE.sub("", text)
    found = set(re.findall(r'<a id="([^"]+)"></a>', text))
    found.update(slug(h) for h in re.findall(r"^#+\s+(.*)$", text, re.M))
    return found


def markdown_files():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for name in filenames:
            if name.endswith(".md"):
                yield os.path.join(dirpath, name)


def main() -> int:
    files = list(markdown_files())
    texts = {f: open(f, encoding="utf-8").read() for f in files}
    known = {os.path.realpath(f): anchors(t) for f, t in texts.items()}
    broken = 0
    for f, text in sorted(texts.items()):
        for number, line in enumerate(FENCE.sub(lambda m: "\n" * m.group(0).count("\n"), text)
                                      .split("\n"), 1):
            for target in LINK.findall(line):
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                path, _, fragment = target.partition("#")
                dest = os.path.realpath(os.path.join(os.path.dirname(f), path)) if path \
                    else os.path.realpath(f)
                rel = os.path.relpath(f, ROOT)
                if not os.path.exists(dest):
                    print(f"{rel}:{number}: no such file: {target}")
                    broken += 1
                elif fragment and dest in known and fragment not in known[dest]:
                    print(f"{rel}:{number}: no such anchor: {target}")
                    broken += 1
    print(f"{len(files)} files checked, {broken} broken link{'' if broken == 1 else 's'}")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
