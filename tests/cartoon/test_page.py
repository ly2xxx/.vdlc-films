"""The text of the cartoon's pull request."""

import shutil
from pathlib import Path

import pytest

from vdlc_cartoon.__main__ import main
from vdlc_cartoon.cast import cast_film
from vdlc_cartoon.lines import LinesError, edits, lines_film, read_script
from vdlc_cartoon.page import page

from .test_lines import CAST, Model, version_b


@pytest.fixture
def film(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    shutil.copytree(Path(__file__).parent / "studio", tmp_path, dirs_exist_ok=True)
    monkeypatch.chdir(tmp_path)
    cast_film("films/002-field-snail")
    lines_film("films/002-field-snail", post_json=Model(version_b()))
    return Path("films/002-field-snail")


def test_the_lines_the_stills_and_the_replies(film: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (film / "cartoon/stills").mkdir()
    (film / "cartoon/stills/4-p2.jpg").write_bytes(b"x")
    text = page(film, "https://github.com/y/studio/blob/abc/films/002-field-snail", run="https://github.com/run")
    assert "with 10 added lines" in text and "reply `/film`" in text and "/line 3 drop" in text and "[this run](https://github.com/run)" in text
    assert '<img src="https://github.com/y/studio/blob/abc/films/002-field-snail/cartoon/stills/4-p2.jpg?raw=true"' in text
    assert text.count("<img") == 1 and text.count("\n### ") == 14 and "- **6. Field snail:** Ooh. Is that free?" in text   # no still: only the name
    assert len(text) < 60000
    assert main(["page", str(film), "--video", "https://github.com/video"]) == 0
    printed = capsys.readouterr().out
    assert printed.startswith("**[Download the film](https://github.com/video)** (kept for 30 days)") and "<img" not in printed


def test_several_changes_in_one_reply_keep_the_numbers_the_author_sees(film: Path) -> None:
    script = read_script(film)
    added = [line["text"] for line in script["lines"] if line["added"]]
    changed = edits(script, "/line 1 drop\n\n/line 3 Tea?\r\n/line 10 drop")
    assert [line["text"] for line in changed["lines"] if line["added"]] == [added[1], "Tea?"] + added[3:9]
    assert read_script(film) == script
    with pytest.raises(LinesError, match="changed twice"):
        edits(script, "/line 1 drop\n/line 01 Hi.")
    with pytest.raises(LinesError, match="no added line 11"):
        edits(script, "/line 1 drop\n/line 11 Hi.")
    assert "Is this for me?" in [line["text"] for line in edits(script, "/line 6 Is this\nfor me?")["lines"]]   # one line over two rows
    assert len(CAST["people"]) and [line for line in edits(script, "/line 2 Hm.")["lines"] if line["text"] == "Hm."]
