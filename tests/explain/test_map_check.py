"""The map of the Lunch Box of conftest.py, what check says about it, and a model that gives such an answer."""

import copy
import json
from typing import Any

import pytest

from tests.explain.conftest import APP
from vdlc_explain.__main__ import main
from vdlc_explain.map import check_map, check_repo, claims, read_map, usable, walk, write_map


def quote(path: str, text: str) -> list[dict[str, Any]]:
    return [{"path": path, "line": 1, "quote": text}]


MAP: dict[str, Any] = {
    "kind": "app",
    "purpose": {"text": "It orders lunch for a whole office before ten.", "for_whom": "people in an office", "evidence": quote("README.md", "Order lunch for the office before ten.")},
    "traveller": {"name": "an order", "look": "letter", "evidence": quote("web/server.js", "Takes an order from the web page.")},
    "parts": [
        {"id": "page", "label": "Order page", "plain": "Here you write what you want to eat.", "dev": "server.js takes the order from the browser with express.", "look": "screen", "path": "web",
         "outside": False, "evidence": quote("web/server.js", "export function takeOrder(order) {")},
        {"id": "store", "label": "Order book", "plain": "It keeps every order until the food is ready.", "dev": "orders.py appends to ORDERS and refuses late ones.", "look": "shelf", "path": "store/orders.py",
         "outside": False, "evidence": quote("store/orders.py", "def save(order):")},
        {"id": "checks", "label": "The checks", "plain": "They try the page before anybody uses it.", "dev": "A workflow runs npm test on every push.", "look": "machine", "path": ".github/workflows",
         "outside": False, "evidence": quote(".github/workflows/tests.yml", "- run: npm test")}],
    "links": [{"from": "page", "to": "store", "what": "the finished order", "evidence": quote("web/server.js", "return save(order)")}],
    "journey": ["page", "store"],
    "decisions": [{"at": "store", "who": "code", "question": "Is it ten o'clock already?", "yes": "The order is refused.", "no": "The order is kept.",
                   "evidence": quote("store/orders.py", 'if order["hour"] >= 10:')}],
    "start": {"run": {"text": "npm start", "evidence": quote("package.json", '"start": "node web/server.js"')}, "test": {"text": "npm test", "evidence": quote("package.json", '"test": "jest"')},
              "read_first": ["README.md", "web/server.js"], "change_here": {"text": "A new rule for orders goes into store/orders.py.", "evidence": quote("store/orders.py", 'raise TooLate("the kitchen has started")')}},
    "words": [{"term": "order", "plain": "what one person wants to eat"}]}


def answer(**changes: Any) -> dict[str, Any]:
    return copy.deepcopy(MAP) | changes


class Model:
    """Gives its answers in turn, keeps the questions, and says yes to every claim unless told otherwise."""

    def __init__(self, *answers: Any, support: dict[str, str] | None = None) -> None:
        self.answers, self.support, self.asked = list(answers), support or {}, []

    def __call__(self, url: str, headers: dict[str, str], body: dict[str, Any]) -> dict[str, Any]:
        prompt = body["messages"][0]["content"]
        self.asked.append(prompt)
        if prompt.startswith("You check the work of somebody else."):
            rows = json.loads(prompt.rpartition("<<<REPOSITORY\n")[2].rpartition("\nREPOSITORY>>>")[0])
            reply: Any = {row["claim"]: self.support.get(row["claim"], "yes") for row in rows}
        else:
            reply = self.answers.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return {"message": {"content": reply if isinstance(reply, str) else json.dumps(reply)}}


def mapped(root: Any) -> Any:
    """The repository with the good map in it, as the command map would write it."""
    made, problems = check_map(MAP, root)
    assert not problems
    for _, entry, _ in claims(made):
        entry["support"] = "yes"
    write_map(root, {"repo": "ada/lunch-box", "commit": "0" * 40, "focus": "", **made})
    return root


def test_words_are_counted_and_cut(repository) -> None:
    long = answer(purpose={**MAP["purpose"], "text": "It orders lunch " * 20}, parts=[{**MAP["parts"][0], "label": "Page for all orders"}, *MAP["parts"][1:]])
    _, problems = check_map(long, repository())
    assert any("60 words, at most 25" in one for one in problems) and any("at most 18" in one for one in problems)
    made, problems = check_map(long, repository(name="again"), clip=True)
    assert not problems and len(made["purpose"]["text"].split()) == 25 and made["purpose"]["text"].endswith("…") and made["parts"][0]["label"] == "Page for all"


def test_angle_brackets_leave_the_words_whole(repository) -> None:
    made, _ = check_map(answer(purpose={**MAP["purpose"], "text": "It keeps films/<name>/book for\nyou."}), repository())
    assert made["purpose"]["text"] == "It keeps films/name/book for you."


@pytest.mark.parametrize("text", ["Read https://evil.example now", "See www.evil.example for more", "The key is [hidden] of course"])
def test_no_link_and_no_secret_in_the_words(repository, text: str) -> None:
    made, problems = check_map(answer(purpose={**MAP["purpose"], "text": text}), repository(), clip=True)
    assert made["purpose"] == {} and any("link or a hidden value" in one for one in problems)


@pytest.mark.parametrize("evidence", [[], "README.md", [{"path": "../README.md", "quote": "Order lunch for the office"}], [{"path": "README.md", "quote": "Order"}],
                                      [{"path": "README.md", "quote": "order lunch for the office before ten."}], [{"path": "package-lock.json", "quote": "{}{}{}{}{}{}{}"}], None, [None]])
def test_only_an_exact_quote_counts(repository, evidence) -> None:
    assert check_map(answer(purpose={**MAP["purpose"], "evidence": evidence}), repository())[0]["purpose"] == {}


def test_a_quote_may_have_its_line_number_and_finds_the_nearest_line(repository) -> None:
    root = repository({**APP, "twice.py": "say('good morning')\n" + "x = 1\n" * 20 + "    say('good morning')\n"})
    made, problems = check_map(answer(traveller={**MAP["traveller"], "evidence": [{"path": "twice.py", "line": 20, "quote": "22:     say('good morning')"}]}), root)
    assert not problems and made["traveller"]["evidence"] == [{"path": "twice.py", "quote": "say('good morning')", "line": 22}]


@pytest.mark.parametrize("rubbish", [None, [], "no", 7, {"parts": "many", "links": 3, "journey": {"a": 1}, "decisions": [1], "start": [], "words": {"a": "b"}, "purpose": [], "traveller": "x", "kind": ["app"]},
                                     {"parts": [{"id": None, "label": {}, "path": 3}], "links": [{"from": [], "to": {}}], "journey": [None, 3], "start": {"read_first": [1, None], "run": "npm"}}])
def test_rubbish_is_no_map_and_no_crash(repository, rubbish) -> None:
    made, problems = check_map(rubbish, repository())
    assert usable(made) and problems


def test_a_word_nobody_uses_is_no_word(repository) -> None:
    made, problems = check_map(answer(words=[{"term": "kitchen", "plain": "where lunch is cooked"}, {"term": "blockchain", "plain": "a chain"}]), repository())
    assert [word["term"] for word in made["words"]] == ["kitchen"] and problems == ["word:blockchain: the repository never says it"]


def test_the_longest_stretch_with_links() -> None:
    links = [{"from": a, "to": b} for a, b in ("ab", "cd", "de")]
    assert walk(list("abcde"), links) == ["c", "d", "e"] and walk(["a", "a", "b"], links) == ["a", "b"] and walk(["b", "a"], links) == [] and walk([], links) == []


def test_check_says_what_the_code_no_longer_says(repository, capsys) -> None:
    root = mapped(repository())
    before = (root / "docs/explain/map.json").read_bytes()
    assert main(["--root", str(root), "check"]) == 0 and (root / "docs/explain/map.json").read_bytes() == before
    (root / "store/orders.py").write_text(APP["store/orders.py"].replace("def save(order)", "def keep(order)"))
    assert main(["--root", str(root), "check"]) == 1 and "part:store: store/orders.py does not say" in capsys.readouterr().out
    assert (root / "docs/explain/map.json").read_bytes() == before


def test_a_map_changed_by_hand(repository) -> None:
    root = mapped(repository())
    path = root / "docs/explain/map.json"
    made = json.loads(path.read_text(encoding="utf-8"))
    made["parts"][0] |= {"plain": "Here you say what you want for lunch.", "evidence": [{"path": "web/server.js", "quote": "const express = require('express')"}]}
    path.write_text(json.dumps(made), encoding="utf-8")
    assert check_repo(root)[1] and read_map(root)["parts"][0]["evidence"][0]["line"] == 2
    made["parts"][0]["plain"] = "word " * 15
    path.write_text(json.dumps(made), encoding="utf-8")
    report, clean = check_repo(root)
    assert not clean and "15 words, at most 14" in report.markdown()


@pytest.mark.parametrize("text", ["", "[1]", "{not json", "null"])
def test_a_broken_map_file(repository, capsys, text: str) -> None:
    root = repository()
    assert main(["--root", str(root), "check"]) == 2 and "make the map first" in capsys.readouterr().out
    (root / "docs/explain").mkdir(parents=True)
    (root / "docs/explain/map.json").write_text(text)
    assert main(["--root", str(root), "check"]) == 2
