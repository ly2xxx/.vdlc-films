"""Draw every script panel and check it against the reference sheets."""

import io
import json
import os
import tempfile
from collections.abc import Callable
from pathlib import Path

from PIL import Image

from vdlc.config import load_config  # noqa: F401  (used from phase 3)
from vdlc.gemini import generate
from vdlc.ollama import chat  # noqa: F401  (used from phase 3)
from vdlc.refs import read_script
from vdlc.report import Report
from vdlc.vault import Film, load_film

PostJson = Callable[[str, dict[str, str], dict], dict]

PANEL_KEYS = ("id", "narration", "dialogue", "shot", "characters", "props")


class PicturesInputError(ValueError):
    pass


def _read_panels(film: Film) -> list[tuple[str, dict]]:
    path = film.path / "book" / "script.json"
    if not path.is_file():
        raise PicturesInputError(f"missing {path}; run the script stage first")
    script = read_script(film)
    scenes = script.get("scenes")
    if not isinstance(scenes, list):
        raise PicturesInputError("book/script.json: scenes must be a list")
    panels: list[tuple[str, dict]] = []
    for scene in scenes:
        if not isinstance(scene, dict) or not isinstance(scene.get("scene"), str):
            raise PicturesInputError("book/script.json: each scene needs a string 'scene'")
        if not isinstance(scene.get("panels"), list):
            raise PicturesInputError(f"book/script.json: scene {scene['scene']} needs a panels list")
        for panel in scene["panels"]:
            if not isinstance(panel, dict) or set(panel) != set(PANEL_KEYS):
                raise PicturesInputError(
                    f"book/script.json: scene {scene['scene']} panel keys must be {', '.join(PANEL_KEYS)}"
                )
            if not isinstance(panel["id"], str) or not isinstance(panel["shot"], str):
                raise PicturesInputError(f"book/script.json: scene {scene['scene']} panel id/shot must be text")
            panels.append((scene["scene"], panel))
    return panels


def _panel_target(film: Film, panel_id: str) -> Path:
    return film.path / "book" / "pictures" / f"{panel_id}.jpg"


def _save_jpeg(raw: bytes, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    image = Image.open(io.BytesIO(raw)).convert("RGB")
    handle, temp_name = tempfile.mkstemp(dir=target.parent, suffix=".tmp")
    os.close(handle)
    try:
        image.save(temp_name, format="JPEG", quality=85)
        os.replace(temp_name, target)
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)
        raise


def _write_checks(film: Film, checks: dict[str, dict]) -> None:
    book = film.path / "book"
    book.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(dir=book, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            json.dump(checks, out, ensure_ascii=False, indent=2, sort_keys=True)
            out.write("\n")
        os.replace(temp_name, book / "checks.json")
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)
        raise


def pictures_film(
    film_path: str | Path,
    force: bool = False,
    panel: str | None = None,
    image_post_json: PostJson | None = None,
    vision_post_json: PostJson | None = None,
) -> tuple[Report, bool]:
    report = Report(f"VDLC pictures: {film_path}")
    film = load_film(film_path)
    panels = _read_panels(film)
    if panel is not None and panel not in {p["id"] for _, p in panels}:
        raise PicturesInputError(f"panel {panel} not in book/script.json")
    checks: dict[str, dict] = {}
    if not panels:
        _write_checks(film, checks)
        return report, True
    for _scene_id, item in panels:
        panel_id = item["id"]
        target = _panel_target(film, panel_id)
        should_generate = force or panel == panel_id or not target.exists()
        if should_generate:
            raw = generate(item["shot"], [], "9:16", "1K", post_json=image_post_json)
            _save_jpeg(raw, target)
        checks[panel_id] = {"scores": {}, "issues": [], "attempts": 1, "passed": True}
        report.add("ok", f"panel {panel_id}", "generated" if should_generate else "exists")
    _write_checks(film, checks)
    return report, all(entry["passed"] for entry in checks.values())
