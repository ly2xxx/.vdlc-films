import pytest

from vdlc.lint import BlockedTerm, blocklist, lint_prompt


def _write(root, text):
    path = root / "cards/rules/ip-blocklist.md"
    path.parent.mkdir(parents=True)
    path.write_text(text, encoding="utf-8")


def test_blocklist_parses_comma_separated_terms(tmp_path):
    _write(tmp_path, "# IP blocklist\n\n- Alpha, Beta\n")
    assert blocklist(tmp_path) == ["Alpha", "Beta"]


def test_blocklist_empty(tmp_path):
    _write(tmp_path, "# IP blocklist\n\nNothing listed yet.\n")
    assert blocklist(tmp_path) == []


def test_lint_prompt_case_insensitive_raises():
    with pytest.raises(BlockedTerm) as exc:
        lint_prompt("a BEN STILLER b", ["Ben Stiller"])
    assert exc.value.term == "Ben Stiller"
    assert "Ben Stiller" in str(exc.value)


def test_lint_prompt_allows_clean():
    assert lint_prompt("clean prompt", ["Ben Stiller"]) is None
