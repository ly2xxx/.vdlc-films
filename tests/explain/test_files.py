"""Which files of a repository a model may see."""

import os
from pathlib import Path

import pytest

from vdlc_explain import scan
from vdlc_explain.scan import ExplainInputError, files


def test_the_files_are_the_ones_people_write(repository) -> None:
    root = repository({"a.py": "x = 1\n", "node_modules/b/c.js": "x", "docs/explain/map.json": "{}", "docs/explain.md": "about", "img.png": b"\x89PNG\0\0", "latin.txt": b"caf\xe9",
                       "big.json": "x" * (scan.BIG + 1), "site.min.js": "x", "uv.lock": "x", "empty.txt": "", "vendor/x.go": "package x"})
    (root / "untracked.py").write_text("x = 2\n")
    assert files(root) == ["a.py", "docs/explain.md", "empty.txt"]


def test_files_with_harmless_names_stay(repository) -> None:
    assert files(repository({"keyboard.py": "x\n", "tokens.css": "x\n", "docs/secrets.md": "x\n", "environment.ts": "x\n"})) == ["docs/secrets.md", "environment.ts", "keyboard.py", "tokens.css"]


def test_a_repository_without_files_says_so(repository, tmp_path: Path) -> None:
    assert files(repository({})) == []
    (tmp_path / "plain").mkdir()
    env = dict(os.environ)
    try:
        os.environ["GIT_CEILING_DIRECTORIES"] = str(tmp_path)
        with pytest.raises(ExplainInputError, match="no git repository"):
            files(tmp_path / "plain")
    finally:
        os.environ.clear()
        os.environ.update(env)
