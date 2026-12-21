import pytest

from vdlc.lint import PLANNING_PHRASES, BlockedTerm, blocklist, lint_prompt, planning_notes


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


@pytest.mark.parametrize("phrase", PLANNING_PHRASES)
def test_planning_notes_finds_each_phrase(phrase):
    assert phrase in planning_notes(f"a {phrase} b")


def test_planning_notes_returns_phrases_in_tuple_order():
    result = planning_notes("to be decided storyboard title card sketch notebook")
    assert result == ["notebook", "sketch", "title card", "storyboard", "to be decided"]


def test_planning_notes_is_case_insensitive():
    assert planning_notes("SkEtCh and TITLE CARD") == ["sketch", "title card"]


def test_planning_notes_whole_word_only():
    result = planning_notes("sketchy")
    assert "sketch" not in result
    assert result == []


@pytest.mark.parametrize("mark", ['"', "“", "”", "「", "」"])
def test_planning_notes_flags_each_quotation_mark(mark):
    assert planning_notes(f"clean {mark} text") == ["quotation marks"]


def test_planning_notes_lists_quotation_marks_after_phrases():
    assert planning_notes('sketch "quote"') == ["sketch", "quotation marks"]


def test_planning_notes_clean_and_empty():
    assert planning_notes("") == []
    assert planning_notes("A clean line.") == []
