"""The command lines, and the owner's replies: one line or several, all or nothing."""

import pytest

from tests.explain.test_lines import film, root   # root is the fixture
from tests.explain.test_map_check import Model, mapped
from vdlc_explain.__main__ import main
from vdlc_explain.lines import LinesError, edit, lines_repo, read_lines, written

__all__ = ["root"]


def test_replies(root) -> None:
    lines_repo(root, post_json=Model(film(), film("developer")))
    assert main(["--root", str(root), "lines", "--reply", "/line 2 I was promised cake.\n/line 12 drop\r\n"]) == 0
    assert read_lines(root, "everyone")[1]["text"] == "I was promised cake." and 12 not in [line["id"] for line in read_lines(root, "developer")]
    before = (root / "docs/explain/everyone.json").read_bytes()
    for wrong, why in (("/line 99 x", "no line 99"), ("/line 1 drop", "only one"), ("/line 2 a\n/line 2 b", "twice"), ("/line two x", "write /line"), ("/line 2 see a/b.py", "nobody can say"), ("/line 2 " + "very " * 40, "too long"), ("/line 2 a\nhello", "write /line")):
        if why == "only one":
            wrong = f"/line {next(line['id'] for line in read_lines(root, 'developer') if line['scene'] == 'rooms')} drop"
        report, clean = lines_repo(root, reply=wrong)
        assert not clean and why in report.markdown(), wrong
    assert (root / "docs/explain/everyone.json").read_bytes() == before


def test_an_edit_leaves_the_old_lines_alone() -> None:
    films = {"everyone": [{"id": 1, "text": "a", "scene": "door"}, {"id": 2, "text": "b", "scene": "door"}], "developer": []}
    assert edit(films, "/line 1 c")["everyone"][0]["text"] == "c" and films["everyone"][0]["text"] == "a"
    with pytest.raises(LinesError):
        edit(films, "/line")


def test_the_command_needs_a_map_and_lines(repository, capsys) -> None:
    folder = repository(name="bare")
    assert main(["--root", str(folder), "lines"]) == 2 and "make the map first" in capsys.readouterr().out
    mapped(folder)
    assert main(["--root", str(folder), "lines", "--reply", "/line 1 x"]) == 2 and "write the lines first" in capsys.readouterr().out
    (folder / "docs/explain/everyone.json").write_text('{"lines": [{"id": 1}]}')
    assert main(["--root", str(folder), "lines", "--reply", "/line 1 x"]) == 2


def test_a_reply_brings_no_other_film(root) -> None:
    assert lines_repo(root, films_for="everyone", post_json=Model(film()))[1] and lines_repo(root, reply="/line 1 Hello you.")[1]
    assert written(root) == ["everyone"] and read_lines(root, "everyone")[0]["text"] == "Hello you."
