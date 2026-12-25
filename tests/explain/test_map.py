"""The map: nothing in it that the code doesn't say."""

import json
from pathlib import Path

import pytest

from tests.explain.test_map_check import MAP, Model, answer, quote
from vdlc_explain import map as mapping
from vdlc_explain.map import claims, map_repo, read_map

FILES = {"files": ["README.md", "web/server.js", "store/orders.py", "nowhere.py"]}


def test_a_good_answer_becomes_the_map(repository) -> None:
    root, model = repository(), Model(FILES, MAP)
    report, clean = map_repo(root, post_json=model)
    made = read_map(root)
    assert clean and len(model.asked) == 3 and not [row for row in report.rows if row.status != "ok"], report.markdown()
    assert list(made) == ["repo", "commit", "focus", "kind", "purpose", "traveller", "parts", "links", "journey", "decisions", "start", "words", "left_out"]
    assert made["parts"][1]["evidence"] == [{"path": "store/orders.py", "quote": "def save(order):", "line": 4}] and made["parts"][1]["support"] == "yes"
    assert [name for name, _, _ in claims(made)] == ["purpose", "traveller", "part:page", "part:store", "part:checks", "link:page>store", "decision:1", "start:run", "start:test", "start:change_here"]
    assert made["journey"] == ["page", "store"] and made["left_out"] == []
    assert "=== store/orders.py" in model.asked[1] and "nowhere.py" not in model.asked[1]


def test_a_quote_that_is_not_there_gets_one_more_try(repository) -> None:
    wrong = answer(traveller={"name": "a cake", "look": "box", "evidence": quote("README.md", "We only ever serve cake.")})
    root, model = repository(), Model(FILES, wrong, MAP)
    assert map_repo(root, post_json=model)[1] and read_map(root)["traveller"]["name"] == "an order"
    assert "does not say \"We only ever serve cake.\"" in model.asked[2]


def test_what_cannot_be_shown_is_left_out_and_said(repository) -> None:
    parts = [*MAP["parts"], {**MAP["parts"][0], "id": "cook", "label": "Robot cook", "evidence": quote("web/cook.js", "function cookEverything()")},
             {**MAP["parts"][0], "id": "cellar", "label": "Cellar", "path": "cellar"}]
    wrong = answer(parts=parts, links=[*MAP["links"], {"from": "store", "to": "cook", "what": "a hungry order", "evidence": quote("store/orders.py", "def save(order):")}], journey=["page", "store", "cook"])
    root = repository()
    report, clean = map_repo(root, post_json=Model(FILES, wrong, wrong))
    made = read_map(root)
    assert clean and [part["id"] for part in made["parts"]] == ["page", "store", "checks"] and made["journey"] == ["page", "store"] and len(made["links"]) == 1
    assert made["left_out"] == ["Robot cook: there is no readable file web/cook.js", "Cellar: there is no file or folder cellar"]
    assert "Robot cook" not in json.dumps(made["parts"]) and "there is no readable file web/cook.js" in report.markdown()


def test_the_second_reading_takes_claims_out(repository) -> None:
    root = repository()
    support = {"part:checks": "unclear", "decision:1": "no", "link:page>store": "no", "start:run": "no"}
    assert map_repo(root, post_json=Model(FILES, MAP, support=support))[1]
    made = read_map(root)
    assert made["decisions"] == [] and made["links"] == [] and made["journey"] == [] and "run" not in made["start"]
    assert made["parts"][2]["support"] == "unclear" and len(made["left_out"]) == 3 and "does not show it" in made["left_out"][0]


def test_two_refused_decisions(repository) -> None:
    three = [{**MAP["decisions"][0], "question": f"Question {n}?"} for n in range(3)]
    root = repository()
    assert map_repo(root, post_json=Model(FILES, answer(decisions=three), support={"decision:1": "no", "decision:2": "no"}))[1]
    assert [one["question"] for one in read_map(root)["decisions"]] == ["Question 2?"]


def test_the_second_reading_sees_the_lines_around_the_quote(repository) -> None:
    root, model = repository(), Model(FILES, MAP)
    map_repo(root, post_json=model)
    assert 'raise TooLate(\\"the kitchen has started\\")' in model.asked[2] and "the finished order" in model.asked[2]


@pytest.mark.parametrize(("change", "why"), [
    ({"purpose": {}}, "what the project is for"),
    ({"parts": MAP["parts"][:2]}, "only 2 of its parts"),
    ({"parts": [{**part, "outside": True} for part in MAP["parts"]], "links": [], "journey": []}, "neither a way through")])
def test_without_the_essentials_there_is_no_guide(repository, change: dict, why: str) -> None:
    root = repository()
    report, clean = map_repo(root, post_json=Model(FILES, answer(**change), answer(**change)))
    assert not clean and why in report.markdown() and not (root / "docs").exists()


def test_a_purpose_that_is_refused_ends_it(repository) -> None:
    root = repository()
    assert not map_repo(root, post_json=Model(FILES, MAP, support={"purpose": "no"}))[1] and not (root / "docs").exists()


def test_a_model_that_does_not_answer(repository) -> None:
    root = repository()
    report, clean = map_repo(root, post_json=Model(OSError("busy"), OSError("busy"), OSError("busy")))
    assert not clean and "busy" in report.markdown()
    assert map_repo(root, post_json=Model("[]", "[]", MAP))[1], "nonsense, then a map"
    assert "=== README.md" in (model := Model({"files": "all"}, MAP)) .asked or map_repo(root, post_json=model)[1] and "=== README.md" in model.asked[1]


def test_a_library_may_have_no_way_through(repository) -> None:
    root = repository()
    assert map_repo(root, post_json=Model(FILES, answer(kind="collection", links=[], journey=[], decisions=[], start={}, words=[])))[1]
    assert read_map(root)["journey"] == [] and read_map(root)["start"] == {"read_first": []}


def test_a_note_changes_the_map_that_is_there(repository) -> None:
    root, model = repository(), Model(FILES, MAP)
    map_repo(root, focus="store", post_json=model)
    assert "The owner of the repository asks" not in model.asked[1]
    again = Model(FILES, answer(traveller={**MAP["traveller"], "name": "a lunch order"}))
    assert map_repo(root, note="Call it a lunch order", post_json=again)[1]
    assert all("Call it a lunch order" in prompt for prompt in again.asked[:2]) and '"name": "an order"' in again.asked[1]
    assert read_map(root)["traveller"]["name"] == "a lunch order" and read_map(root)["focus"] == "store"


def test_the_name_of_the_repository(repository, monkeypatch) -> None:
    root = repository()
    monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)
    assert mapping.repository_name(root) == Path(root).name
    for address in ("https://github.com/ada/lunch-box.git", "git@github.com:ada/lunch-box.git", "https://github.com/ada/lunch-box/"):
        mapping._git(root, "remote", "remove", "origin")
        mapping._git(root, "remote", "add", "origin", address)
        assert mapping.repository_name(root) == "ada/lunch-box"
