"""What moves: the simple plan for the three books, the rules, and what happens without a good answer."""

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from vdlc_cartoon.acting import ActingError, check, default_plan, read_acting, read_shots
from vdlc_cartoon.book import CartoonInputError, read_book
from vdlc_cartoon.cast import build
from vdlc_cartoon.lines import plain_lines

STUDIO = Path(__file__).parent / "studio"
FILMS = sorted((STUDIO / "films").iterdir())


def ready(film: Path) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    book = read_book(film)
    cast = build(book, STUDIO)
    return book, {"title": book["title"], "lines": plain_lines(book, cast)}, cast


BOOK, SCRIPT, CAST = ready(STUDIO / "films/002-field-snail")


@pytest.mark.parametrize("film", FILMS, ids=lambda film: film.name)
def test_the_simple_plan_can_be_played_for_every_book(film: Path) -> None:
    book, script, cast = ready(film)
    plan = default_plan(script, cast, read_shots(film))
    assert list(check(plan, script, cast)) == [panel["id"] for panel in book["panels"]]
    assert check(plan, script, cast) == plan["panels"]


def test_the_simple_plan_follows_the_words() -> None:
    script = copy.deepcopy(SCRIPT)
    where = next(number for number, line in enumerate(script["lines"]) if line["text"] == "Never harm anyone again!")
    script["lines"][where]["mood"] = "shock"
    script["lines"].insert(where, script["lines"][where] | {"id": "4-p3-9", "who": "mum", "mood": "happy", "text": "Hello?", "added": True})
    plan = default_plan(script, CAST, {"4-p3": "zoom-out"})["panels"]
    cues = [(cue["who"], cue["do"], cue["to"]) for cue in plan["4-p3"]["cues"]]
    assert ("room", "sound", "clunk") in cues and ("sister", "face", "scared") in cues and ("brother", "look", "sister") in cues
    assert ("brother", "look", "right") in cues   # somebody who is not in the picture
    assert plan["4-p3"]["camera"] == {"move": "pull-back", "on": ""} and plan["1-p1"]["camera"]["move"] == "push-in"
    assert plan["4-p1"]["cues"][0] == {"line": "4-p1-1", "at": "Footsteps", "who": "room", "do": "sound", "to": "footsteps"}


def cue(**change: str) -> dict[str, Any]:
    return {"panels": {"4-p2": {"camera": {"move": "hold"}, "cues": [
        {"line": "4-p2-1", "at": "start", "who": "brother", "do": "look", "to": "prop-1"} | change]}}}


def test_a_picture_without_a_plan_is_still() -> None:
    panels = check(cue(), SCRIPT, CAST)
    assert panels["1-p1"] == {"camera": {"move": "hold", "on": ""}, "cues": []} and len(panels) == 14
    assert panels["4-p2"]["cues"][0]["to"] == "prop-1"


@pytest.mark.parametrize(("plan", "why"), [
    ([], 'needs "panels"'), ({"panels": {"9-p9": {}}}, "no picture '9-p9'"),
    ({"panels": {"4-p2": []}}, None), ({"panels": {"4-p2": {"cues": "x"}}}, "list of cues"), ({"panels": {"4-p2": "x"}}, "list of cues"),
    ({"panels": {"4-p2": {"camera": {"move": "spin"}}}}, "the camera is one of"),
    ({"panels": {"4-p2": {"camera": {"move": "close-up", "on": "sister"}}}}, "close-up needs somebody in the picture"),
    ({"panels": {"4-p2": {"cues": [{}] * 9}}}, "more than 8 cues"), ({"panels": {"4-p2": {"cues": ["x"]}}}, "an object of words"),
    (cue(line="4-p1-1"), "no line '4-p1-1'"), (cue(at="banana"), "'banana' is not said"), (cue(who="sister"), "'sister' is not in the picture"),
    (cue(do="fly"), "can't 'fly'"), (cue(to="mars"), "needs a name or a side"), (cue(to="brother"), "needs a name or a side"),
    (cue(do="face", to="angry"), "needs one of calm"), (cue(do="walk-in", to="up"), "needs left or right"), (cue(do="shake"), "needs nothing more"),
    (cue(who="prop-1", do="face", to="calm"), "can't 'face'"), (cue(who="room", do="sound", to="piano"), "only a sound"),
    (cue(who="room", do="shake", to=""), "only a sound"),
])
def test_what_cannot_be_played_is_refused(plan: Any, why: str | None) -> None:
    if why is None:
        assert check(plan, SCRIPT, CAST)["4-p2"]["cues"] == []
        return
    with pytest.raises(ActingError, match=why):
        check(plan, SCRIPT, CAST)


def test_a_plan_that_somebody_edited_is_checked_again(tmp_path: Path) -> None:
    with pytest.raises(CartoonInputError, match="run the acting step first"):
        read_acting(tmp_path, SCRIPT, CAST)
    path = tmp_path / "cartoon/acting.json"
    path.parent.mkdir()
    path.write_text(json.dumps(cue()), encoding="utf-8")
    assert read_acting(tmp_path, SCRIPT, CAST) == check(cue(), SCRIPT, CAST)
    for text, why in ((json.dumps(cue(do="fly")), "can't 'fly'"), ("{", "acting.json: Expecting")):
        path.write_text(text, encoding="utf-8")
        with pytest.raises(CartoonInputError, match=why):
            read_acting(tmp_path, SCRIPT, CAST)
