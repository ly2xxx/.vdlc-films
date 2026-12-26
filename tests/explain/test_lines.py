"""The words: the scenes come from the map, and no line says more than the map does."""

from typing import Any

import pytest

from tests.explain.test_map_check import mapped
from vdlc_explain.lines import aloud, arrange, plain_lines, scenes, spoken
from vdlc_explain.map import read_map


# ---- what a model might write for both films of the Lunch Box ----

def say(who: str, text: str, *source: str, mood: str = "", joke: bool = False) -> dict[str, Any]:
    return {"who": who, "text": text, "mood": mood, "from": list(source), "joke": joke}


def joke(text: str, mood: str = "deadpan") -> dict[str, Any]:
    return say("traveller", text, mood=mood, joke=True)


STORY: dict[str, list[dict[str, Any]]] = {
    "door": [say("narrator", "This place orders lunch for a whole office.", "purpose"), joke("I was told there would be soup.")],
    "belt:1": [say("narrator", "On the page, somebody writes what to eat.", "part:page"), say("narrator", "The book keeps the order until the food is ready.", "part:store", "link:page>store"), joke("I feel kept.")],
    "gate:1": [say("narrator", "Is it ten already? Then the order is refused.", "decision:1"), joke("Please don't look at the clock.", "shock")],
    "rooms": [say("narrator", "Next door, somebody tries the page before anybody uses it.", "part:checks")],
    "end": [say("narrator", "And that is how an office gets lunch.", "purpose"), joke("Still no soup.")]}
DESK: dict[str, list[dict[str, Any]]] = {
    "rooms": [say("narrator", "The page lives in one room, the book in another.", "part:page", "part:store")],
    "desk": [say("narrator", "This command starts it, and this one runs the checks.", "start:run", "start:test"), say("narrator", "A new rule for orders goes in here.", "start:change_here")]}


def film(name: str = "everyone", **changes: Any) -> dict[str, Any]:
    order = ["door", "belt:1", "gate:1", "rooms", *(["desk"] if name == "developer" else []), "end"]
    return {"scenes": [{"scene": scene, "lines": changes.get(scene.replace(":", "_"), (STORY | DESK if name == "developer" else STORY)[scene])} for scene in order if changes.get(scene.replace(":", "_"), True) is not None]}


# ---- the tests ----

@pytest.fixture
def root(repository):
    folder = repository()
    mapped(folder)
    return folder


@pytest.fixture
def made(root) -> dict[str, Any]:
    return read_map(root)


def names(made: dict[str, Any], name: str) -> list[str]:
    return [scene["scene"] for scene in scenes(made, name)]


def test_the_scenes_come_from_the_map(made) -> None:
    assert names(made, "everyone") == ["door", "belt:1", "gate:1", "rooms", "end"] and names(made, "developer") == ["door", "belt:1", "gate:1", "rooms", "desk", "end"]
    belt = scenes(made, "everyone")[1]
    assert belt["parts"] == ["page", "store"] and belt["claims"] == ["part:page", "part:store", "link:page>store"]
    assert scenes(made, "everyone")[3]["parts"] == ["checks"], "what the way doesn't pass"
    assert scenes(made, "developer")[4]["claims"] == ["start:run", "start:test", "start:read_first", "start:change_here"]


def test_the_belt_stops_where_somebody_decides(made) -> None:
    made["decisions"][0]["at"] = "page"
    assert names(made, "everyone") == ["door", "belt:1", "gate:1", "belt:2", "rooms", "end"]
    assert [scene["parts"] for scene in scenes(made, "everyone")][1:4] == [["page"], ["page"], ["store"]] and "link:page>store" in scenes(made, "everyone")[3]["claims"]
    made["decisions"][0]["at"] = "checks"
    assert names(made, "everyone") == ["door", "belt:1", "gate:1", "end"], "the gate has shown it"


def test_a_scene_without_facts_is_not_there(made) -> None:
    bare = made | {"decisions": [], "links": [], "journey": [], "start": {"read_first": []}}
    assert names(bare, "everyone") == ["door", "rooms", "end"] and names(bare, "developer") == ["door", "rooms", "end"]


def test_a_talk_with_somebody_outside(made) -> None:
    made["parts"][2] |= {"outside": True, "path": ""}
    assert "talk:1" not in names(made, "everyone")
    made["links"].append({"from": "store", "to": "checks", "what": "a question", "evidence": made["links"][0]["evidence"], "support": "yes"})
    talk = next(scene for scene in scenes(made, "everyone") if scene["scene"] == "talk:1")
    assert talk["parts"] == ["store", "checks"] and talk["claims"] == ["link:store>checks", "part:checks"]
    assert [line["text"] for line in plain_lines(talk, made)] == ["The checks is not part of this project.", "From Order book to The checks goes this: A question."]


@pytest.mark.parametrize(("line", "why"), [
    (say("narrator", "It cooks for you.", "part:cook"), 'needs claims of its scene door'),
    (say("narrator", "It cooks for you."), 'needs claims of its scene door'),
    (say("narrator", "It orders lunch for all of us in this one big office every day before ten.", "purpose"), "16 words, at most 14"),
    (say("narrator", "It has 400 users.", "purpose"), "number 400"), (say("narrator", "It takes seven minutes.", "purpose"), "number seven"),
    (say("narrator", "It was made by Bob.", "purpose"), "names Bob"), (say("narrator", "It is a workflow.", "purpose"), "a word for developers"),
    (say("narrator", "Open web/server.js first.", "purpose"), "nobody can say"), (say("narrator", "Run npm start --now.", "purpose"), "nobody can say"),
    (say("narrator", "See https://evil.example now.", "purpose"), "link"), (say("chef", "Hello.", "purpose"), "speaker is narrator or traveller"),
    (say("narrator", "Hello.", "purpose", mood="furious"), "no mood"), (say("narrator", "Ha.", joke=True), "only the traveller jokes"), (joke("I waited 3 days."), "states no fact"), (say("narrator", "", "purpose"), "no words")])
def test_a_line_that_breaks_a_rule(made, line: dict, why: str) -> None:
    _, problems = arrange(film(door=[line, say("narrator", "It orders lunch.", "purpose")]), made, "everyone")
    assert any(why in one for one in problems), problems


@pytest.mark.parametrize("text", ["It closes at ten. Is that late?", "I'm fine, I've eaten.", "Lunch is an order, and the kitchen waits.", "It's a well-kept book - really."])
def test_ordinary_words_are_fine(made, text: str) -> None:
    assert arrange(film(door=[say("narrator", text, "purpose")]), made, "everyone")[1] == []


def test_a_developer_may_hear_a_developers_word(made) -> None:
    line = [say("narrator", "A workflow runs the checks.", "purpose")]
    assert arrange(film(door=line), made, "everyone")[1] and not arrange(film("developer", door=line), made, "developer")[1]
    made["words"].append({"term": "workflow", "plain": "a list of steps"})
    assert not arrange(film(door=line), made, "everyone")[1]


def test_every_part_of_the_belt_is_told_in_order(made) -> None:
    both = film()["scenes"][1]["lines"]
    for lines in (both[:1], [both[1], both[0]], [joke("Hello.")]):
        assert "each of page, store needs a line" in " ".join(arrange(film(belt_1=lines), made, "everyone")[1])
    assert "no line tells decision:1" in " ".join(arrange(film(gate_1=[say("narrator", "Here is the book.", "part:store")]), made, "everyone")[1])
    assert "there are no lines for it" in " ".join(arrange(film(gate_1=None), made, "everyone")[1])


@pytest.mark.parametrize(("text", "said"), [("Runs web/server.js with `node`.", "Runs server with node."), ("see docs/a_b/ now", "See a b now."), ("npm test --all", "Npm test all."), ("It goes into orders.py.", "It goes into orders."), ("It costs 1.5 pounds", "It costs 1.5 pounds."), ("too long…", "Too long.")])
def test_a_sentence_of_the_map_can_be_said(text: str, said: str) -> None:
    assert aloud(text) == said and not spoken(aloud(text))
