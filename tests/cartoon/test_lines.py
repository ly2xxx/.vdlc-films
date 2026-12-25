"""The film's words: the book word for word, the added lines within their rules, and the author's replies."""

import copy
import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from vdlc_cartoon.__main__ import main
from vdlc_cartoon.book import CartoonInputError, read_book
from vdlc_cartoon.cast import build, cast_film
from vdlc_cartoon.lines import (LinesError, arrange, book_lines, edit, edits, lines_film, lines_prompt, plain_lines, read_script,
                                seconds, sentences, show)

STUDIO = Path(__file__).parent / "studio"
BOOK = read_book(STUDIO / "films/002-field-snail")
CAST = build(BOOK, STUDIO)
WHO = {said: name for name, voice in CAST["voices"].items() for said in voice["speakers"]}


def new(who: str, text: str, mood: str = "") -> dict[str, str]:
    return {"who": who, "text": text, "mood": mood}


def plain() -> dict[str, Any]:
    """An answer with the book's lines only."""
    own = book_lines(BOOK, WHO)
    return {"panels": [{"id": panel["id"], "lines": [{"say": line["ref"]} for line in own if line["panel"] == panel["id"]]}
                       for panel in BOOK["panels"]]}


def panel(reply: dict[str, Any], name: str) -> list[dict[str, Any]]:
    return next(entry for entry in reply["panels"] if entry["id"] == name)["lines"]


def version_b() -> dict[str, Any]:
    """The test that Yang chose on Dec 25, 2026: ten added lines in the last scene, and a book line that moves."""
    reply = plain()
    panel(reply, "4-p1")[:] = [
        {"say": "4-p1.n1"}, new("sister", "Mum's coming! Act normal.", "shock"),
        new("brother", "Normal? You had fangs a minute ago.", "deadpan"), {"say": "4-p1.n2"},
        new("mum", "Why is it so quiet in there?"), new("brother", "We're cleaning, Mum!", "happy"),
        new("mum", "Cleaning? Now I'm worried.", "deadpan")]
    panel(reply, "4-p2")[:] = [
        {"say": "4-p2.n1"}, new("field-snail", "Ooh. Is that free?", "happy"), new("brother", "Completely free.", "deadpan"),
        {"say": "4-p3.d1", "mood": "shock"}]
    panel(reply, "4-p3")[:] = [
        {"say": "4-p3.n1"}, {"say": "4-p3.n2"}, new("field-snail", "That was a trick!", "shock"), {"say": "4-p3.d2"},
        {"say": "4-p3.n3"}, new("Mum", "Who's hungry? I found some snails!", "happy"), new("brother+sister", "No!", "shock")]
    return reply


def test_version_b_passes_and_keeps_every_word_of_the_book() -> None:
    lines = arrange(version_b(), BOOK, CAST, [])
    assert sum(line["added"] for line in lines) == 10
    own = [line for line in lines if not line["added"]]
    assert " ".join(line["text"] for line in own if line["who"] == "narrator") == " ".join(entry["narration"] for entry in BOOK["panels"])
    assert sorted(line["text"] for line in own if line["who"] != "narrator") == sorted(
        line["text"] for entry in BOOK["panels"] for line in entry["lines"])
    assert [(line["id"], line["who"], line["text"]) for line in lines if line["panel"] == "4-p3"][:2] == [
        ("4-p3-1", "narrator", "The lid clicks shut. The creature curls inside the glass."), ("4-p3-2", "field-snail", "That was a trick!")]
    assert next(line for line in lines if line["text"] == "Seal it in!") == {
        "id": "4-p2-4", "panel": "4-p2", "who": "brother", "text": "Seal it in!", "mood": "shock", "added": False}
    assert seconds(lines) / seconds(own) < 1.6


def test_the_narration_is_cut_between_sentences_only() -> None:
    assert sentences("She waits… Then “Run!” he says. It costs $3.50 a day. OK?") == [
        "She waits…", "Then “Run!” he says.", "It costs $3.50 a day.", "OK?"]
    for entry in BOOK["panels"]:
        assert " ".join(sentences(entry["narration"])) == entry["narration"]


def broken(change: Any) -> dict[str, Any]:
    reply = version_b()
    change(reply)
    return reply


@pytest.mark.parametrize(("change", "why"), [
    (lambda r: r.pop("panels"), 'needs "panels"'),
    (lambda r: r["panels"].reverse(), "every panel once, in the book's order"),
    (lambda r: panel(r, "1-p1").pop(), "missing"),
    (lambda r: panel(r, "1-p1").append({"say": "1-p1.n1"}), "used twice"),
    (lambda r: panel(r, "1-p1").append({"say": ["1-p1.n1"]}), "is not a line of the book"),
    (lambda r: panel(r, "1-p1").append(panel(r, "4-p1").pop(0)), "must stay in its picture"),
    (lambda r: panel(r, "1-p1").append(panel(r, "4-p2").pop()), "must stay in its scene"),
    (lambda r: panel(r, "4-p3").insert(0, panel(r, "4-p3").pop(1)), "out of order"),
    (lambda r: panel(r, "1-p1").append(new("sister", "Hi.", "furious")), "not a mood"),
    (lambda r: panel(r, "1-p1").append("Hi."), "must be an object"),
])
def test_the_book_stays_whole_and_in_order(change: Any, why: str) -> None:
    with pytest.raises(LinesError, match=why):
        arrange(broken(change), BOOK, CAST, ["pixar"])


@pytest.mark.parametrize(("change", "why"), [
    (lambda r: panel(r, "4-p1").append(new("sister", "One more.")), "6 added lines"),
    (lambda r: panel(r, "1-p1").append(new("sister", "one two three four five six seven eight nine ten eleven twelve thirteen")), "at most 12 words"),
    (lambda r: panel(r, "1-p1").append(new("sister", " ")), "no words"),
    (lambda r: panel(r, "1-p1").append(new("sister", "Look [she points] there")), "not something a person says"),
    (lambda r: panel(r, "1-p1").append(new("sister", "妈妈来了")), "not something a person says"),
    (lambda r: panel(r, "1-p1").append(new("sister", "See www.example.com")), "not something a person says"),
    (lambda r: panel(r, "1-p1").append(new("sister", "Aa" * 46)), "or 90 characters"),
    (lambda r: panel(r, "1-p1").append(new("extra-1", "Hi.")), "nobody is called|no name"),
    (lambda r: panel(r, "1-p1").append(new("sister", "I love Pixar.")), "blocked term pixar"),
    (lambda r: panel(r, "1-p1").append(new("", "Hi.")), "no speaker"),
    (lambda r: panel(r, "1-p1").append(new("narrator", "Hi.")), "reads the book only"),
    (lambda r: panel(r, "1-p1").append(new("batman", "Hi.")), "nobody is called 'batman'"),
    (lambda r: panel(r, "1-p1").append(new("dad", "Hi.")), "only one voice may be unseen"),
    (lambda r: panel(r, "1-p1").append(new("sister+brother+mum", "Hi.")), "two together"),
])
def test_an_added_line_that_breaks_a_rule_is_named(change: Any, why: str) -> None:
    with pytest.raises(LinesError, match=why):
        arrange(broken(change), BOOK, CAST, ["pixar"])


def test_a_film_that_grows_too_long_is_refused() -> None:
    reply = plain()
    for entry in reply["panels"]:
        entry["lines"] += [new("sister", "This is a rather long line that says nothing at all.")] * 5
    with pytest.raises(LinesError, match=r"too long: at most 1\.6 times"):
        arrange(reply, BOOK, CAST, [])


def test_the_books_words_alone() -> None:
    lines = plain_lines(BOOK, CAST)
    assert lines[0] == {"panel": "1-p1", "who": "narrator", "text": BOOK["panels"][0]["narration"], "mood": "", "added": False, "id": "1-p1-1"}
    assert not any(line["added"] for line in lines) and all(set(line) == {"id", "panel", "who", "text", "mood", "added"} for line in lines)
    assert "No added lines" in show({"title": "T", "lines": lines}, CAST)
    assert seconds([{"text": "one two three"}, {"text": "four"}]) == pytest.approx(4 / 2.6 + 2 * 0.45)


def test_an_empty_narration_or_line_makes_no_line() -> None:
    book = {"panels": [{"id": "p1", "narration": " ", "lines": [{"speaker": "Sister", "text": ""}]}]}
    assert book_lines(book, {"Sister": "sister"}) == []


def test_a_speaker_whom_the_cast_forgot_is_named() -> None:
    with pytest.raises(CartoonInputError, match="cast.json has no voice for 'Brother'"):
        book_lines(BOOK, {name: who for name, who in WHO.items() if name != "Brother"})


def test_a_script_that_is_missing_or_wrong_is_named(tmp_path: Path) -> None:
    with pytest.raises(CartoonInputError, match="run the lines step first"):
        read_script(tmp_path)
    (tmp_path / "cartoon").mkdir()
    (tmp_path / "cartoon/script.json").write_text('{"lines": [{"id": "1"}]}', encoding="utf-8")
    with pytest.raises(CartoonInputError, match="needs lines, each with"):
        read_script(tmp_path)


def test_the_prompt_has_the_book_the_people_and_the_authors_wish() -> None:
    prompt = lines_prompt(BOOK, CAST, "make Mum funnier")
    assert "4-p3.d1 brother: Seal it in!" in prompt and "panel 4-p2 (in the picture: brother)" in prompt
    assert "field-snail (Field snail)" in prompt and "The author asks for this change: make Mum funnier" in prompt


class Model:
    """Ollama's place: its answers, one a call."""

    def __init__(self, *answers: Any) -> None:
        self.answers, self.asked = list(answers), []

    def __call__(self, url: str, headers: dict[str, str], body: dict) -> dict:
        self.asked.append(body["messages"][0]["content"])
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return {"message": {"content": json.dumps(answer)}}


@pytest.fixture
def film(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    shutil.copytree(STUDIO, tmp_path, dirs_exist_ok=True)
    monkeypatch.chdir(tmp_path)
    cast_film("films/002-field-snail")
    return Path("films/002-field-snail")


def test_the_lines_are_written_and_numbered_for_the_author(film: Path) -> None:
    report, clean = lines_film(film, post_json=Model(version_b()))
    assert clean and "10 added" in report.markdown() and read_script(film)["source"] == "ollama"
    words = (film / "cartoon/script.md").read_text(encoding="utf-8")
    assert "- **6. Field snail:** Ooh. Is that free?" in words and "- **10. Brother and Sister:** No!" in words
    assert "- **3. Mum:** Why is it so quiet in there?" in words and "- Brother: Seal it in!" in words
    model = Model()
    assert lines_film(film, post_json=model)[1] and model.asked == []   # a second run keeps them


def test_a_broken_answer_gets_one_more_try_with_the_reason(film: Path) -> None:
    bad = broken(lambda r: panel(r, "1-p1").pop())
    model = Model(bad, version_b())
    assert lines_film(film, post_json=model)[1] and "Your last answer broke a rule: lines of the book are missing: 1-p1.n" in model.asked[1]
    assert sum(line["added"] for line in read_script(film)["lines"]) == 10


@pytest.mark.parametrize("answers", [(OSError("no network"),), ({"panels": []}, {"panels": []}), ({}, KeyError("message"))])
def test_without_a_good_answer_the_film_has_the_books_words(film: Path, answers: tuple[Any, ...]) -> None:
    report, clean = lines_film(film, post_json=Model(*answers))
    script = read_script(film)
    assert clean and "book's words only" in report.markdown() and script["source"] == "book"
    assert script["lines"] == plain_lines(BOOK, CAST) and "No added lines" in (film / "cartoon/script.md").read_text(encoding="utf-8")


def test_a_note_writes_them_again_and_a_failure_keeps_the_old_ones(film: Path) -> None:
    lines_film(film, post_json=Model(version_b()))
    before = (film / "cartoon/script.json").read_text(encoding="utf-8")
    report, clean = lines_film(film, note="more snail", post_json=Model(OSError("down")))
    assert not clean and "stay as they were" in report.markdown() and (film / "cartoon/script.json").read_text(encoding="utf-8") == before
    model = Model(plain())
    assert lines_film(film, note="more\nsnail " + "x" * 900, post_json=model)[1] and "change: more snail xxx" in model.asked[0]
    assert len(model.asked[0]) < len(lines_prompt(BOOK, CAST)) + 700 and not any(line["added"] for line in read_script(film)["lines"])


def test_the_authors_replies() -> None:
    script = {"film": "f", "title": "T", "source": "ollama", "lines": arrange(version_b(), BOOK, CAST, [])}
    before = copy.deepcopy(script)
    changed = edit(script, "/line 6  Is this\n for me?")
    assert "- **6. Field snail:** Is this for me?" in show(changed, CAST) and changed["source"] == "edited"
    dropped = edit(script, "/line 1 drop")
    assert "- **1. Brother:** Normal?" in show(dropped, CAST) and sum(line["added"] for line in dropped["lines"]) == 9
    both = edit(dropped, "/line 1 Drop")
    assert next(line for line in both["lines"] if line["panel"] == "4-p1")["text"] == BOOK["panels"][-3]["narration"]   # one line again
    assert script == before
    for reply, why in (("/line 11 Hi", "from 1 to 10"), ("/line 0 Hi", "from 1 to 10"), ("/line x Hi", "write /line"), ("/line 3", "write /line"),
                       ("/line 3 Hello Pixar", "blocked term"), ("/line 3 " + "word " * 13, "at most 12 words")):
        with pytest.raises(LinesError, match=why):
            edit(script, reply, ["pixar"])


def test_several_rows_use_the_numbers_that_the_author_sees() -> None:
    script = {"film": "f", "title": "T", "source": "ollama", "lines": arrange(version_b(), BOOK, CAST, [])}
    changed = edits(script, "/line 1 drop\n\n/line 6 For me?\n")
    assert "- **5. Field snail:** For me?" in show(changed, CAST)
    with pytest.raises(LinesError, match="changed twice"):
        edits(script, "/line 1 drop\n/line 1 Hi")
    with pytest.raises(LinesError, match="every row starts with /line and a number, not 'and a word'"):
        edits(script, "/line 1 drop\nand a word\n/line 2 Hi")


def test_the_command(film: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr("vdlc_cartoon.lines.slow_post", Model(version_b()))
    assert main(["lines", str(film)]) == 0 and "10 added" in capsys.readouterr().out
    assert main(["lines", str(film), "--reply", "/line 2 drop"]) == 0 and "9. Brother and Sister" in (film / "cartoon/script.md").read_text(encoding="utf-8")
    assert main(["lines", str(film), "--reply", "/line 99 drop"]) == 1 and "there is no added line 99" in capsys.readouterr().out
    (film / "cartoon/script.json").write_text("{}", encoding="utf-8")
    assert main(["lines", str(film)]) == 2 and "needs lines" in capsys.readouterr().out
    (film / "cartoon/cast.json").unlink()
    assert main(["lines", str(film)]) == 2 and "run the cast step first" in capsys.readouterr().out
