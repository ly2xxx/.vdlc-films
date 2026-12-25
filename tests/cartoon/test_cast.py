"""Who is who in the three books, and the command."""

import json
import shutil
from pathlib import Path

import pytest

from vdlc_cartoon.__main__ import main
from vdlc_cartoon.book import CartoonInputError, read_book
from vdlc_cartoon.cast import build, cast_film, read_cast

STUDIO = Path(__file__).parent / "studio"


@pytest.fixture
def studio(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    shutil.copytree(STUDIO, tmp_path, dirs_exist_ok=True)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def named(film: str) -> dict:
    return build(read_book(STUDIO / "films" / film), STUDIO)


def test_everybody_in_the_field_snail_has_a_name() -> None:
    cast = named("002-field-snail")
    assert list(cast["people"]) == ["sister", "brother", "parents", "parents-2"]
    assert cast["panels"]["1-p1"]["people"] == ["sister", "brother", "parents", "parents-2"]
    assert cast["panels"]["3-p3"]["people"] == ["sister", "brother"] and cast["panels"]["3-p2"]["people"] == []
    assert list(cast["voices"]) == ["narrator", "sister", "field-snail", "brother"]
    assert cast["voices"]["sister"] == {"name": "Sister", "speakers": ["Sister, possessed", "Sister"]}
    assert cast["voices"]["field-snail"]["speakers"] == ["The creature (field-snail), beside her"]


def test_a_speaker_without_a_card_is_the_one_person_left() -> None:
    cast = named("001-walter-dad")
    assert cast["panels"]["4-p2"]["people"] == ["co-worker-1", "dad-v2"]
    assert cast["panels"]["4-p3"]["people"] == ["co-worker-2", "dad-v2"]
    assert cast["people"]["dad-v2"] == {"name": "Dad"} and cast["people"]["co-worker-1"] == {"name": "Co-worker 1"}
    assert cast["panels"]["2B-p2"]["props"][0] == "bag-chevron"


def test_a_stranger_keeps_the_same_number() -> None:
    panels = named("001-walter-dad")["panels"]
    assert panels["1-p1"]["people"] == ["dad-v2", "extra-1", "extra-2"] and panels["1-p2"]["people"] == ["extra-1"]
    assert panels["2A-p1"]["people"] == panels["2A-p2"]["people"] == ["extra-3", "extra-4", "extra-5", "extra-6", "dad-v2"]


def test_clothes_worn_alone_name_a_person_without_a_kit() -> None:
    cast = named("003-banking-job")
    assert list(cast["people"]) == ["banker"] and cast["people"]["banker"]["name"] == "The banker"


def test_a_label_in_the_drawing_comes_first(studio: Path) -> None:
    drawing = studio / "films/002-field-snail/book/illustrations/2-p1.svg"
    text = drawing.read_text(encoding="utf-8")
    drawing.write_text(text.replace('<g transform="translate(340 330)', '<g id="who:uncle" transform="translate(340 330)'), encoding="utf-8")
    cast = build(read_book(studio / "films/002-field-snail"), studio)
    assert cast["panels"]["2-p1"]["people"] == ["uncle", "sister"] and cast["people"]["uncle"] == {"name": "Uncle"}


def test_the_command_writes_the_cast_and_names_the_strangers(studio: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["cast", "films/001-walter-dad"]) == 0
    out = capsys.readouterr().out
    assert "| warn | extra-1 | nobody knows who this is, so they keep still: 1-p1, 1-p2, 1-p3, 1-p4 |" in out
    assert "| ok | dad-v2 |" in out and set(read_cast("films/001-walter-dad")) == {"people", "voices", "panels"}


def test_a_corrected_cast_is_kept(studio: Path) -> None:
    film = studio / "films/002-field-snail"
    cast_film(film, studio)
    path = film / "cartoon/cast.json"
    cast = json.loads(path.read_text(encoding="utf-8"))
    cast["people"]["parents"]["name"] = "Dad"
    path.write_text(json.dumps(cast), encoding="utf-8")
    before = path.read_text(encoding="utf-8")
    report, clean = cast_film(film, studio)
    assert clean and path.read_text(encoding="utf-8") == before and "kept as it is" in report.markdown()


def test_what_cannot_be_read_exits_2(studio: Path, capsys: pytest.CaptureFixture[str]) -> None:
    film = studio / "films/002-field-snail"
    with pytest.raises(CartoonInputError, match="run the cast step first"):
        read_cast(film)
    (film / "cartoon").mkdir()
    (film / "cartoon/cast.json").write_text('{"people": []}', encoding="utf-8")
    assert main(["cast", "films/002-field-snail"]) == 2 and "needs people, voices and panels" in capsys.readouterr().out
    (film / "cartoon/cast.json").unlink()
    (film / "book/illustrations/1-p1.svg").write_text("<svg", encoding="utf-8")
    assert main(["cast", "films/002-field-snail"]) == 2 and "the drawing of 1-p1" in capsys.readouterr().out
    assert main(["cast", "films/none"]) == 2 and "finish the book first" in capsys.readouterr().out


def test_cli_unwritable_output_exits_1(studio: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (studio / "films/002-field-snail/cartoon").write_text("a file", encoding="utf-8")
    assert main(["cast", "films/002-field-snail"]) == 1 and "| fail | cast.json |" in capsys.readouterr().out


def test_three_books_cast_counts_and_field_snail_named(studio: Path) -> None:
    casts = {}
    for film in sorted((studio / "films").iterdir()):
        report, clean = cast_film(film, studio)
        assert clean
        casts[film.name] = read_cast(film)
    people = [panel["people"] for cast in casts.values() for panel in cast["panels"].values()]
    assert len(people) == 44 and sum(map(len, people)) == 65 and sum(1 for names in people if names) == 36
    assert not any(name.startswith("extra-") for name in casts["002-field-snail"]["people"])
