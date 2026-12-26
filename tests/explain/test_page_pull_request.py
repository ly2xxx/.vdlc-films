"""The pull request's text: what its owner checks, the unclear first, and what may be replied."""

import pytest

from tests.explain.test_page_readme import NASTY, made, no_markup   # made is the fixture
from vdlc_explain.page import pull_text

__all__ = ["made"]


def test_what_is_unclear_comes_first(made) -> None:
    made["parts"][2]["support"] = "unclear"
    made["left_out"] = ["Robot cook: there is no readable file web/cook.js"]
    asked = pull_text(made, {})
    assert asked.index("The checks is a part of it") < asked.index("9 statements that their quote shows") < asked.index("- What goes in" if "- What goes in" in asked else "- The project:")
    assert "/film" not in asked and "`/map`" in asked
    assert "- Robot cook: there is no readable file web/cook.js" in asked


@pytest.mark.parametrize("change", [{"start": {"read_first": []}}, {"decisions": []}, {"links": [], "journey": [], "decisions": []}, {"traveller": {}}, {"repo": "folder", "commit": ""}])
def test_a_map_with_less_in_it(made, change: dict) -> None:
    text = pull_text(made | change, {})
    assert "## 1. Is this true?" in text and "/film" not in text


def test_the_pull_request_with_both_films(made) -> None:
    films = {"everyone": [{"id": 1, "who": "narrator", "text": "Lunch is hard.", "joke": False}, {"id": 2, "who": "traveller", "text": "I am soup.", "joke": True}],
             "developer": [{"id": 3, "who": "narrator", "text": "Here is the desk.", "joke": False}]}
    text = pull_text(made, films, "https://example.org/stills")
    assert "- **1** Narrator: Lunch is hard." in text and "- **2** An order: I am soup. _(joke)_" in text and "- **3** Narrator: Here is the desk." in text
    assert "**The film for everyone** (6 words)" in text and "`/line 3 new words`" in text and "`/film`" in text and "https://example.org/stills" in text


@pytest.mark.parametrize("nasty", NASTY)
def test_nothing_that_was_written_becomes_markup(made, nasty: str) -> None:
    for part in made["parts"]:
        part["label"] = part["plain"] = nasty
    made["purpose"]["text"] = made["decisions"][0]["question"] = made["traveller"]["name"] = nasty
    made["left_out"] = [nasty]
    no_markup(pull_text(made, {"everyone": [{"id": 1, "who": "traveller", "text": nasty, "joke": True}]}))
