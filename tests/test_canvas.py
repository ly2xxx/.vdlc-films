import base64
import json

from PIL import Image

from vdlc.canvas import SceneSpec, request_page, write_crop, write_scene
from vdlc.vault import load_film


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
