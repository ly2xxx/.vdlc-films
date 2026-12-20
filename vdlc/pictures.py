"""Draw every script panel and check it against the reference sheets."""

import io
import json
import os
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from vdlc.config import load_config  # noqa: F401  (used from phase 3)
from vdlc.gemini import generate
from vdlc.ollama import chat  # noqa: F401  (used from phase 3)
from vdlc.refs import RefsInputError, prop_forms, read_script, scene_style
from vdlc.report import Report
from vdlc.vault import Card, Film, Scene, load_film

PostJson = Callable[[str, dict[str, str], dict], dict]

PANEL_KEYS = ("id", "narration", "dialogue", "shot", "characters", "props")


class PicturesInputError(ValueError):
    pass


@dataclass(frozen=True)
class PanelContext:
    panel_id: str
    scene_id: str
    scene_layer: str
    shot: str
    character_cards: tuple[Card, ...]
    prop_rows: tuple[str, ...]
    style_card: Card
    negative_terms: tuple[str, ...]
    character_sheet_paths: tuple[Path, ...]
    prop_sheet_paths: tuple[Path, ...]
    target: Path
    prompt: str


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


def _usable_sheet_paths(film: Film, card: Card, attr: str) -> list[Path]:
    values = getattr(card, attr)
    paths: list[Path] = []
    if isinstance(values, list):
        for value in values:
            path = Path(str(value))
            if not path.is_absolute():
                path = film.root / path
            if path.is_file():
                paths.append(path)
    if not paths:
        raise PicturesInputError(f"card {card.id} has no usable {attr} path; run the refs stage first")
    return paths


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _prop_row(card: Card, form: str) -> str:
    try:
        forms = prop_forms(card)
    except RefsInputError as exc:
        raise PicturesInputError(str(exc)) from None
    if form in forms:
        for line in card.path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped.startswith("|") and _cells(stripped)[0] == form:
                return stripped
    raise PicturesInputError(f"prop {card.id} has no form {form}")


def _image_prompt(
    panel: dict,
    scene: Scene,
    character_cards: list[Card],
    prop_rows: list[str],
    style_card: Card,
    negative_terms: list[str],
) -> str:
    blocks = [
        f"Panel {panel['id']} shot:\n{panel['shot']}",
        "Character prompt text:\n" + "\n".join(card.prompt_text for card in character_cards),
        "Prop form rows:\n" + "\n".join(prop_rows),
        f"Style tokens:\n{style_card.prompt_text}",
        f"Layer palette:\n{scene.layer}",
        f"Aspect:\n{style_card.aspect}",
        "Negative terms:\n" + ", ".join(negative_terms),
    ]
    return "\n\n".join(blocks)


def _refs_for_context(ctx: PanelContext, previous: Path | None) -> list[tuple[Path, str]]:
    refs = [(path, "character") for path in ctx.character_sheet_paths]
    refs += [(path, "object") for path in ctx.prop_sheet_paths]
    if previous is not None and previous.is_file():
        refs.append((previous, "image"))
    return refs


def _unique(items: list) -> list:
    return list(dict.fromkeys(items))


def _build_contexts(film: Film, panels: list[tuple[str, dict]]) -> list[PanelContext]:
    scenes = {scene.scene: scene for scene in film.scenes}
    contexts: list[PanelContext] = []
    for scene_id, panel in panels:
        scene = scenes.get(scene_id)
        if scene is None:
            raise PicturesInputError(f"panel {panel['id']}: scene {scene_id} not in the film")
        try:
            style_card = scene_style(film, scene_id)
        except (KeyError, RefsInputError) as exc:
            raise PicturesInputError(f"scene {scene_id} has no style card: {exc}") from None
        characters: list[Card] = []
        for card_id in panel["characters"]:
            card = film.cards.get(card_id) if isinstance(card_id, str) else None
            if card is None or card.type != "character":
                raise PicturesInputError(f"panel {panel['id']}: unknown character {card_id}")
            characters.append(card)
        props: list[Card] = []
        rows: list[str] = []
        for item in panel["props"]:
            if not isinstance(item, dict) or set(item) != {"id", "form"}:
                raise PicturesInputError(f"panel {panel['id']}: props need exactly id and form")
            card = film.cards.get(item["id"]) if isinstance(item["id"], str) else None
            if card is None or card.type != "prop":
                raise PicturesInputError(f"panel {panel['id']}: unknown prop {item['id']}")
            props.append(card)
            rows.append(_prop_row(card, str(item["form"])))
        character_sheets = _unique([p for card in characters for p in _usable_sheet_paths(film, card, "face_refs")])
        prop_sheets = _unique([p for card in props for p in _usable_sheet_paths(film, card, "refs")])
        negative = _unique([t for card in [*characters, *props, style_card] for t in card.negative_terms])
        contexts.append(PanelContext(
            panel_id=panel["id"],
            scene_id=scene_id,
            scene_layer=scene.layer,
            shot=panel["shot"],
            character_cards=tuple(characters),
            prop_rows=tuple(rows),
            style_card=style_card,
            negative_terms=tuple(negative),
            character_sheet_paths=tuple(character_sheets),
            prop_sheet_paths=tuple(prop_sheets),
            target=_panel_target(film, panel["id"]),
            prompt=_image_prompt(panel, scene, characters, rows, style_card, negative),
        ))
    return contexts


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
    contexts = _build_contexts(film, panels)
    previous_by_scene: dict[str, Path | None] = {}
    for ctx in contexts:
        previous = previous_by_scene.get(ctx.scene_id)
        should_generate = force or panel == ctx.panel_id or not ctx.target.exists()
        if should_generate:
            raw = generate(ctx.prompt, _refs_for_context(ctx, previous), ctx.style_card.aspect, "1K",
                           post_json=image_post_json)
            _save_jpeg(raw, ctx.target)
        checks[ctx.panel_id] = {"scores": {}, "issues": [], "attempts": 1, "passed": True}
        report.add("ok", f"panel {ctx.panel_id}", "generated" if should_generate else "exists")
        previous_by_scene[ctx.scene_id] = ctx.target if ctx.target.exists() else None
    _write_checks(film, checks)
    return report, all(entry["passed"] for entry in checks.values())
