import base64
import json

import pytest
from PIL import Image

from vdlc.canvas import (
    SceneRecord,
    SceneSpec,
    build_canvas,
    canvas_film,
    ensure_cards,
    reply_title_logline,
    request_page,
    write_crop,
    write_scene,
)
from vdlc.lint import BlockedTerm, blocklist
from vdlc.script import extract_title_logline
from vdlc.vault import _read_front_matter, load_film


def _film(tmp_path):
    (tmp_path / "films/test/scenes").mkdir(parents=True)
    (tmp_path / "films/test/sources").mkdir()
    (tmp_path / "cards").mkdir()
    return load_film(tmp_path / "films/test")


def test_request_page_posts_source_image_and_json_body(tmp_path, monkeypatch):
    monkeypatch.setenv("VDLC_VISION_MODEL", "test-vision")
    monkeypatch.setenv("OLLAMA_HOST", "https://ollama.test")
    monkeypatch.setenv("OLLAMA_API_KEY", "test-key")
    source = tmp_path / "a.jpg"
    source.write_bytes(b"fake-jpeg")
    calls = []

    def fake(url, headers, body):
        calls.append((url, headers, body))
        return {"message": {"content": json.dumps({"scenes": []})}}

    request_page(source, "prompt", post_json=fake)
    url, headers, body = calls[0]
    assert url == "https://ollama.test/api/chat"
    assert headers["Authorization"] == "Bearer test-key"
    assert body["model"] == "test-vision"
    assert body["stream"] is False
    assert body["format"] == "json"
    assert body["messages"][0]["images"] == [base64.b64encode(b"fake-jpeg").decode("ascii")]


def test_write_scene_creates_facts_file_and_guess_markers(tmp_path):
    film = _film(tmp_path)
    spec = SceneSpec(
        scene="2A", title="Commute", layer="reality", action=["Dad rides"], dialogue=["Hello"],
        transcription="", guesses=["mumbled"], bbox=[0.1, 0.2, 0.6, 0.7],
    )
    write_scene(film, spec, character_id="dad-v2", prop_id="bag-chevron",
                sketch_rel="../sketches/2a-commute.jpg", order=1, force=True)
    assert (tmp_path / "films/test/scenes/2a-commute.md").exists()
    scene = load_film(tmp_path / "films/test").scenes[0]
    assert scene.type == "scene"
    assert scene.film == "test"
    assert scene.scene == "2A"
    assert scene.title == "Commute"
    assert scene.layer == "reality"
    assert scene.order == 1
    assert scene.character == "[[dad-v2]]"
    assert scene.prop == "[[bag-chevron]]"
    assert scene.style == "[[2p5d-ink]]"
    assert scene.sketch == "../sketches/2a-commute.jpg"
    assert scene.status == "draft"
    for heading in ("## Action", "## Dialogue", "## Ad slots"):
        assert heading in scene.body
    assert "[guess: mumbled]" in scene.body

    plain = SceneSpec(scene="3", title="Atrium", layer="daydream", action=["Ride in"], dialogue=[],
                      transcription="", guesses=[], bbox=None)
    path, written = write_scene(film, plain, character_id=None, prop_id=None,
                                sketch_rel="", order=2, force=True)
    assert written
    assert "[guess:" not in path.read_text(encoding="utf-8")


def test_write_crop_uses_jpeg_quality_85_and_clamps_bbox(tmp_path, monkeypatch):
    source = tmp_path / "source.jpg"
    Image.new("RGB", (1000, 800), "white").save(source, format="JPEG")
    recorded = {}
    original = Image.Image.save

    def save(self, fp, format=None, **params):
        recorded["format"] = format
        recorded["quality"] = params.get("quality")
        return original(self, fp, format=format, **params)

    monkeypatch.setattr(Image.Image, "save", save)
    target = tmp_path / "sketches/2a-commute.jpg"
    assert write_crop(source, target, [0.1, 0.2, 0.6, 0.7], force=True) is True
    assert recorded == {"format": "JPEG", "quality": 85}
    with Image.open(target) as crop:
        assert crop.size == (500, 400)
    whole = tmp_path / "sketches/whole.jpg"
    assert write_crop(source, whole, [-0.2, -0.3, 1.2, 1.4], force=True) is True
    with Image.open(whole) as crop:
        assert crop.size == (1000, 800)


def test_write_crop_omits_missing_or_small_bbox(tmp_path):
    source = tmp_path / "source.jpg"
    Image.new("RGB", (1000, 800), "white").save(source, format="JPEG")
    missing, small = tmp_path / "a.jpg", tmp_path / "b.jpg"
    assert write_crop(source, missing, None) is False
    assert write_crop(source, small, [0.1, 0.1, 0.2, 0.2]) is False
    assert not missing.exists()
    assert not small.exists()


def _node(canvas, node_id):
    return next(n for n in canvas["nodes"] if n["id"] == node_id)


def _box(node):
    return node["x"], node["y"], node["width"], node["height"]


def test_build_canvas_two_scene_layout(vault):
    film = load_film("films/001-walter-dad")
    records = [
        SceneRecord("2A", "Commute", "reality", film.path / "scenes/2a-commute.md",
                    film.path / "sketches/2a-commute.jpg", "dad-v2", "bag-chevron"),
        SceneRecord("2B", "Longboard", "daydream", film.path / "scenes/2b-longboard.md",
                    None, "dad-v2", "bag-chevron"),
    ]
    paths = {k: film.cards[k].path for k in ("dad-v2", "bag-chevron", "2p5d-ink", "ip-blocklist")}
    canvas = json.loads(json.dumps(build_canvas(film, records, paths)))
    assert _box(_node(canvas, "g-2a")) == (0, 0, 440, 760)
    assert _box(_node(canvas, "g-2b")) == (520, 0, 440, 760)
    _node(canvas, "sc-2a")
    _node(canvas, "sc-2b")
    assert _box(_node(canvas, "card-dad")) == (100, 1000, 520, 420)
    assert _node(canvas, "card-bag")["x"] == 860
    assert _node(canvas, "card-style")["x"] == 1620
    assert _node(canvas, "card-ip")["x"] == 2380
    flow = next(e for e in canvas["edges"] if e["id"] == "flow-2a-2b")
    assert (flow["fromNode"], flow["fromSide"], flow["toNode"], flow["toSide"]) == ("g-2a", "right", "g-2b", "left")
    edge_ids = {e["id"] for e in canvas["edges"]}
    assert {"2a-dad", "2a-bag", "2a-style", "2b-dad", "2b-bag", "2b-style"} <= edge_ids


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        ({"title": " Test ", "logline": " A test page "}, ("Test", "A test page")),
        ({}, ("", "")),
        ({"title": "", "logline": "   "}, ("", "")),
        ({"title": 1, "logline": None}, ("", "")),
    ],
)
def test_reply_title_logline_strips_and_filters_non_strings(reply, expected):
    assert reply_title_logline(reply) == expected


def _two_records(film, first="Commute", second="Longboard"):
    return [
        SceneRecord("2A", first, "reality", film.path / "scenes/2a-commute.md",
                    film.path / "sketches/2a-commute.jpg", "dad-v2", "bag-chevron"),
        SceneRecord("2B", second, "daydream", film.path / "scenes/2b-longboard.md",
                    None, "dad-v2", "bag-chevron"),
    ]


def _two_paths(film):
    return {k: film.cards[k].path for k in ("dad-v2", "bag-chevron", "2p5d-ink", "ip-blocklist")}


def test_build_canvas_title_node_uses_reply_values(vault):
    film = load_film("films/001-walter-dad")
    canvas = build_canvas(film, _two_records(film), _two_paths(film), title="Test", logline="A test page")
    assert canvas["nodes"][0] == {
        "id": "title", "type": "text", "x": 0, "y": -420, "width": 1000, "height": 300,
        "text": "# Test\n\nA test page",
    }
    assert extract_title_logline(canvas) == ("Test", "A test page")
    assert _box(_node(canvas, "g-2a")) == (0, 0, 440, 760)
    assert _box(_node(canvas, "card-dad")) == (100, 1000, 520, 420)


@pytest.mark.parametrize(
    ("title", "logline", "scene_titles", "expected"),
    [
        ("", "A test page", ("Commute", "Longboard"), ("001-walter-dad", "A test page")),
        ("Test", "", ("Commute", "Longboard"), ("Test", "Commute; Longboard")),
        ("", "", ("Commute", "Longboard"), ("001-walter-dad", "Commute; Longboard")),
        ("", "", ("", "   "), ("001-walter-dad", "001-walter-dad")),
    ],
    ids=["no-title", "no-logline", "neither", "blank-scene-titles"],
)
def test_build_canvas_title_node_fallbacks(vault, title, logline, scene_titles, expected):
    film = load_film("films/001-walter-dad")
    canvas = build_canvas(film, _two_records(film, *scene_titles), _two_paths(film), title=title, logline=logline)
    assert _node(canvas, "title")["text"] == f"# {expected[0]}\n\n{expected[1]}"
    assert extract_title_logline(canvas) == expected


def test_build_canvas_omits_sketch_node_for_missing_bbox(vault):
    film = load_film("films/001-walter-dad")
    records = [SceneRecord("1", "Dinner", "reality", film.path / "scenes/1-dinner.md", None, None, None)]
    paths = {k: film.cards[k].path for k in ("2p5d-ink", "ip-blocklist")}
    ids = [n["id"] for n in build_canvas(film, records, paths)["nodes"]]
    assert not any(i.startswith("sk-") for i in ids)


def test_ensure_cards_creates_and_reuses(vault):
    film = load_film("films/001-walter-dad")
    dad = film.cards["dad-v2"].path.read_bytes()
    style = (vault / "cards/styles/2p5d-ink.md").read_bytes()
    rules = (vault / "cards/rules/ip-blocklist.md").read_bytes()
    paths = ensure_cards(
        film,
        [{"id": "newchar", "name": "New", "look": "a new look"}, {"id": "dad-v2", "name": "Dad", "look": "changed"}],
        [{"id": "newprop", "forms": ["box"]}],
        blocklist(film.root),
    )
    meta, _ = _read_front_matter(vault / "cards/characters/newchar.md")
    assert (meta["type"], meta["id"], meta["face_refs"]) == ("character", "newchar", [])
    meta, _ = _read_front_matter(vault / "cards/props/newprop.md")
    assert (meta["type"], meta["id"], meta["refs"]) == ("prop", "newprop", [])
    assert film.cards["dad-v2"].path.read_bytes() == dad
    assert (vault / "cards/styles/2p5d-ink.md").read_bytes() == style
    assert (vault / "cards/rules/ip-blocklist.md").read_bytes() == rules
    assert paths["dad-v2"] == film.cards["dad-v2"].path
    assert paths["2p5d-ink"] == film.cards["2p5d-ink"].path
    assert paths["ip-blocklist"] == film.cards["ip-blocklist"].path


def test_ensure_cards_lints_created_prompt(vault):
    film = load_film("films/001-walter-dad")
    with pytest.raises(BlockedTerm) as exc:
        ensure_cards(film, [{"id": "bad", "name": "Bad", "look": "Walter Mitty"}], [], blocklist(film.root))
    assert exc.value.term == "Walter Mitty"
    assert not (vault / "cards/characters/bad.md").exists()


FILM = "films/001-walter-dad"

TWO_SCENES = {
    "title": "Test",
    "logline": "A test page",
    "scenes": [
        {"scene": "2A", "title": "Commute", "layer": "reality", "action": ["Dad stands on the bus"],
         "dialogue": [], "transcription": "", "guesses": ["mumbled"], "bbox": [0.1, 0.2, 0.6, 0.7]},
        {"scene": "2B", "title": "Longboard", "layer": "daydream", "action": ["Dad rides"],
         "dialogue": [], "transcription": "", "guesses": [], "bbox": None},
    ],
    "characters": [{"id": "dad-v2", "name": "Dad", "look": "office clothes"}],
    "props": [{"id": "bag-chevron", "forms": ["computer bag"]}],
}


def _install_vision(monkeypatch, reply, calls=None):
    def fake(url, headers, body):
        if calls is not None:
            calls.append(body)
        return {"message": {"content": json.dumps(reply)}}

    monkeypatch.setattr("vdlc.canvas.post_json", fake)


def _fresh_source(vault):
    film = vault / FILM
    for old in (film / "sources").glob("*.jpg"):
        old.unlink()
    Image.new("RGB", (1000, 800), "white").save(film / "sources/page.jpg", format="JPEG")


def _snapshot(vault):
    film = vault / FILM
    files = [film / "story.canvas", *film.glob("scenes/*.md"), *film.glob("sketches/*.jpg"), *vault.glob("cards/**/*.md")]
    return {f: f.read_bytes() for f in files}


def test_canvas_main_generates_two_scene_page(vault, monkeypatch):
    from vdlc.__main__ import main

    film = vault / FILM
    (film / "story.canvas").unlink()
    for old in [*film.glob("scenes/*.md"), *film.glob("sketches/*.jpg")]:
        old.unlink()
    _fresh_source(vault)
    monkeypatch.setenv("VDLC_VISION_MODEL", "test-vision")
    _install_vision(monkeypatch, TWO_SCENES)
    assert main(["canvas", FILM]) == 0
    canvas = json.loads((film / "story.canvas").read_text(encoding="utf-8"))
    assert "nodes" in canvas and "edges" in canvas
    assert _box(_node(canvas, "g-2a")) == (0, 0, 440, 760)
    assert _box(_node(canvas, "g-2b")) == (520, 0, 440, 760)
    ids = {n["id"] for n in canvas["nodes"]}
    assert {"sc-2a", "sc-2b", "sk-2a"} <= ids
    assert "sk-2b" not in ids
    assert _node(canvas, "card-style")["y"] == 1000
    assert _node(canvas, "card-ip")["y"] == 1000
    assert (film / "scenes/2a-commute.md").exists()
    assert (film / "scenes/2b-longboard.md").exists()
    scenes = load_film(FILM).scenes
    assert [(s.scene, s.order) for s in scenes] == [("2A", 1), ("2B", 2)]
    assert all(s.style == "[[2p5d-ink]]" and s.status == "draft" for s in scenes)
    with Image.open(film / "sketches/2a-commute.jpg") as crop:
        assert crop.format == "JPEG"
        assert crop.size == (500, 400)
    assert "[guess: mumbled]" in scenes[0].body


def test_canvas_skip_existing_canvas(vault, capsys):
    from vdlc.__main__ import main

    before = _snapshot(vault)
    assert main(["canvas", FILM]) == 0
    assert "exists" in capsys.readouterr().out
    assert _snapshot(vault) == before


def test_canvas_force_writes_generated_canvas(vault, monkeypatch):
    from vdlc.__main__ import main

    film = vault / FILM
    original = (film / "story.canvas").read_bytes()
    (film / "story.generated.canvas").write_bytes(b"old")
    _install_vision(monkeypatch, TWO_SCENES)
    assert main(["canvas", FILM, "--force"]) == 0
    assert (film / "story.canvas").read_bytes() == original
    assert (film / "story.generated.canvas").read_bytes() != b"old"
    assert (film / "scenes/2a-commute.md").exists()
    assert (film / "scenes/2b-longboard.md").exists()


def test_canvas_check_failure_exits_1(vault, monkeypatch, capsys):
    import vdlc.__main__ as cli
    from vdlc.report import Report

    (vault / FILM / "story.canvas").unlink()
    _fresh_source(vault)
    _install_vision(monkeypatch, TWO_SCENES)
    monkeypatch.setattr(cli, "check_film", lambda *a, **k: (Report("check"), False))
    assert cli.main(["canvas", FILM]) == 1
    assert "check failed" in capsys.readouterr().out


def test_canvas_no_sources_exits_2(vault):
    from vdlc.__main__ import main

    film = vault / FILM
    (film / "story.canvas").unlink()
    for old in (film / "sources").glob("*.jpg"):
        old.unlink()
    assert main(["canvas", FILM]) == 2
    assert not (film / "story.canvas").exists()


def test_canvas_empty_scenes_exits_2(vault, monkeypatch):
    from vdlc.__main__ import main

    film = vault / FILM
    (film / "story.canvas").unlink()
    _install_vision(monkeypatch, {"scenes": []})
    assert main(["canvas", FILM]) == 2
    assert not (film / "story.canvas").exists()


def test_canvas_blocked_vision_prompt_is_not_sent(vault, monkeypatch, capsys):
    from vdlc.__main__ import main

    (vault / FILM / "story.canvas").unlink()
    monkeypatch.setattr("vdlc.canvas.vision_prompt", lambda: "Walter Mitty")
    called = []

    def fake(url, headers, body):
        called.append(body)
        raise AssertionError("must not be called")

    monkeypatch.setattr("vdlc.canvas.post_json", fake)
    assert main(["canvas", FILM]) == 1
    assert "Walter Mitty" in capsys.readouterr().out
    assert called == []


def test_canvas_blocked_card_prompt_exits_1(vault, monkeypatch, capsys):
    from vdlc.__main__ import main

    (vault / FILM / "story.canvas").unlink()
    _fresh_source(vault)
    reply = dict(TWO_SCENES, scenes=TWO_SCENES["scenes"][:1],
                 characters=[{"id": "bad", "name": "Bad", "look": "Walter Mitty"}], props=[])
    _install_vision(monkeypatch, reply)
    assert main(["canvas", FILM]) == 1
    assert "Walter Mitty" in capsys.readouterr().out


TITLE_NODE = {"id": "title", "type": "text", "x": 0, "y": -420, "width": 1000, "height": 300}


def _replying(*replies):
    queue = list(replies)

    def fake(url, headers, body):
        reply = queue.pop(0) if len(queue) > 1 else queue[0]
        return {"message": {"content": json.dumps(reply)}}

    return fake


def _generated_canvas(vault, *replies):
    (vault / FILM / "story.canvas").unlink(missing_ok=True)
    report, ok = canvas_film(FILM, post_json=_replying(*replies))
    assert ok is True
    return json.loads((vault / FILM / "story.canvas").read_text(encoding="utf-8"))


def _two_sources(vault):
    film = vault / FILM
    for old in (film / "sources").glob("*.jpg"):
        old.unlink()
    for name in ("page-1.jpg", "page-2.jpg"):
        Image.new("RGB", (1000, 800), "white").save(film / "sources" / name, format="JPEG")


def _without(reply, *keys):
    copy = json.loads(json.dumps(reply))
    for key in keys:
        copy.pop(key, None)
    return copy


def test_canvas_film_title_node_uses_reply_values(vault):
    _fresh_source(vault)
    canvas = _generated_canvas(vault, TWO_SCENES)
    assert _node(canvas, "title") == {**TITLE_NODE, "text": "# Test\n\nA test page"}
    assert extract_title_logline(canvas) == ("Test", "A test page")


@pytest.mark.parametrize(
    ("removed", "expected"),
    [
        (("title",), ("001-walter-dad", "A test page")),
        (("logline",), ("Test", "Commute; Longboard")),
        (("title", "logline"), ("001-walter-dad", "Commute; Longboard")),
    ],
    ids=["no-title", "no-logline", "neither"],
)
def test_canvas_film_title_node_fallbacks(vault, removed, expected):
    _fresh_source(vault)
    canvas = _generated_canvas(vault, _without(TWO_SCENES, *removed))
    assert _node(canvas, "title")["text"] == f"# {expected[0]}\n\n{expected[1]}"
    assert extract_title_logline(canvas) == expected


def test_canvas_film_title_node_fallback_when_scene_titles_blank(vault):
    reply = _without(TWO_SCENES, "title", "logline")
    reply["scenes"][0]["title"] = ""
    reply["scenes"][1]["title"] = "   "
    _fresh_source(vault)
    canvas = _generated_canvas(vault, reply)
    assert _node(canvas, "title")["text"] == "# 001-walter-dad\n\n001-walter-dad"
    title, logline = extract_title_logline(canvas)
    assert title and logline


def _one_scene(reply, index):
    copy = json.loads(json.dumps(reply))
    copy["scenes"] = [copy["scenes"][index]]
    return copy


def test_canvas_film_uses_first_non_empty_title_and_logline_across_pages(vault):
    _two_sources(vault)
    first = _one_scene(_without(TWO_SCENES, "title", "logline"), 0)
    second = {**_one_scene(TWO_SCENES, 1), "title": "Second", "logline": "Second logline"}
    canvas = _generated_canvas(vault, first, second)
    assert _node(canvas, "title")["text"] == "# Second\n\nSecond logline"


def test_canvas_film_collects_title_and_logline_independently_across_pages(vault):
    _two_sources(vault)
    first = {**_one_scene(_without(TWO_SCENES, "logline"), 0), "title": "First"}
    second = {**_one_scene(_without(TWO_SCENES, "title"), 1), "logline": "Second logline"}
    canvas = _generated_canvas(vault, first, second)
    assert _node(canvas, "title")["text"] == "# First\n\nSecond logline"

