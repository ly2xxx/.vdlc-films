"""The film at any moment: valid drawings, the camera on the page, the right mouth, captions that fit."""

import copy
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import pytest

from vdlc_cartoon.acting import check, default_plan, read_shots
from vdlc_cartoon.book import read_book
from vdlc_cartoon.cast import build
from vdlc_cartoon.lines import plain_lines
from vdlc_cartoon.stage import HEIGHT, WIDTH, Person, Prop, Stage, _at, matrix
from vdlc_cartoon.timeline import silent, timeline

STUDIO = Path(__file__).parent / "studio"
FILMS = [film.name for film in sorted((STUDIO / "films").iterdir())]


def stage(name: str, change: dict[str, Any] | None = None, extra: list[dict[str, Any]] | None = None, book: dict[str, Any] | None = None) -> Stage:
    film = STUDIO / "films" / name
    book = book or read_book(film)
    cast = build(book, STUDIO)
    script = {"lines": plain_lines(book, cast)}
    for line in extra or []:
        last = max(number for number, other in enumerate(script["lines"]) if other["panel"] == line["panel"])
        script["lines"].insert(last + 1, {"mood": "", "added": True} | line)
    plan = default_plan(script, cast, read_shots(film))
    plan["panels"].update(change or {})
    acting = check(plan, script, cast)
    times = timeline(script, silent(script), acting)
    for line in times["lines"]:
        line["first"], line["mouth"] = int(line["start"] * 24), [1.0] * int((line["end"] - line["start"]) * 24)
    return Stage(book, cast, acting, times)


def parse(inside: str) -> ET.Element:
    return ET.fromstring(f"<svg>{inside}</svg>")


def picture(film: Stage, panel: str) -> Any:
    return film.pictures[[entry["id"] for entry in film.plan["panels"]].index(panel)]


def cues(line: str, *moves: tuple[str, str, str], camera: str = "hold", on: str = "") -> dict[str, Any]:
    return {"camera": {"move": camera, "on": on}, "cues": [{"line": line, "at": "start", "who": who, "do": do, "to": to} for who, do, to in moves]}


@pytest.mark.parametrize("name", FILMS)
def test_every_moment_is_a_drawing_and_the_camera_stays_on_the_page(name: str) -> None:
    film = stage(name)
    for number in range(0, int(film.seconds * 2)):
        root = parse(film.svg(number / 2))
        assert not re.search(r"nan|inf", ET.tostring(root, encoding="unicode").lower().replace("infinity", "inf"))
    for shot in film.pictures:
        for x, y, wide in shot.views[:2]:
            low, high = (0, 800) if shot.cut_left or shot.cut_right else (-600, 1400)
            assert low <= x - wide / 2 and x + wide / 2 <= high and y - wide * 9 / 32 >= -0.01 and y + wide * 9 / 32 <= 800
            assert wide / WIDTH * HEIGHT <= 600


@pytest.mark.parametrize("name", FILMS)
def test_nobody_loses_their_head_and_captions_leave_them_free(name: str) -> None:
    for shot in stage(name).pictures:
        for actor in set(shot.actors.values()):
            if isinstance(actor, Person):
                for _, y, wide in shot.views[:2]:
                    tall = wide * 9 / 16
                    assert y - tall / 2 <= actor.head[1] - 20 * actor.size and actor.head[1] < y + 0.3 * tall


@pytest.mark.parametrize("name", FILMS)
def test_captions_fit_in_two_rows(name: str) -> None:
    film = stage(name)
    for line in film.plan["lines"]:
        for part in line["parts"]:
            root = parse(film.caption(line["start"] + part["start"] + 0.1))
            texts = [text for text in root.iter("text") if text.get("font-size") != "22"]
            assert " ".join(text.text for text in texts) == part["text"] and len({text.get("y") for text in texts}) <= 2
            assert sum(text.get("fill") == "#ffd84d" for text in texts) == 1
            box = next(root.iter("rect"))
            assert float(box.get("x")) >= 30 and float(box.get("width")) <= WIDTH - 60


def test_a_very_long_sentence_still_fits_in_two_rows() -> None:
    long = "The snail slides slowly over the wet stones and under the old gate and round the pond and up the garden wall and down the other side again " * 2
    film = stage("002-field-snail", extra=[{"id": "4-p3-9", "panel": "4-p3", "who": "brother", "text": long.strip() + "."}])
    line = next(line for line in film.plan["lines"] if line["id"] == "4-p3-9")
    root = parse(film.caption(line["start"] + 0.1))
    words = [text for text in root.iter("text") if text.text != "Brother"]
    assert len(words) == len(long.split()) and len({text.get("y") for text in words}) <= 2
    assert min(float(text.get("x")) for text in words) >= 30 and float(next(root.iter("rect")).get("width")) <= 1220


def test_only_the_speaker_talks() -> None:
    film = stage("002-field-snail", extra=[{"id": "4-p3-9", "panel": "4-p3", "who": "brother", "text": "Never ever again!"}])
    shot = picture(film, "4-p3")
    line = next(line for line in film.plan["lines"] if line["id"] == "4-p3-9")
    t = line["start"] + 0.4
    assert "#6b1f24" in shot.actors["brother"].svg(t, shot) and "#6b1f24" not in shot.actors["sister"].svg(t, shot)
    assert "#6b1f24" not in shot.actors["brother"].svg(film.plan["lines"][0]["start"], shot)
    assert ">Brother<" in film.svg(t) and "Never" in film.svg(t)


def test_a_creature_without_a_label_finds_its_voice() -> None:
    film = stage("002-field-snail", extra=[{"id": "4-p2-9", "panel": "4-p2", "who": "field-snail", "text": "Is that free?"},
                                           {"id": "4-p2-10", "panel": "4-p2", "who": "mum", "text": "Hello?"}])
    shot = picture(film, "4-p2")
    line = next(line for line in film.plan["lines"] if line["id"] == "4-p2-9")
    assert isinstance(shot.actors["field-snail"], Prop) and "mum" not in shot.actors
    assert "#6b1f24" in shot.actors["field-snail"].svg(line["start"] + 0.4, shot)


def test_somebody_behind_the_door_does_not_speak_through_the_creature() -> None:
    film = STUDIO / "films/002-field-snail"
    book = read_book(film)
    cast = build(book, STUDIO)
    cast["voices"]["parents"] = {"name": "Dad", "speakers": []}
    script = {"lines": plain_lines(book, cast)}
    script["lines"].append({"id": "4-p3-9", "panel": "4-p3", "who": "parents", "text": "Who's hungry?", "mood": "", "added": True})
    acting = check(default_plan(script, cast, read_shots(film)), script, cast)
    shot = picture(Stage(book, cast, acting, timeline(script, silent(script), acting)), "4-p3")
    assert any(isinstance(actor, Prop) and actor.mouth is not None for actor in shot.actors.values())
    assert "parents" not in shot.actors and "4-p3-9" not in [line["id"] for line, _ in shot.closer]


def test_the_camera_finds_a_speaker_that_has_moved() -> None:
    film = stage("002-field-snail", {"4-p2": cues("4-p2-1", ("prop-1", "slide", "right"))}, extra=[
        {"id": "4-p2-8", "panel": "4-p2", "who": "field-snail", "text": "Ooh. Is that really free?"}, {"id": "4-p2-9", "panel": "4-p2", "who": "brother", "text": "Yes."}])
    shot = picture(film, "4-p2")
    line, snail = shot.closer[0][0], shot.actors["field-snail"]
    x, y, wide = seen(shot, line["end"] - 0.1)
    dx, dy = snail.moved(line["end"], shot)
    assert dx > 100 and abs(snail.middle[0] + dx - x) < 5 and abs(snail.middle[1] + dy - y) < wide * 9 / 32


def test_people_without_legs_stand_on_something() -> None:
    film = stage("002-field-snail")
    floating = [piece for piece in picture(film, "4-p2").pieces if isinstance(piece, str)]
    assert any('stroke="#4f5d75"' in piece or 'stroke="#3f4a3a"' in piece for piece in floating)
    seated = picture(film, "2-p2")   # their waists are behind the counter already
    assert not any('<g transform="matrix(' in piece for piece in seated.pieces if isinstance(piece, str))


def where(svg: str) -> tuple[float, float]:
    x, y = re.match(r'<g transform="translate\((-?[\d.]+) (-?[\d.]+)\)', svg).groups()
    return float(x), float(y)


def test_people_do_what_the_plan_says() -> None:
    line = "4-p2-1"
    film = stage("002-field-snail", {"4-p2": cues(line, ("brother", "look", "left"), ("brother", "face", "scared"), ("brother", "point", "prop-1"))})
    shot, start = picture(film, "4-p2"), film.plan["lines"][[entry["id"] for entry in film.plan["lines"]].index(line)]["start"]
    brother = shot.actors["brother"]
    before, after = brother.svg(start - 0.1, shot), brother.svg(start + 1, shot)
    assert 'r="6"' not in before and after.count('r="6"') == 2   # wide eyes
    assert before != after and re.findall(r'd="M-28 -152[^"]*"', before) != re.findall(r'd="M-28 -152[^"]*"', after)
    film = stage("002-field-snail", {"4-p2": cues(line, ("brother", "walk-in", "left"))})
    shot = picture(film, "4-p2")
    assert where(shot.actors["brother"].svg(start - 0.1, shot))[0] < -300 and abs(where(shot.actors["brother"].svg(start + 2, shot))[0]) < 1


def test_props_do_what_the_plan_says() -> None:
    line = "4-p2-1"
    for do, to, check_it in (("slide", "right", lambda a, b: b[0] - a[0] > 100), ("hop", "left", lambda a, b: a[0] - b[0] > 100),
                             ("rise", "", lambda a, b: a[1] - b[1] > 200), ("drop", "", lambda a, b: b[1] - a[1] > 200)):
        film = stage("002-field-snail", {"4-p2": cues(line, ("prop-1", do, to))})
        shot = picture(film, "4-p2")
        start = next(entry["start"] for entry in film.plan["lines"] if entry["id"] == line)
        assert check_it(where(shot.actors["prop-1"].svg(start - 0.1, shot)), where(shot.actors["prop-1"].svg(start + 3, shot))), do
    film = stage("002-field-snail", {"4-p2": cues(line, ("prop-1", "vanish", ""))})
    shot = picture(film, "4-p2")
    assert shot.actors["prop-1"].svg(start - 0.1, shot) and shot.actors["prop-1"].svg(start + 1, shot) == ""


def test_a_close_up_ends_on_the_face() -> None:
    film = stage("002-field-snail", {"4-p1": cues("4-p1-1", camera="close-up", on="sister")})
    shot = picture(film, "4-p1")
    x, y, wide = shot.views[1]
    assert wide < 600 and abs(x - shot.actors["sister"].head[0]) < 1 and abs(y - shot.actors["sister"].head[1]) < wide * 9 / 32


def seen(shot: Any, t: float) -> tuple[float, float, float]:
    """The view at a moment, read back from the drawing: its middle and its width."""
    size, x, y = map(float, re.search(r"scale\(([\d.]+)\) translate\((-?[\d.]+) (-?[\d.]+)\)", shot.svg(t)).groups())
    return -x, -y, WIDTH / size


def test_a_close_up_waits_for_what_is_not_there_yet() -> None:
    for do in ("appear", "rise", "drop"):
        change = cues("4-p2-1", ("prop-1", do, ""), camera="close-up", on="prop-1")
        change["cues"][0]["at"] = "end"
        film = stage("002-field-snail", {"4-p2": change}, extra=[{"id": "4-p2-9", "panel": "4-p2", "who": "field-snail", "text": "Is that free?"}])
        shot = picture(film, "4-p2")
        end = next(line["end"] for line in film.plan["lines"] if line["id"] == "4-p2-1")
        assert seen(shot, end - 0.1) == pytest.approx(shot.views[0], abs=0.1), do   # still the whole picture
        assert seen(shot, shot.end)[2] < 0.7 * shot.views[0][2], do


def test_a_close_up_leaves_what_has_gone() -> None:
    film = stage("002-field-snail", {"4-p2": cues("4-p2-1", ("prop-1", "vanish", ""), camera="close-up", on="prop-1")})
    shot = picture(film, "4-p2")
    assert seen(shot, shot.end) == pytest.approx(shot.views[0], abs=0.1)


def test_a_close_up_follows_what_moves() -> None:
    for do, to in (("slide", "right"), ("hop", "left"), ("slide", "down")):
        film = stage("002-field-snail", {"4-p2": cues("4-p2-1", ("prop-1", do, to), camera="close-up", on="prop-1")})
        shot = picture(film, "4-p2")
        prop, (x, y, wide) = shot.actors["prop-1"], seen(shot, shot.end)
        dx, dy = prop.moved(shot.end, shot)
        assert (dx, dy) != (0, 0)
        for px, py in prop.points:   # all of it in view, above the captions
            assert abs(px + dx - x) < wide / 2 and -wide * 9 / 32 < py + dy - y < wide * 9 / 32 * 0.65, (do, to)


def test_nothing_slides_off_the_page() -> None:
    moves = [("prop-1", "slide", "down")] * 4
    film = stage("002-field-snail", {"4-p2": cues("4-p2-1", *moves)})
    shot = picture(film, "4-p2")
    prop = shot.actors["prop-1"]
    assert max(y for _, y in prop.points) + prop.moved(shot.end, shot)[1] <= 591


def test_leaning_in_cuts_nobody_through_the_head() -> None:
    film = stage("002-field-snail", extra=[{"id": f"1-p2-{8 + n}", "panel": "1-p2", "who": who, "text": "Too close."} for n, who in enumerate(("brother", "sister"))])
    shot = picture(film, "1-p2")
    assert len(shot.closer) == 2
    for _, (x, _, wide) in shot.closer:
        for actor in shot.actors.values():
            if isinstance(actor, Person):
                assert wide >= 0.86 * shot.full or abs(abs(actor.head[0] - x) - wide / 2) >= 32 * actor.size


def test_the_camera_leans_in_on_who_speaks() -> None:
    film = stage("002-field-snail", extra=[{"id": "4-p1-8", "panel": "4-p1", "who": "sister", "text": "Mum is coming!"},
                                           {"id": "4-p1-9", "panel": "4-p1", "who": "mum", "text": "Hello?"}])
    shot = picture(film, "4-p1")
    assert [line["id"] for line, _ in shot.closer] == ["4-p1-8"]   # Mum is not in the picture
    line, (x, _, wide) = shot.closer[0]
    size = lambda t: float(re.search(r"scale\(([\d.]+)\)", shot.svg(t))[1])
    assert abs(x - shot.actors["sister"].head[0]) < 150 and wide < 0.9 * shot.views[0][2]
    assert size(line["start"] + 0.5) > 1.2 * size(line["start"] - 0.5)


def test_a_labelled_drawing_can_be_directed_by_name() -> None:
    book = copy.deepcopy(read_book(STUDIO / "films/002-field-snail"))
    panel = next(panel for panel in book["panels"] if panel["id"] == "4-p2")
    panel["drawing"] = panel["drawing"].replace("<g transform", '<g id="prop:field-snail" transform', 1)
    film = stage("002-field-snail", {"4-p2": cues("4-p2-1", ("field-snail", "hop", "right"))}, book=book)
    assert isinstance(picture(film, "4-p2").actors["field-snail"], Prop)


def test_cards_and_words_are_escaped() -> None:
    book = copy.deepcopy(read_book(STUDIO / "films/002-field-snail"))
    book["title"], book["logline"] = "Salt & <Pepper>", "a < b"
    book["panels"][0]["narration"] = "Salt & <i>pepper</i>."
    film = stage("002-field-snail", book=book)
    assert "Salt & <Pepper>" in "".join(parse(film.svg(1.0)).itertext()) and "<Pepper>" in "".join(parse(film.svg(film.seconds - 1)).itertext())
    assert "<i>pepper</i>." in "".join(parse(film.svg(film.plan["lines"][0]["start"] + 0.5)).itertext())


def test_transforms() -> None:
    assert _at(matrix("translate(10 20) scale(2)"), 1, 1) == (12, 22)
    assert _at(matrix("rotate(90 5 5)"), 5, 0) == pytest.approx((10, 5))
