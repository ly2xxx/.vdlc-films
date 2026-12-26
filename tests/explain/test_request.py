"""What a run is asked to do: the fields, an issue, a reply from somebody who may write here, and what is refused."""

from pathlib import Path
from typing import Any

import pytest

from vdlc_explain.request import read_reply, read_request, refuse
from vdlc_explain.scan import ExplainInputError

PULL = {"number": 7, "state": "open", "head": {"ref": "explain/guide", "repo": {"full_name": "ada/lunch-box"}}}
PUBLIC = {"full_name": "ada/lunch-box", "private": False}


def comment(body: Any, who: str = "OWNER") -> dict[str, Any]:
    return {"repository": PUBLIC, "issue": {"number": 7, "body": "focus: x"}, "comment": {"body": body, "author_association": who}}


def issue(body: Any) -> dict[str, Any]:
    return {"repository": PUBLIC, "issue": {"number": 3, "body": body}}


@pytest.mark.parametrize(("text", "found"), [
    ("/film", ("film", "")), ("/film please\r\n", ("film", "")), ("/map", ("map", "")), ("/map the store is\nno database ", ("map", "the store is\nno database")),
    (" /lines more jokes", ("lines", "more jokes")), ("/line 3 Hi.\r\n/line 4 drop", ("line", "/line 3 Hi.\n/line 4 drop")), ("/line 3 Hi.\n\n---\n_Sent from somewhere_", ("line", "/line 3 Hi.")),
    ("/line 1 Wait --- what?", ("line", "/line 1 Wait --- what?")), ("/mapping", None), ("/films", None), ("Nice! /film", None), ("", None)])
def test_the_replies(text: str, found: tuple[str, str] | None) -> None:
    assert read_reply(text) == found


def test_lines_without_a_wish_says_what_is_missing() -> None:
    with pytest.raises(ExplainInputError, match="what to change after /lines"):
        read_reply("/lines  ")


def test_a_reply_on_the_guides_pull_request() -> None:
    assert read_request(comment("/line 3 Hi."), {}, PULL) == {"do": "line", "words": "/line 3 Hi.", "focus": "", "for": "", "number": "7"}


@pytest.mark.parametrize(("event", "pull"), [
    (comment("/film", "CONTRIBUTOR"), PULL), (comment("/film", "NONE"), PULL), (comment("Lovely"), PULL), (comment(None), PULL), (comment("/film"), None),
    (comment("/film"), PULL | {"head": {"ref": "cartoon/002-field-snail", "repo": {"full_name": "ada/lunch-box"}}}),
    (comment("/film"), PULL | {"head": {"ref": "explain/guide", "repo": {"full_name": "stranger/lunch-box"}}}),
    (comment("/film"), PULL | {"head": {"ref": "explain/guide", "repo": None}}), (comment("/lines", "NONE"), PULL)])
def test_a_stranger_another_pull_request_and_a_fork_are_not_heard(event: dict[str, Any], pull: dict[str, Any] | None) -> None:
    assert read_request(event, {}, pull)["do"] == "nothing"


def test_a_closed_pull_request_says_so() -> None:
    with pytest.raises(ExplainInputError, match="closed"):
        read_request(comment("/film"), {}, PULL | {"state": "closed"})


@pytest.mark.parametrize(("body", "focus", "whom"), [
    (None, "", "both"), ("", "", "both"), ("Please explain this.", "", "both"), ("focus: src/server\r\nfor: everyone\r\n", "src/server", "everyone"),
    ("For: Developers", "", "developer"), ("focus: `web`", "web", "both"), ("focus:\nfor:", "", "both")])
def test_an_issue_may_be_empty(body: Any, focus: str, whom: str) -> None:
    assert read_request(issue(body), {}) == {"do": "start", "words": "", "focus": focus, "for": whom, "number": "3"}


def test_the_fields_of_run_workflow() -> None:
    assert read_request({"repository": PUBLIC, "inputs": {}}, {"focus": " web ", "for": "everyone"}) == {"do": "start", "words": "", "focus": "web", "for": "everyone", "number": ""}
    with pytest.raises(ExplainInputError, match="both, everyone, developer"):
        read_request(issue("for: my cat"), {})


def test_private_code_is_refused_until_its_owner_allows_it(tmp_path: Path) -> None:
    for repository in ({"private": True}, {}, None):
        assert "private-ok: true" in refuse({"repository": repository}, False, tmp_path)
        assert not refuse({"repository": repository}, True, tmp_path)
    assert not refuse({"repository": PUBLIC}, False, tmp_path)


def test_somebody_elses_folder_is_left_alone(tmp_path: Path) -> None:
    folder = tmp_path / "docs/explain"
    folder.mkdir(parents=True)
    assert not refuse({"repository": PUBLIC}, False, tmp_path)   # empty
    (folder / "how.md").write_text("mine")
    assert "docs/explain is there already" in refuse({"repository": PUBLIC}, False, tmp_path)
    (folder / "map.json").write_text("{}")
    assert not refuse({"repository": PUBLIC}, False, tmp_path)
