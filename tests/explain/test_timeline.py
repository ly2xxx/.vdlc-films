"""When everything happens: scenes, lines, captions and sounds follow the words."""

from typing import Any

import pytest

from vdlc_explain.lines import FILMS, plain_lines, scenes
from vdlc_explain.map import LOOKS
from vdlc_explain.timeline import CAPTION, phrases, silent, timeline

LONG = "Wwwwwwww Mmmmmmmmm"   # 18 of the widest letters


def big(traveller: str = "page", stops: int = 6) -> dict[str, Any]:
    """The fullest map there may be: the longest words, every look, six stops, three decisions, somebody outside."""

    def said(**more: Any) -> dict[str, Any]:
        return {**more, "evidence": [{"path": "a.py", "quote": "x = 1  # a quote", "line": 1}], "support": "yes"}
    parts = [said(id=f"p{n}", label=f"{LONG[:-1]}{n}", plain="It takes everything that arrives, looks at it twice, and then sends it on.",
                  dev="extraordinarily_long_function_name() reads configuration/settings.production.yaml and hands every single one of the waiting messages over to InternationalisationManager in the background without asking anybody first.",
                  look=LOOKS[n % len(LOOKS)], path=f"packages/internationalisation/src/main/java/org/example/components/Part{n}.java", outside=False) for n in range(7)]
    parts.append(said(id="away", label="Payment Providers!", plain="It counts the money somewhere else.", dev="An outside service.", look="cloud", path="", outside=True))
    way = [f"p{n}" for n in range(stops)]
    links = [said(**{"from": a, "to": b}, what="every one of the finished and translated messages") for a, b in zip(way, way[1:])] + [said(**{"from": way[-1], "to": "away"}, what="the bill for every one of the messages")]
    decisions = [said(at=way[min(n * 2, stops - 1)], who=("person", "code")[n % 2], question="Is every translated message allowed to leave the building tonight?", yes="It is sent on to the international department immediately.",
                      no="It is returned with a disappointed explanatory letter.") for n in range(3)]
    return {"repo": "an-organisation-with-a-long-name/internationalisation-message-forwarder", "commit": "a1b2c3d", "focus": "", "kind": "app",
            "purpose": said(text="It forwards messages.", for_whom="international companies with very many different departments"), "traveller": said(name="internationalised message", look=traveller),
            "parts": parts, "links": links, "journey": way, "decisions": decisions,
            "start": {"run": said(text="docker compose --file deploy/docker-compose.production.yaml up --build --detach forwarder"), "test": said(text="python -m pytest -q"),
                      "read_first": ["docs/architecture/decisions/0001-record-architecture-decisions.md", "packages/internationalisation/README.md", "deploy/README.md"],
                      "change_here": said(text="A new language goes into packages/internationalisation/src/main/resources/languages.yaml, and into the list of the tests beside it."),
                      "rule": said(text="Nobody pushes to main, everybody opens a pull request, and two people from other departments have to read all of it first.")},
            "words": [], "left_out": []}


def planned(made: dict[str, Any], film: str) -> dict[str, Any]:
    lines = [line for scene in scenes(made, film) for line in plain_lines(scene, made)]
    for number, line in enumerate(lines, 1):
        line["id"] = number
    return timeline(made, film, lines, silent(lines))


def test_captions_are_short_phrases() -> None:
    text = "The book keeps every order safely on its shelf, until the food for the whole office is ready."
    rows = phrases(text)
    assert " ".join(rows) == text and all(len(row) <= CAPTION for row in rows) and rows[0].endswith("shelf,") is False and len(rows[-1].split()) > 1
    assert phrases("Well, rude.") == ["Well, rude."] and phrases("x" * 90) == ["x" * 90]


@pytest.mark.parametrize("name", FILMS)
@pytest.mark.parametrize("stops", [1, 3, 6])
def test_the_timeline_follows_the_words(name: str, stops: int) -> None:
    plan = planned(big(stops=stops), name)
    assert [scene["scene"] for scene in plan["scenes"]] == [scene["scene"] for scene in scenes(big(stops=stops), name)]
    assert plan["frames"] == round(plan["seconds"] * 24)
    for before, after in zip(plan["scenes"], plan["scenes"][1:]):
        assert before["end"] == after["start"]
    for before, after in zip(plan["lines"], plan["lines"][1:]):
        assert before["end"] <= after["start"]
    for scene in plan["scenes"]:
        mine = [line for line in plan["lines"] if line["scene"] == scene["scene"]]
        assert scene["start"] < mine[0]["start"] and mine[-1]["end"] < scene["open"] < scene["end"]
        assert all(mine[0]["start"] <= at <= mine[-1]["end"] for at in scene["cues"].values())
    assert all(0 <= one["at"] <= plan["seconds"] for one in plan["sounds"]) and plan["sounds"] == sorted(plan["sounds"], key=lambda one: one["at"])
    assert all(one["start"] < one["end"] for one in plan["captions"])


def test_a_silent_line_takes_as_long_as_its_words() -> None:
    lines = [{"id": 1, "text": "Hello."}, {"id": 2, "text": "This one is a good deal longer. It has two sentences."}]
    took = silent(lines)
    assert 0 < took["1"]["seconds"] < took["2"]["seconds"] and [part["text"] for part in took["2"]["parts"]] == ["This one is a good deal longer.", "It has two sentences."]
