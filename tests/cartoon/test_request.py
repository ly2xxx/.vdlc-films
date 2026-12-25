"""What a run is asked to do: the fields, an issue, and a reply from somebody who may write here."""

import json
from pathlib import Path
from typing import Any

import pytest

from vdlc_cartoon.__main__ import main
from vdlc_cartoon.book import CartoonInputError
from vdlc_cartoon.request import output, read_reply, read_request

PULL = {"number": 7, "state": "open", "head": {"ref": "cartoon/002-field-snail", "repo": {"full_name": "y/studio"}}}


def comment(body: Any, who: str = "OWNER") -> dict[str, Any]:
    return {"repository": {"full_name": "y/studio"}, "issue": {"number": 7}, "comment": {"body": body, "author_association": who}}


@pytest.mark.parametrize(("text", "found"), [
    ("/film", ("film", "")), ("/film please\r\n", ("film", "")), ("/acting", ("acting", "")), (" /lines make Mum\nfunnier ", ("lines", "make Mum\nfunnier")),
    ("/line 3 Hi.\r\n/line 4 drop", ("line", "/line 3 Hi.\n/line 4 drop")), ("/linesman", None), ("/films", None), ("Nice! /film", None), ("", None)])
def test_the_replies(text: str, found: tuple[str, str] | None) -> None:
    assert read_reply(text) == found


SIGNED = "\n\n---\n_Sent from somewhere_"


@pytest.mark.parametrize("text", ["/line 1 Hi.\n/line 2 drop", "/line 1 Wait --- what?", "/lines make Mum funnier", "/film", "/acting"])
def test_a_signature_is_no_part_of_a_reply(text: str) -> None:
    assert read_reply(text + SIGNED) == read_reply(text) and "Sent" not in str(read_reply(text + SIGNED))
    assert read_reply((text + SIGNED).replace("\n", "\r\n")) == read_reply(text)


def test_lines_without_a_wish_says_what_is_missing() -> None:
    with pytest.raises(CartoonInputError, match="what to change after /lines"):
        read_reply("/lines  ")
    with pytest.raises(CartoonInputError, match="what to change after /lines"):
        read_reply("/lines" + SIGNED)


def test_a_reply_on_the_cartoons_pull_request() -> None:
    assert read_request(comment("/line 3 Hi."), {}, PULL) == {"do": "line", "film": "002-field-snail", "words": "/line 3 Hi.", "number": "7"}


@pytest.mark.parametrize(("event", "pull"), [
    (comment("/film", "CONTRIBUTOR"), PULL), (comment("/film", "NONE"), PULL), (comment("Lovely"), PULL), (comment(None), PULL), (comment("/film"), None),
    (comment("/film"), PULL | {"head": {"ref": "vdlc/002-field-snail", "repo": {"full_name": "y/studio"}}}),
    (comment("/film"), PULL | {"head": {"ref": "cartoon/002-field-snail", "repo": {"full_name": "stranger/studio"}}}),
    (comment("/film"), PULL | {"head": {"ref": "cartoon/002-field-snail", "repo": None}})])
def test_a_stranger_another_pull_request_and_a_fork_are_not_heard(event: dict[str, Any], pull: dict[str, Any] | None) -> None:
    assert read_request(event, {}, pull)["do"] == "nothing"


def test_a_closed_pull_request_says_so() -> None:
    with pytest.raises(CartoonInputError, match="closed"):
        read_request(comment("/film"), {}, PULL | {"state": "closed"})


def test_an_issue_names_the_film() -> None:
    event = {"issue": {"number": 9, "body": "Please.\r\n  film: films/002-field-snail \r\nThanks"}}
    assert read_request(event, {}) == {"do": "lines", "film": "002-field-snail", "words": "", "number": "9"}
    with pytest.raises(CartoonInputError, match="film: 002-field-snail"):
        read_request({"issue": {"number": 9, "body": None}}, {})


def test_run_workflow() -> None:
    assert read_request({}, {"film": " 002-field-snail ", "note": "more\nsnail"}) == {
        "do": "lines", "film": "002-field-snail", "words": "more snail", "number": ""}
    assert read_request({}, {"film": "002-field-snail", "step": "film", "note": "x"})["words"] == ""
    for fields in ({"film": "../secrets"}, {"film": "a b"}, {"film": ".git"}, {"film": ""}, {"film": "a", "step": "post"}, {"film": "$(id)"}):
        with pytest.raises(CartoonInputError):
            read_request({}, fields)


def test_the_answer_reaches_the_next_jobs_whatever_it_holds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "event.json").write_text(json.dumps(comment("/line 1 a\ndo=film\n/line 2 b")), encoding="utf-8")
    (tmp_path / "pull.json").write_text(json.dumps(PULL), encoding="utf-8")
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(tmp_path / "event.json"))
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "out"))
    assert main(["request", "--pull", str(tmp_path / "pull.json")]) == 0
    rows = (tmp_path / "out").read_text(encoding="utf-8").splitlines()
    found, row = {}, 0
    while row < len(rows):   # as GitHub reads it
        key, end = rows[row].split("<<")
        stop = rows.index(end, row + 1)
        found[key], row = "\n".join(rows[row + 1:stop]), stop + 1
    assert found == {"do": "line", "film": "002-field-snail", "words": "/line 1 a\ndo=film\n/line 2 b", "number": "7"}


def test_the_reason_of_a_failure_is_an_output(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "out"))
    assert main(["cast", str(tmp_path / "nothing")]) == 2 and "problem<<" in (tmp_path / "out").read_text(encoding="utf-8")
    monkeypatch.delenv("GITHUB_OUTPUT")
    output({"a": "b"})   # on somebody's own computer: nothing to write to
