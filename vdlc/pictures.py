"""Draw every script panel and check it against the reference sheets."""

import base64
import io
import json
import os
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image

from vdlc.config import Config, load_config, resolve_backend
from vdlc.gemini import generate
from vdlc.lint import BlockedTerm, blocklist, lint_prompt
from vdlc.ollama import chat
from vdlc.refs import RefsInputError, prop_forms, read_script, scene_style
from vdlc.report import Report
from vdlc.vault import Card, Film, Scene, load_film

PostJson = Callable[[str, dict[str, str], dict], dict]

PANEL_KEYS = ("id", "narration", "dialogue", "shot", "characters", "props")
MAX_IMAGES_DEFAULT = 40
SCORE_KEYS = ("face", "prop", "style", "story")
VISION_PROMPT = (
    "The first image is a picture-book panel. The other images are the reference sheets for its "
    "characters and props. Score how well the panel matches them, each from 0 to 10: face (the "
    "character's face, hair and build match the sheet), prop (each prop matches its sheet, emblem "
    "included), style (the drawing style matches the sheets), story (the picture is clear and has no "
    "text artefacts or extra limbs). Use 10 when the panel has no character or prop to compare. "
    'Reply with JSON only: {"face": n, "prop": n, "style": n, "story": n, "issues": ["..."]}, '
    "where issues lists each concrete thing to fix, or is empty."
)


class PicturesInputError(ValueError):
    pass


def _max_images() -> int:
    raw = os.environ.get("VDLC_MAX_IMAGES", str(MAX_IMAGES_DEFAULT))
    try:
        value = int(raw)
    except ValueError:
        value = -1
    if value < 0:
        raise PicturesInputError("VDLC_MAX_IMAGES must be a non-negative integer")
    return value


def _prompt_is_blocked(prompt: str, terms: list[str]) -> str | None:
    try:
        lint_prompt(prompt, terms)
    except BlockedTerm as exc:
        return exc.term
    return None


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
    try:
        script = read_script(film)
    except (FileNotFoundError, OSError, json.JSONDecodeError, ValueError) as exc:
        raise PicturesInputError(f"book/script.json: {exc}") from None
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


def _b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


def _parse_scores(reply: Any) -> dict:
    if not isinstance(reply, dict):
        raise ValueError("vision reply is not a JSON object")
    scores = {}
    for key in SCORE_KEYS:
        value = reply.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 10:
            raise ValueError(f"vision reply field {key} must be a number from 0 to 10")
        scores[key] = value
    issues = reply.get("issues")
    if not isinstance(issues, list) or not all(isinstance(issue, str) for issue in issues):
        raise ValueError("vision reply field issues must be a list of strings")
    return {"scores": scores, "issues": issues}


def _scores_pass(scores: dict) -> bool:
    return all(key in scores and scores[key] >= 7 for key in SCORE_KEYS)


def _prompt_with_issues(base: str, issues: list[str]) -> str:
    return base + "\n\nPrevious issues to fix:\n" + "\n".join(f"- {issue}" for issue in issues)


def _score_picture(target: Path, sheet_paths: list[Path], cfg: Config, vision_post_json: PostJson | None) -> dict:
    images = [_b64(target), *(_b64(path) for path in sheet_paths)]
    if vision_post_json is None:
        reply = chat(VISION_PROMPT, cfg.vision_model, images=images, as_json=True)
    else:
        reply = chat(VISION_PROMPT, cfg.vision_model, images=images, as_json=True, post_json=vision_post_json)
    return _parse_scores(reply)


def _process_context(
    ctx: PanelContext,
    *,
    cfg: Config,
    previous: Path | None,
    must_generate: bool,
    terms: list[str],
    image_calls: list[int],
    max_images: int,
    image_post_json: PostJson | None,
    vision_post_json: PostJson | None,
) -> dict:
    prompt = ctx.prompt
    attempts = 0
    last_scores: dict = {}
    last_issues: list[str] = []
    need_generate = must_generate or not ctx.target.exists()
    sheets = [*ctx.character_sheet_paths, *ctx.prop_sheet_paths]
    while attempts < 3:
        if need_generate:
            term = _prompt_is_blocked(prompt, terms)
            if term is not None:
                return {"scores": last_scores, "issues": last_issues + [f"blocked term {term}"],
                        "attempts": attempts, "passed": False, "backend": "gemini", "blocked_term": term}
            if image_calls[0] >= max_images:
                return {"scores": last_scores,
                        "issues": last_issues + [f"VDLC_MAX_IMAGES={max_images} reached"],
                        "attempts": attempts, "passed": False, "backend": "gemini"}
            image_calls[0] += 1
            try:
                raw = generate(prompt, _refs_for_context(ctx, previous), ctx.style_card.aspect, "1K",
                               post_json=image_post_json)
                _save_jpeg(raw, ctx.target)
            except Exception as exc:  # noqa: BLE001 - a failed draw is a failed attempt
                attempts += 1
                last_scores, last_issues = {}, [str(exc)]
                prompt = _prompt_with_issues(ctx.prompt, last_issues)
                need_generate = True
                continue
        attempts += 1
        try:
            result = _score_picture(ctx.target, sheets, cfg, vision_post_json)
        except Exception as exc:  # noqa: BLE001 - a bad vision reply is a failed attempt
            last_scores, last_issues = {}, [str(exc)]
        else:
            last_scores, last_issues = result["scores"], result["issues"]
        if _scores_pass(last_scores):
            return {"scores": last_scores, "issues": last_issues, "attempts": attempts, "passed": True, "backend": "gemini"}
        prompt = _prompt_with_issues(ctx.prompt, last_issues)
        need_generate = True
    return {"scores": last_scores, "issues": last_issues, "attempts": attempts, "passed": False, "backend": "gemini"}


def _read_checks(film: Film) -> dict[str, dict]:
    path = film.path / "book" / "checks.json"
    if not path.exists():
        return {}
    try:
        checks = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PicturesInputError(f"cannot read {path}: {exc}") from None
    if not isinstance(checks, dict):
        raise PicturesInputError(f"{path} must be a JSON object")
    return checks


def _sketch_note(cfg: Config) -> str:
    if cfg.image_backend == "sketch":
        return "sketch draft: VDLC_IMAGE_BACKEND=sketch"
    return "sketch draft: no GEMINI_API_KEY, no reference sheets"


def _scene_for(film: Film, scene_id: str) -> Scene | None:
    for scene in film.scenes:
        if scene.scene == scene_id:
            return scene
    return None


def _sketch_source(film: Film, scene_id: str) -> Path | None:
    scene = _scene_for(film, scene_id)
    if scene is None or not scene.sketch:
        return None
    source = scene.path.parent / scene.sketch
    if not source.is_file() or source.stat().st_size == 0:
        return None
    return source


def _save_sketch_jpeg(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(source) as image:
        rgb = image.convert("RGB")
    rgb.thumbnail((1536, 1536), Image.Resampling.LANCZOS)
    rgb.save(target, format="JPEG", quality=85)


def _sketch_entry() -> dict:
    return {"scores": {}, "issues": [], "attempts": 0, "passed": True, "backend": "sketch"}


def _existing_entry() -> dict:
    return {"scores": {}, "issues": [], "attempts": 0, "passed": True, "backend": "existing"}


def _failed_sketch_entry(scene_id: str) -> dict:
    return {"scores": {}, "issues": [f"no sketch for scene {scene_id}"], "attempts": 0,
            "passed": False, "backend": "sketch"}


def _pictures_sketch(
    film: Film, cfg: Config, panels: list[tuple[str, dict]], force: bool, panel: str | None
) -> tuple[Report, bool]:
    report = Report(f"VDLC pictures: {film.path}")
    report.add("warn", "backend", _sketch_note(cfg))
    if panel is not None and not any(p["id"] == panel for _, p in panels):
        raise PicturesInputError(f"unknown panel {panel}")
    selected = [(scene_id, p) for scene_id, p in panels if panel is None or p["id"] == panel]
    checks = _read_checks(film)
    if not selected:
        _write_checks(film, {})
        return report, True
    failed = False
    for scene_id, panel_dict in selected:
        panel_id = panel_dict["id"]
        target = _panel_target(film, panel_id)
        keep = target.exists() and not force and panel != panel_id
        if keep:
            if panel_id not in checks:
                checks[panel_id] = _existing_entry()
            report.add("exists", f"panel {panel_id}", "existing picture kept")
            continue
        source = _sketch_source(film, scene_id)
        if source is None:
            checks[panel_id] = _failed_sketch_entry(scene_id)
            report.add("fail", f"panel {panel_id}", f"no sketch for scene {scene_id}")
            failed = True
            continue
        try:
            _save_sketch_jpeg(source, target)
        except OSError:
            entry = _failed_sketch_entry(scene_id)
            entry["issues"] = [f"unreadable sketch for scene {scene_id}"]
            checks[panel_id] = entry
            report.add("fail", f"panel {panel_id}", f"unreadable sketch for scene {scene_id}")
            failed = True
            continue
        checks[panel_id] = _sketch_entry()
        try:
            rel = source.resolve().relative_to(Path(film.root).resolve()).as_posix()
        except ValueError:
            rel = source.as_posix()
        report.add("ok", f"panel {panel_id}", f"sketch draft from {rel}")
    _write_checks(film, checks)
    return report, not failed


def pictures_film(
    film_path: str | Path,
    force: bool = False,
    panel: str | None = None,
    image_post_json: PostJson | None = None,
    vision_post_json: PostJson | None = None,
) -> tuple[Report, bool]:
    report = Report(f"VDLC pictures: {film_path}")
    film = load_film(film_path)
    backend_cfg = load_config()
    if resolve_backend(backend_cfg) == "sketch":
        return _pictures_sketch(film, backend_cfg, _read_panels(film), force, panel)
    panels = _read_panels(film)
    if panel is not None and panel not in {p["id"] for _, p in panels}:
        raise PicturesInputError(f"panel {panel} not in book/script.json")
    checks: dict[str, dict] = {}
    if not panels:
        _write_checks(film, checks)
        return report, True
    max_images = _max_images()
    contexts = _build_contexts(film, panels)
    terms = blocklist(film.root)
    for prompt in [*(ctx.prompt for ctx in contexts), VISION_PROMPT]:
        term = _prompt_is_blocked(prompt, terms)
        if term is not None:
            for ctx in contexts:
                checks[ctx.panel_id] = {"scores": {}, "issues": [f"blocked term {term}"],
                                        "attempts": 0, "passed": False, "backend": "gemini"}
                report.add("fail", f"panel {ctx.panel_id}", f"blocked term {term}")
            _write_checks(film, checks)
            return report, False
    cfg = load_config()
    image_calls = [0]
    blocked_term: str | None = None
    previous_by_scene: dict[str, Path | None] = {}
    for ctx in contexts:
        if blocked_term is not None:
            checks[ctx.panel_id] = {"scores": {}, "issues": [f"not run: blocked term {blocked_term}"],
                                    "attempts": 0, "passed": False, "backend": "gemini"}
            report.add("fail", f"panel {ctx.panel_id}", f"not run: blocked term {blocked_term}")
            continue
        previous = previous_by_scene.get(ctx.scene_id)
        entry = _process_context(
            ctx,
            cfg=cfg,
            previous=previous,
            must_generate=force or panel == ctx.panel_id,
            terms=terms,
            image_calls=image_calls,
            max_images=max_images,
            image_post_json=image_post_json,
            vision_post_json=vision_post_json,
        )
        blocked_term = entry.pop("blocked_term", None)
        checks[ctx.panel_id] = entry
        if entry["passed"]:
            report.add("ok", f"panel {ctx.panel_id}", f"attempts {entry['attempts']}")
        else:
            reason = "; ".join(entry["issues"]) or "scores below 7"
            report.add("fail", f"panel {ctx.panel_id}", f"attempts {entry['attempts']}: {reason}")
        previous_by_scene[ctx.scene_id] = ctx.target if ctx.target.exists() else None
    _write_checks(film, checks)
    return report, all(entry["passed"] for entry in checks.values())
