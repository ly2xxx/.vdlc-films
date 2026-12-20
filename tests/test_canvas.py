import base64
import json

import pytest
from PIL import Image

from vdlc.canvas import SceneRecord, SceneSpec, build_canvas, ensure_cards, request_page, write_crop, write_scene
from vdlc.lint import BlockedTerm, blocklist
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
