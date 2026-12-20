"""Draw one reference sheet per character and prop the script uses."""

import base64
import io
import json
import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

from vdlc.config import Config, load_config, resolve_backend
from vdlc.gemini import generate
from vdlc.lint import BlockedTerm, blocklist, lint_prompt
from vdlc.ollama import chat
from vdlc.report import Report
from vdlc.vault import Card, Film, load_film


class RefsInputError(ValueError):
    pass


@dataclass(frozen=True)
class RefPlan:
    card: Card
    key: str
    target: Path
    image_prompt: str
    vision_prompt: str


def read_script(film: Film) -> dict:
    path = film.path / "book/script.json"
    if not path.is_file():
        raise RefsInputError(f"missing {path}; run the script stage first")
    try:
        data: Any = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RefsInputError(f"cannot read {path}: {exc}") from None
    if not isinstance(data, dict) or not isinstance(data.get("scenes"), list):
        raise RefsInputError(f"{path} has no scenes list")
    return data


def _scene_card_ids(scene: dict) -> tuple[list[str], list[str]]:
    if not isinstance(scene, dict) or not isinstance(scene.get("scene"), str) or not isinstance(scene.get("panels"), list):
        raise RefsInputError("script scene must have a scene id and a panels list")
    characters: list[str] = []
    props: list[str] = []
    for panel in scene["panels"]:
        if not isinstance(panel, dict):
            raise RefsInputError(f"scene {scene['scene']} has a panel that is not an object")
        chars = panel.get("characters", [])
        if not isinstance(chars, list) or not all(isinstance(c, str) for c in chars):
            raise RefsInputError(f"scene {scene['scene']} panel characters must be a list of ids")
        characters.extend(chars)
        prop_items = panel.get("props", [])
        if not isinstance(prop_items, list) or not all(
            isinstance(p, dict) and isinstance(p.get("id"), str) for p in prop_items
        ):
            raise RefsInputError(f"scene {scene['scene']} panel props must be a list of {{id, form}}")
        props.extend(p["id"] for p in prop_items)
    return characters, props


def _unique(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))


def selected_ids(script: dict) -> tuple[list[str], list[str]]:
    characters: list[str] = []
    props: list[str] = []
    for scene in script.get("scenes", []):
        chars, prop_ids = _scene_card_ids(scene)
        characters.extend(chars)
        props.extend(prop_ids)
    return _unique(characters), _unique(props)


def resolve_cards(film: Film, character_ids: list[str], prop_ids: list[str]) -> list[Card]:
    cards = []
    for wanted, ids in (("character", character_ids), ("prop", prop_ids)):
        for card_id in ids:
            card = film.cards.get(card_id)
            if card is None or card.type != wanted:
                raise RefsInputError(f"script uses unknown {wanted} card id: {card_id}")
            cards.append(card)
    return cards


def scene_style(film: Film, scene_id: str) -> Card:
    scene = next((s for s in film.scenes if s.scene == scene_id), None)
    if scene is None or not scene.style:
        raise RefsInputError(f"scene {scene_id} has no style link")
    try:
        card = film.resolve_link(scene.style)
    except KeyError:
        raise RefsInputError(f"scene {scene_id} style {scene.style} not found") from None
    if card.type != "style":
        raise RefsInputError(f"scene {scene_id} style {scene.style} is not a style card")
    return card


def style_prompts_for_card(film: Film, script: dict, card_id: str) -> list[str]:
    styles: dict[str, str] = {}
    for scene in script.get("scenes", []):
        chars, prop_ids = _scene_card_ids(scene)
        if card_id in chars or card_id in prop_ids:
            style = scene_style(film, scene["scene"])
            styles.setdefault(style.id, style.prompt_text)
    if not styles:
        raise RefsInputError(f"no style found for card {card_id}")
    return list(styles.values())


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def prop_forms(card: Card) -> list[str]:
    lines = card.path.read_text(encoding="utf-8").splitlines()
    forms: list[str] = []
    in_table = False
    for line in lines:
        stripped = line.strip()
        is_row = stripped.startswith("|") and stripped.endswith("|")
        if not in_table:
            if is_row and _cells(stripped)[0].lower() == "form":
                in_table = True
            continue
        if not is_row:
            break
        cells = _cells(stripped)
        if all(set(c) <= set("-: ") for c in cells):
            continue
        if cells[0]:
            forms.append(cells[0])
    if not forms:
        raise RefsInputError(f"prop card {card.id} has no | Form | table rows")
    return forms


def character_image_prompt(card: Card, style_prompts: list[str]) -> str:
    return (
        f"Character reference sheet for one person: {card.prompt_text}.\n"
        "Show the same person three times, side by side: front view, three-quarter view and side view, "
        "full body, standing, neutral background, even light, no text or labels.\n"
        "Style tokens:\n" + "\n".join(style_prompts)
    )


def prop_image_prompt(card: Card, forms: list[str]) -> str:
    lines = ["Product reference sheet for one prop, every form side by side on a neutral background."]
    if card.prompt_text:
        lines.append(f"Prop: {card.prompt_text}")
    lines.append("Forms:")
    lines.extend(f"- {form}" for form in forms)
    lines.append("Same colourway in every form; the emblem is clearly visible on each form. No text or labels.")
    return "\n".join(lines)


def vision_prompt(card: Card, forms: list[str] | None = None) -> str:
    described = "\n".join(f"- {f}" for f in forms) if forms else card.prompt_text
    lines = [
        f"Check this reference sheet for the {card.type} card {card.id}.",
        f"It should match:\n{described}",
        "It must have no text artefacts (no letters, captions, watermarks).",
    ]
    if card.type == "character":
        lines.append("It must show exactly one person (the same person in each view).")
    lines.append(
        'Reply with JSON only: {"matches_card": true, "no_text_artifacts": true, "one_person": true, "reason": ""}. '
        "Set a key to false when the sheet fails it and say why in reason. one_person is ignored for props."
    )
    return "\n".join(lines)


def ref_key(card: Card) -> str:
    if card.type == "character":
        return "face_refs"
    if card.type == "prop":
        return "refs"
    raise RefsInputError(f"card {card.id} is a {card.type}, not a character or prop")


def ref_values(card: Card) -> list:
    values = card.face_refs if card.type == "character" else card.refs if card.type == "prop" else []
    return values if isinstance(values, list) else []


def ref_path(film: Film, card: Card) -> Path:
    return film.root / "cards/refs" / f"{card.id}.jpg"


def find_ref_line(card_path: Path, key: str) -> tuple[int, re.Match[str]]:
    lines = card_path.read_bytes().decode("utf-8").splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise RefsInputError(f"{card_path} has no front matter")
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        raise RefsInputError(f"{card_path} front matter is not closed")
    pattern = re.compile(
        rf"^(?P<lead>[ \t]*{re.escape(key)}:[ \t]*)(?P<value>[^#\r\n]*?)(?P<trail>[ \t]*)(?P<comment>#.*?)?(?P<newline>\r?\n)?$"
    )
    for index in range(1, end):
        match = pattern.match(lines[index])
        if match:
            return index, match
    raise RefsInputError(f"{card_path} front matter has no {key}: line")


def build_plan(film: Film, script: dict, force: bool, terms: list[str]) -> tuple[list[RefPlan], list[Card], list[Card]]:
    character_ids, prop_ids = selected_ids(script)
    plans: list[RefPlan] = []
    skipped: list[Card] = []
    exists: list[Card] = []
    for card in resolve_cards(film, character_ids, prop_ids):
        if ref_values(card):
            skipped.append(card)
            continue
        target = ref_path(film, card)
        if target.exists() and not force:
            exists.append(card)
            continue
        if card.type == "character":
            image_prompt = character_image_prompt(card, style_prompts_for_card(film, script, card.id))
            check_prompt = vision_prompt(card)
        else:
            forms = prop_forms(card)
            image_prompt = prop_image_prompt(card, forms)
            check_prompt = vision_prompt(card, forms)
        lint_prompt(image_prompt, terms)
        lint_prompt(check_prompt, terms)
        key = ref_key(card)
        find_ref_line(card.path, key)
        plans.append(RefPlan(card=card, key=key, target=target, image_prompt=image_prompt, vision_prompt=check_prompt))
    return plans, skipped, exists


def vision_passed(card: Card, reply: dict) -> tuple[bool, str]:
    if not isinstance(reply, dict):
        return False, "vision reply is not an object"
    ok = reply.get("matches_card") is True and reply.get("no_text_artifacts") is True
    if card.type == "character":
        ok = ok and reply.get("one_person") is True
    return (True, "") if ok else (False, str(reply.get("reason", "")))


def save_sheet_jpeg(raw: bytes, target: Path) -> None:
    with Image.open(io.BytesIO(raw)) as opened:
        image = opened.convert("RGB")
    fitted = ImageOps.fit(image, (1536, 1024), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".tmp")
    fitted.save(tmp, format="JPEG", quality=85)
    os.replace(tmp, target)


def set_ref_value(card_path: Path, key: str, value: str) -> None:
    lines = card_path.read_bytes().decode("utf-8").splitlines(keepends=True)
    index, match = find_ref_line(card_path, key)
    lines[index] = (
        match.group("lead") + '["' + value + '"]' + match.group("trail")
        + (match.group("comment") or "") + (match.group("newline") or "")
    )
    card_path.write_bytes("".join(lines).encode("utf-8"))


def _sketch_note(cfg: Config) -> str:
    if cfg.image_backend == "sketch":
        return "sketch draft: VDLC_IMAGE_BACKEND=sketch"
    return "sketch draft: no GEMINI_API_KEY, no reference sheets"


def refs_film(
    film_path: str | Path,
    force: bool = False,
    image_post_json: Callable[[str, dict[str, str], dict], dict] | None = None,
    vision_post_json: Callable[[str, dict[str, str], dict], dict] | None = None,
) -> tuple[Report, bool]:
    report = Report(f"VDLC refs: {film_path}")
    film = load_film(film_path)
    cfg = load_config()
    backend = resolve_backend(cfg)
    if backend == "sketch":
        script = read_script(film)
        report.add("warn", "backend", _sketch_note(cfg))
        character_ids, prop_ids = selected_ids(script)
        for card_id in [*character_ids, *prop_ids]:
            report.add("ok", card_id, "sketch draft: no sheet")
        return report, True
    script = read_script(film)
    terms = blocklist(film.root)
    try:
        plans, skipped, exists = build_plan(film, script, force, terms)
    except BlockedTerm as exc:
        report.add("fail", "ip-blocklist", f"blocked term {exc.term}")
        return report, False
    for card in skipped:
        report.add("ok", f"{card.type} {card.id}", "skipped: existing personal refs")
    for card in exists:
        report.add("ok", f"{card.type} {card.id}", "exists")
    clean = True
    for plan in plans:
        reason = ""
        for attempt in range(3):
            raw = generate(plan.image_prompt, [], "3:2", "1K", post_json=image_post_json)
            encoded = base64.b64encode(raw).decode("ascii")
            if vision_post_json is None:
                reply = chat(plan.vision_prompt, cfg.vision_model, images=[encoded], as_json=True)
            else:
                reply = chat(plan.vision_prompt, cfg.vision_model, images=[encoded], as_json=True,
                             post_json=vision_post_json)
            passed, reason = vision_passed(plan.card, reply)
            if passed:
                save_sheet_jpeg(raw, plan.target)
                set_ref_value(plan.card.path, plan.key, f"cards/refs/{plan.card.id}.jpg")
                note = "generated" if attempt == 0 else f"generated after {attempt} redraw(s)"
                report.add("ok", f"{plan.card.type} {plan.card.id}", note)
                break
        else:
            clean = False
            report.add("fail", f"{plan.card.type} {plan.card.id}",
                       f"vision check failed after 3 generations: {reason}")
    return report, clean
