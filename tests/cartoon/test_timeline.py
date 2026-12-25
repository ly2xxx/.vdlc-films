"""When everything comes: order, gaps, and cues tied to words."""

from pathlib import Path

import pytest

from vdlc_cartoon.acting import check, default_plan
from vdlc_cartoon.book import CartoonInputError, read_book
from vdlc_cartoon.cast import build
from vdlc_cartoon.lines import plain_lines
from vdlc_cartoon.timeline import END, FPS, OPEN, TITLE, TURN, moment, silent, timeline, work_folder

STUDIO = Path(__file__).parent / "studio"


@pytest.mark.parametrize("name", [film.name for film in sorted((STUDIO / "films").iterdir())])
def test_lines_and_pictures_follow_each_other(name: str) -> None:
    book = read_book(STUDIO / "films" / name)
    cast = build(book, STUDIO)
    script = {"lines": plain_lines(book, cast)}
    plan = timeline(script, silent(script), check(default_plan(script, cast, {}), script, cast))
    assert [line["id"] for line in plan["lines"]] == [line["id"] for line in script["lines"]]
    assert [panel["id"] for panel in plan["panels"]] == [panel["id"] for panel in book["panels"]]
    assert plan["panels"][0]["start"] == TITLE and plan["lines"][0]["start"] == pytest.approx(TITLE + OPEN)
    for one, two in zip(plan["lines"], plan["lines"][1:]):
        assert two["start"] - one["end"] >= (TURN if one["panel"] != two["panel"] else 0.2) - 0.002   # nobody talks over anybody
    for one, two in zip(plan["panels"], plan["panels"][1:]):
        assert one["end"] == pytest.approx(two["start"])
    places = {panel["id"]: panel for panel in plan["panels"]}
    assert all(places[line["panel"]]["start"] < line["start"] and line["end"] < places[line["panel"]]["end"] for line in plan["lines"])
    assert plan["seconds"] == pytest.approx(plan["end"] + END) and plan["frames"] == round(plan["seconds"] * FPS)
    assert plan["sounds"] == sorted(plan["sounds"], key=lambda sound: sound["at"])


def test_a_cue_comes_when_its_word_is_said() -> None:
    line = {"text": "The lid clicks shut. The creature curls.", "start": 10.0, "end": 14.0,
            "parts": [{"text": "The lid clicks shut.", "start": 0.0, "end": 2.0}, {"text": "The creature curls.", "start": 2.4, "end": 4.0}]}
    assert moment(line, "start") == 10.0 and moment(line, "end") == 14.0
    assert moment(line, "lid") == pytest.approx(10.4) and moment(line, "eat") == 10.0   # "eat" is only a part of "creature"
    assert moment(line, "clicks") == pytest.approx(10.8) and moment(line, "creature") == pytest.approx(12.4 + 1.6 * 4 / 19)


def test_a_line_that_was_not_recorded_is_named() -> None:
    line = {"id": "1-p1-1", "panel": "1-p1", "who": "narrator", "text": "Rain.", "mood": "", "added": False}
    with pytest.raises(CartoonInputError, match="1-p1-1 is not recorded"):
        timeline({"lines": [line]}, {"lines": {}}, {})


def test_sound_and_video_never_go_beside_the_film() -> None:
    assert work_folder("films/002-field-snail") == Path("cartoon-work/002-field-snail") and work_folder("films/x", "out") == Path("out")
