#!/usr/bin/env python3
"""Keep this repository tool-neutral.

This repository specifies and explores a power-grid analysis viewer that is deliberately
independent of any real analysis tool. No file may name a real IR-drop or EM analysis tool,
an EDA vendor, or a tool-specific term. The forbidden terms are stored below only as salted
SHA-256 hashes, so this file doesn't name them either.

Every word, and every pair of adjacent words, in every text file is hashed and compared with
the list. Matches are reported as `path:line: word`.

Usage
    python3 scripts/check_neutral_terms.py             scan the whole repository
    python3 scripts/check_neutral_terms.py PATH ...    scan the given files or directories
    python3 scripts/check_neutral_terms.py --hash TERM ...
                                                       print the hash of a term (maintainers)
    python3 scripts/check_neutral_terms.py --refresh LIST
                                                       rewrite the hash list below from LIST, a
                                                       plain-text term list (maintainers)

LIST holds one- or two-word terms, one per line; `#` starts a comment. It names the terms, so it
must live outside this repository, and --refresh refuses a path inside it.

Exit status: 0 when clean, 1 when a forbidden term is found.

If this script flags a word, rephrase with a generic description ("the analysis run", "a
remote desktop"), never with another product name.
"""

import hashlib
import os
import re
import sys

SALT = "grid-analysis-viewer/neutral-terms/v1:"
TOKEN = re.compile(r"[a-z0-9_]+")
SKIP_DIRS = {".git", "__pycache__", "node_modules", "target", "build", "dist", ".venv", "venv"}
MAX_BYTES = 5_000_000

# BEGIN HASHES (written by --refresh from a term list kept outside the repository; do not edit by hand)
HASHES = {
    "4e08fe558d51c450dd57",
    "854286818f8f2de330e2",
    "2e7c7ffc0db9929c01c1",
    "0d8fcd3752222ced9947",
    "bb5b864759fdab791bf7",
    "6b16bfd079c285a1e71a",
    "6b24952ba64d72e12ce7",
    "04324c93b65b29eb3e36",
    "9182639b47630bfc2bac",
    "e5aff1a6beb4d577799d",
    "67dbd03badc9142ccc92",
    "98b6c19f5f5a09178974",
    "98abd394c57a29a266cf",
    "e39d72e8ff2ba8553f23",
    "4176d615a4c3f803fa29",
    "13f0c83a47262f0bfda0",
    "2b519a5b03fba72b3a79",
    "b47f2a0310a7a54af7ca",
    "72c891434da1f20d81f9",
    "19f625a0ed9a97ad0b0b",
    "62b0547c8043854f3f53",
    "30217510c39c5912236c",
    "055d08968de3bc5edebd",
    "5db67d832878adfbac57",
    "4d46f3a4d8255dfe32af",
    "c92c2abe2595c0eae4e8",
    "34af23c55f486b70cbb2",
    "629104a0775329bd35a3",
    "f197d14e659845bb3e92",
    "49653f576f7c051f7517",
    "5f0f90dbc6dc7e6b5011",
    "5e652e13f8a25f986bae",
    "5bbe44657d4e7c3f76fa",
    "8270c784e1182d7078cb",
    "e85ff9a3f1dfd122a621",
    "8453e18eac0ff8384fbb",
    "680ba56edec70848a25d",
    "af321941e07d0eaf54f4",
    "2723af9a96c17f04073e",
    "103ab80ca3b20ab4e9dd",
    "653e74ecde56123e2299",
    "ae6c90086bea71f66240",
    "fe0f41acc428ebb9346f",
    "760926855d6bcb1327a8",
    "12447f18ce57b424cde7",
}
# END HASHES


def normalize(term):
    return " ".join(TOKEN.findall(term.lower()))


def term_hash(term):
    return hashlib.sha256((SALT + normalize(term)).encode("utf-8")).hexdigest()[:20]


def candidates(words):
    for i, word in enumerate(words):
        yield word
        if i + 1 < len(words):
            yield word + " " + words[i + 1]


def is_text(path):
    try:
        if os.path.getsize(path) > MAX_BYTES:
            return False
        with open(path, "rb") as fh:
            return b"\0" not in fh.read(8192)
    except OSError:
        return False


def iter_files(paths):
    for root in paths:
        if os.path.isfile(root):
            yield root
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
            for name in sorted(filenames):
                yield os.path.join(dirpath, name)


def scan(paths):
    found = 0
    for path in iter_files(paths):
        if not is_text(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as fh:
            for lineno, line in enumerate(fh, 1):
                for cand in candidates(TOKEN.findall(line.lower())):
                    if term_hash(cand) in HASHES:
                        print(f"{path}:{lineno}: {cand}")
                        found += 1
    return found


def load_terms(path):
    """The normalized terms of a term list: one- or two-word terms, `#` starts a comment."""
    terms = set()
    with open(path, encoding="utf-8") as fh:
        for lineno, raw in enumerate(fh, 1):
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            norm = normalize(line)
            if len(norm.split()) not in (1, 2):
                # Don't echo the line: it may name a real product.
                raise SystemExit(f"{path}:{lineno}: only one- or two-word terms are supported")
            terms.add(norm)
    return sorted(terms)


def refresh(list_path):
    """Rewrite HASHES in this file from a term list that lives outside the repository."""
    here = os.path.abspath(__file__)
    repo = os.path.realpath(os.path.dirname(os.path.dirname(here)))
    target = os.path.realpath(list_path)
    if target == repo or target.startswith(repo + os.sep):
        print("check_neutral_terms: the term list must live outside the repository; nothing changed.")
        return 2
    terms = load_terms(list_path)
    body = "HASHES = {\n" + "".join(f'    "{term_hash(t)}",\n' for t in terms) + "}\n"
    with open(here, encoding="utf-8") as fh:
        text = fh.read()
    text = re.sub(r"(# BEGIN HASHES[^\n]*\n).*?(# END HASHES)",
                  lambda m: m.group(1) + body + m.group(2), text, flags=re.S)
    with open(here, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(f"{os.path.relpath(here, repo)}: hash list refreshed from {len(terms)} "
          f"term{'' if len(terms) == 1 else 's'}")
    return 0


def main(argv):
    if argv[:1] == ["--hash"]:
        for term in argv[1:]:
            print(term_hash(term), normalize(term))
        return 0
    if argv[:1] == ["--refresh"]:
        if len(argv) != 2:
            print("usage: check_neutral_terms.py --refresh LIST")
            return 2
        return refresh(argv[1])
    if not HASHES:
        print("check_neutral_terms: the hash list is empty; nothing to check against.")
        return 1
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    found = scan(argv or [repo])
    if found:
        print(f"\n{found} forbidden term(s) found. Rephrase with a generic description.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
