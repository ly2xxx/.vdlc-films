"""Build scene files, sketch crops and story.canvas from a storyboard photo."""

import base64
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import yaml
from PIL import Image

from vdlc.config import load_config
from vdlc.lint import BlockedTerm
from vdlc.ollama import chat
from vdlc.ollama import post_json
from vdlc.vault import Film


class CanvasInputError(ValueError):
    """The film or the vision reply can't be turned into a canvas."""


@dataclass(frozen=True)
class SceneSpec:
    scene: str
    title: str
    layer: str
    action: list[str]
    dialogue: list[str]
    transcription: str
    guesses: list[str]
    bbox: list[float] | None


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
    return slug or "scene"


def scene_key(scene_id: str) -> str:
    return slugify(scene_id)


def scene_basename(scene_id: str, title: str) -> str:
    return f"{scene_key(scene_id)}-{slugify(title)}"


def vision_prompt() -> str:
    return (
        "You are reading a photo of a hand-drawn storyboard page for a short film. "
        "Reply with JSON only, with exactly these keys: title, logline, scenes, characters, props. "
        "scenes is a list in story order; each scene has: scene (short id such as 1 or 2A), "
        "title, layer (reality, daydream or title-card), action (list of short sentences), "
        "dialogue (list of lines, in the language written), transcription (the handwriting, "
        "word for word), guesses (list of words or phrases you could not read with certainty), "
        "bbox ([x0, y0, x1, y1], the scene's drawing on this photo, normalised 0-1). "
        "characters is a list of {id, name, look}; id is lowercase-with-dashes. "
        "props is a list of {id, forms}; forms lists each version of the prop. "
        "Put any word you are unsure of in guesses instead of inventing it. "
        "Never name real actors, films or brands."
    )


def encode_image(path: Path) -> str:
    return base64.b64encode(Path(path).read_bytes()).decode("ascii")


def request_page(
    source: Path,
    prompt: str,
    post_json: Callable[[str, dict[str, str], dict], dict] | None = None,
) -> dict:
    post_json_fn = post_json if post_json is not None else globals()["post_json"]
    return chat(
        prompt,
        model=load_config().vision_model,
        images=[encode_image(source)],
        as_json=True,
        post_json=post_json_fn,
    )


def _text(value) -> str:
    return str(value or "")


def _texts(value) -> list[str]:
    return [str(item) for item in value] if isinstance(value, list) else []


def _bbox(value) -> list[float] | None:
    if (
        isinstance(value, list)
        and len(value) == 4
        and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in value)
    ):
        return [float(v) for v in value]
    return None


def parse_reply(reply: dict) -> tuple[list[SceneSpec], list[dict], list[dict]]:
    raw_scenes = reply.get("scenes") if isinstance(reply, dict) else None
    if not isinstance(raw_scenes, list) or not raw_scenes:
        raise CanvasInputError("vision reply has no scenes")
    scenes = []
    for raw in raw_scenes:
        if not isinstance(raw, dict):
            raise CanvasInputError("vision reply has a scene that is not an object")
        scenes.append(
            SceneSpec(
                scene=_text(raw.get("scene")),
                title=_text(raw.get("title")),
                layer=_text(raw.get("layer")),
                action=_texts(raw.get("action")),
                dialogue=_texts(raw.get("dialogue")),
                transcription=_text(raw.get("transcription")),
                guesses=_texts(raw.get("guesses")),
                bbox=_bbox(raw.get("bbox")),
            )
        )
    return scenes, list(reply.get("characters") or []), list(reply.get("props") or [])


def crop_bbox(bbox: list[float] | None, image_size: tuple[int, int]) -> tuple[int, int, int, int] | None:
    if bbox is None or len(bbox) != 4:
        return None
    try:
        x0, y0, x1, y1 = (min(1.0, max(0.0, float(v))) for v in bbox)
    except (TypeError, ValueError):
        return None
    if (x1 - x0) * (y1 - y0) < 0.05:
        return None
    width, height = image_size
    left, top = int(round(x0 * width)), int(round(y0 * height))
    right, bottom = int(round(x1 * width)), int(round(y1 * height))
    if right <= left or bottom <= top:
        return None
    return left, top, right, bottom


def write_crop(source: Path, target: Path, bbox: list[float] | None, force: bool = False) -> bool:
    with Image.open(source) as opened:
        image = opened.convert("RGB")
    box = crop_bbox(bbox, image.size)
    if box is None:
        return False
    if target.exists() and not force:
        return True
    target.parent.mkdir(parents=True, exist_ok=True)
    image.crop(box).save(target, format="JPEG", quality=85)
    return True


def write_scene(
    film: Film,
    spec: SceneSpec,
    *,
    character_id: str | None,
    prop_id: str | None,
    sketch_rel: str,
    order: int,
    force: bool = False,
) -> tuple[Path, bool]:
    basename = scene_basename(spec.scene, spec.title)
    path = film.path / "scenes" / f"{basename}.md"
    if path.exists() and not force:
        return path, False
    meta = {
        "type": "scene",
        "film": film.path.name,
        "scene": spec.scene,
        "title": spec.title,
        "layer": spec.layer,
        "order": order,
        "character": f"[[{character_id}]]" if character_id else "",
        "prop": f"[[{prop_id}]]" if prop_id else "",
        "style": "[[2p5d-ink]]",
        "sketch": sketch_rel,
        "status": "draft",
    }
    action = [f"- {line}" for line in spec.action] + [f"- [guess: {guess}]" for guess in spec.guesses]
    dialogue = [f"- {line}" for line in spec.dialogue]
    lines = [
        "---",
        yaml.safe_dump(meta, sort_keys=False, allow_unicode=True).rstrip("\n"),
        "---",
        "",
        f"# Scene {spec.scene} · {spec.title}",
        "",
    ]
    if spec.transcription:
        lines += ["## Transcribed from the notebook", "", *[f"> {t}" for t in spec.transcription.splitlines()], ""]
    lines += ["## Action", "", *action, "", "## Dialogue", "", *dialogue, "", "## Ad slots", "", "None marked.", ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path, True
