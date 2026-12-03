"""The neutrality check refreshes its hashes from a term list kept outside the repository.

Each test runs a copy of the script in a scratch repository, so the real hash list is never touched.
The term used here is made up.
"""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "check_neutral_terms.py"
FAKE = "zqxv frobnicator"


def _scratch_repo(tmp_path):
    repo = tmp_path / "repo"
    (repo / "scripts").mkdir(parents=True)
    script = repo / "scripts" / SCRIPT.name
    shutil.copy(SCRIPT, script)
    return repo, script


def _run(script, *args, cwd):
    return subprocess.run([sys.executable, "-I", str(script), *args], cwd=cwd,
                          capture_output=True, text=True)


def test_refresh_rewrites_the_hashes_from_an_outside_list(tmp_path):
    repo, script = _scratch_repo(tmp_path)
    terms = tmp_path / "terms.txt"
    terms.write_text(f"# one made-up term\n{FAKE}\n", encoding="utf-8")
    doc = repo / "note.md"
    doc.write_text("The Zqxv  Frobnicator is named here.\n", encoding="utf-8")
    assert _run(script, str(doc), cwd=repo).returncode == 0

    res = _run(script, "--refresh", str(terms), cwd=repo)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "1 term" in res.stdout

    assert _run(script, str(doc), cwd=repo).returncode == 1
    assert FAKE not in script.read_text(encoding="utf-8")


def test_refresh_refuses_a_list_inside_the_repository(tmp_path):
    repo, script = _scratch_repo(tmp_path)
    inside = repo / "terms.txt"
    inside.write_text(f"{FAKE}\n", encoding="utf-8")
    before = script.read_text(encoding="utf-8")

    res = _run(script, "--refresh", str(inside), cwd=repo)
    assert res.returncode == 2
    assert script.read_text(encoding="utf-8") == before
