"""The page docs/explain/README.md, from the map alone."""

import re
from typing import Any

import pytest

from tests.explain.test_map_check import MAP
from vdlc_explain.map import check_map
from vdlc_explain.page import code, drawn, page, plain


@pytest.fixture
def made(repository) -> dict[str, Any]:
    found, problems = check_map(MAP, repository(name="lunch"))
    assert not problems
    for entry in (found["purpose"], found["traveller"], *found["parts"], *found["links"], *found["decisions"], *(found["start"][key] for key in ("run", "test", "change_here"))):
        entry["support"] = "yes"
    return {"repo": "ada/lunch-box", "commit": "a1b2c3d4e5", "focus": "", **found}


def test_the_page_answers_in_order(made) -> None:
    text = page(made)
    order = [text.index(part) for part in ("# How lunch-box works", "It orders lunch for a whole office", "It is for people in an office.", "An order goes in: Order page → Order book.", "```mermaid",
                                           "| **Order page** |", "**Is it ten o'clock already?", "The code decides", "Run it: `npm start`", "Test it: `npm test`", "Read first:", "Where a change goes", "| **order** |", "Made from commit")]
    assert order == sorted(order)
    assert "[`store/orders.py:4`](https://github.com/ada/lunch-box/blob/a1b2c3d4e5/store/orders.py#L4)" in text and "[`web`](https://github.com/ada/lunch-box/blob/a1b2c3d4e5/web)" in text
    assert "(?)" not in text and "Left out" not in text


def test_the_diagram(made) -> None:
    text = page(made)
    assert '  in(["an order"]) --> p1' in text and '  p1 ==>|"the finished order"| p2' in text and "  p2 -.- d1" in text and '  d1{"Is it ten o\'clock already?"}' in text and "classDef" not in text
    made["parts"][1] |= {"outside": True, "path": ""}
    text = page(made)
    assert '  p2[/"Order book"/]' in text and "  class p2 outside" in text and "outside this repository" in text


def test_what_is_unclear_or_missing_is_said(made) -> None:
    made["parts"][2]["support"] = "unclear"
    made["left_out"] = ["Robot cook: there is no readable file web/cook.js"]
    text = page(made)
    assert "| **The checks** (?) |" in text and "(?) marks what" in text and "- Robot cook: there is no readable file web/cook.js" in text


@pytest.mark.parametrize("change", [{"start": {"read_first": []}}, {"decisions": []}, {"links": [], "journey": [], "decisions": []}, {"traveller": {}}, {"words": []}, {"focus": "web"}, {"repo": "folder", "commit": ""}])
def test_a_map_with_less_in_it(made, change: dict) -> None:
    text = page(made | change)
    assert "## The parts" in text and ("## Your first day" in text) == ("start" not in change) and ("```mermaid" in text) == ("links" not in change)
    assert ("folder `web` only" in text) == ("focus" in change) and ("https://" in text) == ("repo" not in change)


def no_markup(text: str) -> None:
    """What is neither escaped nor in backticks holds no mark-up of its own and calls nobody."""
    marks = re.sub(r"\\[!-/:-@\[-`{-~]|(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)", "", re.sub(r"(?s)```mermaid.*?```", "", text))
    assert marks.count("</details>") == marks.count("<details>") and "<b>" not in marks and "![" not in marks and not re.search(r"(^|\s)[@#]\w", marks)


NASTY = ['Say "hi" | [x](y) {z} `a` <b> #1', "</details>", "a\\", "**bold** _it_ ~~no~~", "@somebody fixes #12", "![x](http://y)", "]; end; click p1 call x()", "# title", "1. one"]


@pytest.mark.parametrize("nasty", NASTY)
def test_nothing_in_a_label_becomes_markup(made, nasty: str) -> None:
    for part in made["parts"]:
        part |= {"label": nasty, "plain": nasty, "dev": nasty}
    made["purpose"]["text"] = made["decisions"][0]["question"] = made["links"][0]["what"] = made["start"]["run"]["text"] = made["traveller"]["name"] = nasty
    made["left_out"] = [nasty]
    text = page(made)
    rows = [row for row in text.splitlines() if row.startswith("| **") and "shown by" in row]
    assert len(rows) == 3 and all(len(re.findall(r"(?<!\\)\|", row)) == 5 for row in rows)
    no_markup(text)
    for row in text.partition("```mermaid")[2].partition("```")[0].splitlines():
        assert row.count('"') in (0, 2) and "click p1 call x(" not in row


def test_the_three_ways_to_write_text() -> None:
    assert plain("a*b @me #12") == "a\\*b @\u200bme #\u200b12" and code("a `b` | c") == "``a `b` ¦ c``" and code("`x`") == "`` `x` ``" and drawn('a "b"') == "a #34;b#34;"
