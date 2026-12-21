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
from vdlc.lint import BlockedTerm, blocklist, lint_prompt
from vdlc.ollama import chat
from vdlc.ollama import post_json
from vdlc.report import Report
from vdlc.vault import Film, load_film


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


def reply_title_logline(reply: dict) -> tuple[str, str]:
    if not isinstance(reply, dict):
        return "", ""
    title = reply.get("title")
    logline = reply.get("logline")
    return (
        title.strip() if isinstance(title, str) else "",
        logline.strip() if isinstance(logline, str) else "",
    )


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


@dataclass(frozen=True)
class SceneRecord:
    scene: str
    title: str
    layer: str
    path: Path
    sketch: Path | None
    character_id: str | None
    prop_id: str | None


KNOWN_CARD_NODES: dict[str, tuple[str, int]] = {
    "dad-v2": ("card-dad", 100),
    "bag-chevron": ("card-bag", 860),
    "2p5d-ink": ("card-style", 1620),
    "ip-blocklist": ("card-ip", 2380),
}


def _forms_text(forms) -> str:
    if isinstance(forms, list):
        text = "; ".join(str(item) for item in forms)
    elif isinstance(forms, dict):
        text = "; ".join(f"{key}: {value}" for key, value in forms.items())
    else:
        text = str(forms or "")
    return text.replace("|", "/").replace("\r\n", " ").replace("\n", " ")


def _character_card_text(card_id: str, look: str) -> str:
    return (
        f"---\ntype: character\nid: {card_id}\nface_refs: []\n---\n\n"
        f"# {card_id}\n\n## Prompt text (compiled into every shot)\n\n> {look}\n"
    )


def _prop_card_text(card_id: str, forms_text: str) -> str:
    return (
        f"---\ntype: prop\nid: {card_id}\nrefs: []\n---\n\n"
        f"# {card_id}\n\n| Form | Where | Description |\n|---|---|---|\n| {forms_text} |  |  |\n"
    )


def ensure_cards(film: Film, characters: list[dict], props: list[dict], terms: list[str]) -> dict[str, Path]:
    paths = {card_id: card.path for card_id, card in film.cards.items()}
    for item in characters:
        card_id = str(item.get("id") or "") if isinstance(item, dict) else ""
        if not card_id or card_id in paths:
            continue
        look = str(item.get("look") or "")
        lint_prompt(look, terms)
        path = film.root / "cards/characters" / f"{card_id}.md"
        if path.exists():
            raise CanvasInputError(f"card path exists without id: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_character_card_text(card_id, look), encoding="utf-8")
        paths[card_id] = path
    for item in props:
        card_id = str(item.get("id") or "") if isinstance(item, dict) else ""
        if not card_id or card_id in paths:
            continue
        forms_text = _forms_text(item.get("forms"))
        lint_prompt(forms_text, terms)
        path = film.root / "cards/props" / f"{card_id}.md"
        if path.exists():
            raise CanvasInputError(f"card path exists without id: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_prop_card_text(card_id, forms_text), encoding="utf-8")
        paths[card_id] = path
    for required in ("2p5d-ink", "ip-blocklist"):
        if required not in paths:
            raise CanvasInputError(f"required card missing: {required}")
    return paths


def build_canvas(
    film: Film,
    records: list[SceneRecord],
    card_paths: dict[str, Path],
    *,
    title: str = "",
    logline: str = "",
) -> dict:
    def _clean(value: object) -> str:
        return value.strip() if isinstance(value, str) else ""

    resolved_title = _clean(title) or film.path.name
    scene_titles: list[str] = []
    for record in records:
        scene_title = _clean(record.title)
        if scene_title:
            scene_titles.append(scene_title)
    resolved_logline = _clean(logline) or "; ".join(scene_titles) or film.path.name
    title_node = {
        "id": "title",
        "type": "text",
        "x": 0,
        "y": -420,
        "width": 1000,
        "height": 300,
        "text": f"# {resolved_title}\n\n{resolved_logline}",
    }
    nodes: list[dict] = []
    edges: list[dict] = []
    film_rel = film.path.relative_to(film.root).as_posix()
    keys = [scene_key(record.scene) for record in records]
    for i, (record, key) in enumerate(zip(records, keys)):
        group_x = 520 * i
        nodes.append({"id": f"g-{key}", "type": "group",
                      "label": f"Scene {record.scene} · {record.title} ({record.layer})",
                      "x": group_x, "y": 0, "width": 440, "height": 760})
        nodes.append({"id": f"sc-{key}", "type": "file", "file": f"{film_rel}/scenes/{record.path.name}",
                      "x": group_x + 20, "y": 300, "width": 400, "height": 440})
        if record.sketch is not None:
            nodes.append({"id": f"sk-{key}", "type": "file",
                          "file": record.sketch.relative_to(film.root).as_posix(),
                          "x": group_x + 20, "y": 40, "width": 400, "height": 220})
    ordered: list[str] = []
    for record in records:
        for card_id in (record.character_id, record.prop_id):
            if card_id and card_id not in ordered:
                ordered.append(card_id)
    for card_id in ("2p5d-ink", "ip-blocklist"):
        if card_id not in ordered:
            ordered.append(card_id)
    node_ids: dict[str, str] = {}
    new_index = 0
    for card_id in ordered:
        if card_id not in card_paths:
            continue
        if card_id in KNOWN_CARD_NODES:
            node_id, x = KNOWN_CARD_NODES[card_id]
        else:
            node_id, x = f"card-{card_id}", 100 + 760 * (4 + new_index)
            new_index += 1
        node_ids[card_id] = node_id
        nodes.append({"id": node_id, "type": "file",
                      "file": card_paths[card_id].relative_to(film.root).as_posix(),
                      "x": x, "y": 1000, "width": 520, "height": 420})
    for prev_key, next_key in zip(keys, keys[1:]):
        edges.append({"id": f"flow-{prev_key}-{next_key}", "fromNode": f"g-{prev_key}", "fromSide": "right",
                      "toNode": f"g-{next_key}", "toSide": "left", "toEnd": "arrow"})
    for record, key in zip(records, keys):
        for card_id, label in ((record.character_id, "character"), (record.prop_id, "prop"), ("2p5d-ink", "style")):
            if not card_id or card_id not in node_ids:
                continue
            node_id = node_ids[card_id]
            edges.append({"id": f"{key}-{node_id.removeprefix('card-')}", "fromNode": f"sc-{key}",
                          "fromSide": "bottom", "toNode": node_id, "toSide": "top", "toEnd": "arrow",
                          "label": label})
    if "card-style" in node_ids.values() and "card-ip" in node_ids.values():
        edges.append({"id": "style-ip", "fromNode": "card-style", "fromSide": "right", "toNode": "card-ip",
                      "toSide": "left", "toEnd": "arrow", "label": "banned words"})
    return {"nodes": [title_node, *nodes], "edges": edges}


def canvas_film(
    film_path: str | Path,
    force: bool = False,
    post_json: Callable[[str, dict[str, str], dict], dict] | None = None,
) -> tuple[Report, bool]:
    post_json_fn = post_json if post_json is not None else globals()["post_json"]
    film = load_film(film_path)
    report = Report(f"VDLC canvas: {film_path}")
    if film.canvas is not None and not force:
        report.add("ok", "story.canvas", "exists")
        return report, True
    terms = blocklist(film.root)
    try:
        lint_prompt(vision_prompt(), terms)
    except BlockedTerm as exc:
        report.add("fail", "vision prompt", f"blocked term {exc.term}")
        return report, False
    sources = sorted((film.path / "sources").glob("*.jpg"))
    if not sources:
        raise CanvasInputError(f"no sources/*.jpg in {film.path / 'sources'}")
    pages = []
    collected_title = ""
    collected_logline = ""
    for source in sources:
        reply = request_page(source, vision_prompt(), post_json=post_json_fn)
        page_title, page_logline = reply_title_logline(reply)
        if not collected_title:
            collected_title = page_title
        if not collected_logline:
            collected_logline = page_logline
        scenes, characters, props = parse_reply(reply)
        if not scenes:
            raise CanvasInputError("vision reply has no scenes")
        pages.append((source, scenes, characters, props))
        report.add("ok", f"source {source.name}", f"{len(scenes)} scenes read")
    all_characters = [c for page in pages for c in page[2]]
    all_props = [p for page in pages for p in page[3]]
    try:
        card_paths = ensure_cards(film, all_characters, all_props, terms)
    except BlockedTerm as exc:
        report.add("fail", "card prompt", f"blocked term {exc.term}")
        return report, False
    records: list[SceneRecord] = []
    order = 1
    for page_source, page_scenes, page_characters, page_props in pages:
        character_id = str(page_characters[0].get("id")) if page_characters else None
        prop_id = str(page_props[0].get("id")) if page_props else None
        for spec in page_scenes:
            basename = scene_basename(spec.scene, spec.title)
            scene_path = film.path / "scenes" / f"{basename}.md"
            sketch_path = film.path / "sketches" / f"{basename}.jpg"
            has_crop = write_crop(page_source, sketch_path, spec.bbox, force=force)
            sketch_rel = f"../sketches/{basename}.jpg" if has_crop else ""
            write_scene(film, spec, character_id=character_id, prop_id=prop_id,
                        sketch_rel=sketch_rel, order=order, force=force)
            records.append(SceneRecord(scene=spec.scene, title=spec.title, layer=spec.layer, path=scene_path,
                                       sketch=sketch_path if has_crop else None,
                                       character_id=character_id, prop_id=prop_id))
            report.add("ok", f"scene {spec.scene}", f"{scene_path.name}{' + sketch' if has_crop else ''}")
            order += 1
    canvas = build_canvas(
        film,
        records,
        card_paths,
        title=collected_title,
        logline=collected_logline,
    )
    name = "story.generated.canvas" if force and (film.path / "story.canvas").exists() else "story.canvas"
    target = film.path / name
    target.write_text(json.dumps(canvas, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    from vdlc.__main__ import check_film

    _check_report, clean = check_film(film.path, film.root)
    if not clean:
        report.add("fail", "check", "check failed")
        return report, False
    report.add("ok", "canvas", f"wrote {target.name}")
    return report, True
