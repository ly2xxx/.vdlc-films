"""The drawings: whatever the map says, every text fits its shape and every frame is whole."""

import re
from typing import Any

import pytest

from tests.explain.test_stage_text import check, texts
from tests.explain.test_timeline import LONG, big, planned
from vdlc_explain.lines import FILMS
from vdlc_explain.map import LOOKS, TRAVELLERS
from vdlc_explain.stage import Stage, moments, part_drawn, traveller


def staged(made: dict[str, Any], film: str) -> Stage:
    return Stage(made, planned(made, film))


@pytest.mark.parametrize("film", FILMS)
@pytest.mark.parametrize("stops", [2, 6])
def test_the_fullest_map_fits(film: str, stops: int) -> None:
    stage = staged(big(stops=stops), film)
    for step in range(int(stage.plan["seconds"] / 0.7)):
        check(stage.svg(step * 0.7))
    check(stage.svg(stage.plan["seconds"] + 5))


@pytest.mark.parametrize("change", [{"decisions": []}, {"links": [], "journey": [], "decisions": []}, {"traveller": {}}, {"start": {"read_first": []}}, {"repo": "folder"}, {"purpose": {"text": "It forwards.", "for_whom": ""}}])
@pytest.mark.parametrize("film", FILMS)
def test_a_map_with_less_in_it(change: dict, film: str) -> None:
    stage = staged(big() | change, film)
    for at, _ in moments(stage.plan):
        check(stage.svg(at))


def test_what_each_scene_shows() -> None:
    made = big(stops=2)
    stage = staged(made, "developer")
    seen = {name: texts(stage.svg(at)) for at, name in moments(stage.plan)}
    assert "internationalisation-message-forwarder" in seen["door"] and "internationalised message" in seen["door"]
    assert "Is every translated message allowed" in seen["gate1"] and "a person decides" in seen["gate1"] and "the rules decide" in seen["gate2"]
    assert "somewhere else" in seen["talk1"] and "the bill for every" in seen["talk1"]
    assert "$ python -m pytest -q" in seen["desk"] and "0001-record" in seen["desk"] and "github.com/" in seen["end"]
    assert "Part0.java" in seen["rooms-1"] and "Part0.java" in seen["belt1-1"]
    assert "Part0.java" not in texts(staged(made, "everyone").svg(moments(staged(made, "everyone").plan)[1][0]))


def test_nothing_in_a_label_becomes_a_drawing() -> None:
    made = big(stops=2)
    made["parts"][0]["label"] = made["decisions"][0]["question"] = made["start"]["run"]["text"] = "</text><script>x</script>&"
    for film in FILMS:
        stage = staged(made, film)
        for at, _ in moments(stage.plan):
            assert not list(check(stage.svg(at)).iter("script"))


def test_a_belt_shows_three_machines_at_most() -> None:
    made = big()
    made["decisions"] = []
    stage = staged(made, "everyone")
    belt = stage.plan["scenes"][1]
    most = 0
    for step in range(int((belt["end"] - belt["start"] - 0.6) / 0.4)):
        svg = stage.svg(belt["start"] + 0.3 + step * 0.4).partition('fill="#0e1210"')[0]   # without the caption
        most = max(most, len(re.findall(r"Mmmmmmmm\d", svg)))
    assert 2 <= most <= 3


@pytest.mark.parametrize("look", TRAVELLERS)
def test_every_traveller_changes_with_every_part(look: str) -> None:
    drawn = [traveller(1.0, look, passed, "#ef8b6b") for passed in range(7)]
    assert len(set(drawn)) == 7 and all(check(one) is not None for one in drawn)
    for face in ("smile", "flat", "wide"):
        check(traveller(2.85, look, 1, "#ef8b6b", 0.7, face, walk=True, plead=True))


def test_every_look_of_a_part_differs() -> None:
    part = {"label": "Order page", "outside": False}
    drawn = {look: part_drawn(1.0, part | {"look": look}, "#ef8b6b") for look in (*LOOKS, "castle")}
    assert len(set(drawn.values())) == len(LOOKS) and drawn["castle"] == drawn["machine"]
