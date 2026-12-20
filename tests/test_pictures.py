import io
import json

from PIL import Image

import vdlc.pictures
from vdlc.__main__ import main
from vdlc.pictures import pictures_film

FILM = "films/001-walter-dad"
PASS = {"face": 8, "prop": 8, "style": 8, "story": 8, "issues": []}


def _jpeg(color=(120, 90, 60), size=(90, 160)):
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, format="JPEG")
    return buffer.getvalue()


def _panel(pid, shot="Dad at the table", characters=(), props=()):
    return {"id": pid, "narration": "n", "dialogue": [], "shot": shot,
            "characters": list(characters), "props": [dict(p) for p in props]}


def _write_script(vault, *scenes):
    data = {"film": "001-walter-dad", "title": "T", "logline": "L", "scenes": [
        {"scene": sid, "title": "t", "layer": "reality", "panels": panels} for sid, panels in scenes
    ]}
    path = vault / FILM / "book/script.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


class FakeGenerate:
    def __init__(self, raw=None, error=None):
        self.calls = []
        self.raw = raw if raw is not None else _jpeg()
        self.error = error

    @property
    def call_count(self):
        return len(self.calls)

    def __call__(self, prompt, refs, aspect, size, post_json=None):
        self.calls.append({"prompt": prompt, "refs": list(refs), "aspect": aspect,
                           "size": size, "post_json": post_json})
        if self.error is not None:
            raise self.error
        return self.raw


class FakeChat:
    def __init__(self, *replies, error=None):
        self.calls = []
        self.replies = list(replies) or [PASS]
        self.error = error

    @property
    def call_count(self):
        return len(self.calls)

    def __call__(self, prompt, model, images=(), as_json=True, post_json=None):
        self.calls.append({"prompt": prompt, "model": model, "images": list(images),
                           "post_json": post_json})
        if self.error is not None:
            raise self.error
        reply = self.replies[min(len(self.calls), len(self.replies)) - 1]
        return dict(reply)


def _fakes(monkeypatch, gen=None, chat=None):
    gen = gen or FakeGenerate()
    chat = chat or FakeChat()
    monkeypatch.setattr(vdlc.pictures, "generate", gen)
    monkeypatch.setattr(vdlc.pictures, "chat", chat)
    return gen, chat


def _pictures(vault):
    return vault / FILM / "book/pictures"


def _checks(vault):
    return json.loads((vault / FILM / "book/checks.json").read_text(encoding="utf-8"))


def test_pictures_writes_one_jpeg_per_panel(vault, monkeypatch):
    _write_script(vault, ("1", [_panel("p1"), _panel("p2")]))
    gen, _ = _fakes(monkeypatch)
    assert main(["pictures", FILM]) == 0
    for pid in ("p1", "p2"):
        path = _pictures(vault) / f"{pid}.jpg"
        assert path.exists()
        with Image.open(path) as image:
            assert image.mode == "RGB"
    assert gen.call_count == 2
    assert set(_checks(vault)) == {"p1", "p2"}


def test_pictures_reuses_existing_and_honours_force_and_panel(vault, monkeypatch):
    _write_script(vault, ("1", [_panel("p1"), _panel("p2")]))
    _pictures(vault).mkdir(parents=True)
    (_pictures(vault) / "p1.jpg").write_bytes(_jpeg())

    gen, _ = _fakes(monkeypatch)
    pictures_film(FILM)
    assert gen.call_count == 1
    assert "Dad at the table" in gen.calls[0]["prompt"]
    assert (_pictures(vault) / "p2.jpg").exists()

    gen, _ = _fakes(monkeypatch)
    pictures_film(FILM, force=True)
    assert gen.call_count == 2

    gen, _ = _fakes(monkeypatch)
    (_pictures(vault) / "p2.jpg").write_bytes(_jpeg((1, 2, 3)))
    before = (_pictures(vault) / "p2.jpg").read_bytes()
    pictures_film(FILM, panel="p1")
    assert gen.call_count == 1
    assert (_pictures(vault) / "p2.jpg").read_bytes() == before


def test_pictures_passes_image_post_json(vault, monkeypatch):
    _write_script(vault, ("1", [_panel("p1")]))
    gen, _ = _fakes(monkeypatch)
    sentinel = object()
    pictures_film(FILM, image_post_json=sentinel)
    assert gen.calls[0]["post_json"] is sentinel


def test_pictures_panel_unknown_exits_2(vault, monkeypatch):
    _write_script(vault, ("1", [_panel("p1")]))
    gen, chat = _fakes(monkeypatch)
    assert main(["pictures", FILM, "--panel", "missing"]) == 2
    assert gen.call_count == 0
    assert chat.call_count == 0
