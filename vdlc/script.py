"""Write book/script.json and book/script.md: the story told panel by panel."""

import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

from vdlc.config import load_config
from vdlc.lint import BlockedTerm, blocklist, lint_prompt, planning_notes
from vdlc.ollama import chat, post_json
from vdlc.report import Report
from vdlc.vault import Card, Film, Scene, _sections, load_film

MAX_PANELS = 20
MAX_SCENE_PANELS = 4
MAX_NARRATION_WORDS = 40
HAN_PATTERN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
PANEL_KEYS = ("id", "narration", "dialogue", "shot", "characters", "props")
DIALOGUE_KEYS = ("speaker", "line", "gloss")
PROP_KEYS = ("id", "form")

SHOT_RULE = (
    "Each panel shot must describe only framing, action, and setting. "
    "Do not write character, prop, or style words in shot; those are added later from the cards."
)


class ScriptValidationError(ValueError):
    pass


def has_han(text: str) -> bool:
    return bool(HAN_PATTERN.search(text))


def _require_exact_keys(value: object, keys: tuple[str, ...], label: str) -> None:
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ScriptValidationError(f"{label} keys must be {', '.join(keys)}")


def dialogue_lines(section: str) -> list[str]:
    lines = []
    for line in (section or "").splitlines():
        stripped = line.strip()
        if not stripped.startswith("- "):
            continue
        text = stripped[2:].strip()
        if not text:
            continue
        if text.startswith("(") and text.endswith(")"):
            continue
        match = re.fullmatch(r"([^:]+):\s*(.+?)\s*\(([^()]*)\)", text)
        if match:
            spoken = match.group(2).strip()
            if spoken:
                lines.append(spoken)
                continue
        lines.append(text)
    return lines


def extract_title_logline(canvas: dict | None) -> tuple[str, str]:
    nodes = canvas.get("nodes") if isinstance(canvas, dict) else None
    node = None
    if isinstance(nodes, list):
        node = next((n for n in nodes if isinstance(n, dict) and n.get("id") == "title"), None)
    if node is None:
        raise ScriptValidationError("story.canvas has no title node")
    lines = str(node.get("text", "")).splitlines()
    index = next((i for i, line in enumerate(lines) if line.startswith("# ")), None)
    if index is None:
        raise ScriptValidationError("title node has no heading")
    title = lines[index][2:].strip()
    if " · " in title:
        title = title.split(" · ", 1)[0].strip()
    logline = next((line.strip() for line in lines[index + 1 :] if line.strip()), "")
    if not logline:
        raise ScriptValidationError("title node has no logline paragraph")
    return title, logline


def _wiki_id(link: str) -> str:
    match = re.search(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]", link)
    return match.group(1).strip() if match else link.strip()


def scene_cards(scene: Scene, film: Film) -> list[Card]:
    cards = []
    for field in ("character", "prop", "style"):
        link = getattr(scene, field)
        if not link:
            continue
        try:
            cards.append(film.resolve_link(link))
        except KeyError:
            raise ScriptValidationError(f"scene {scene.scene} {field} unresolved link {link}") from None
    return cards


def validate_scene_links(scene: Scene, film: Film) -> None:
    scene_cards(scene, film)


def story_action(action: str) -> str:
    """The scene's Action without [guess: …] markers or the "Card ids for this scene" line."""
    cleaned = re.sub(r" ?\[guess:[^\]]*\]", "", action)
    lines = []
    for line in cleaned.splitlines(keepends=True):
        if re.match(r"^\s*(?:-|\*|1\.)\s*Card ids for this scene\b", line):
            continue
        lines.append(line)
    return "".join(lines)


NARRATION_RULE = (
    "Narration tells only the story: never mention the notebook, the sketch, labels, guesses or open "
    "questions, and never use quotation marks."
)


def scene_prompt(scene: Scene, film: Film, title: str, logline: str, previous_panels: list[dict]) -> str:
    cards = scene_cards(scene, film)
    card_text = "\n\n".join(f"{card.type} card {card.id} prompt text:\n{card.prompt_text}" for card in cards)
    lines = dialogue_lines(scene.dialogue)
    parts = [
        f"You are writing one scene of a picture book for the short film \"{title}\".",
        f"Logline: {logline}",
        f"Scene {scene.scene}: {scene.title} (layer: {scene.layer})",
        f"Action:\n{story_action(scene.action)}",
        f"Dialogue:\n{scene.dialogue}",
        f"Cards linked to this scene:\n{card_text}",
        "Previous scene's panels:\n" + json.dumps(previous_panels, ensure_ascii=False, indent=2),
        "Reply with JSON only: {\"panels\": [...]}. "
        f"Use 1-{MAX_SCENE_PANELS} panels for this scene. "
        f"Panel ids are \"{scene.scene}-p<n>\" with n counting from 1. "
        "Each panel has exactly these keys: id, narration, dialogue, shot, characters, props. "
        f"narration is English, at most {MAX_NARRATION_WORDS} words. "
        "dialogue is a list of {speaker, line, gloss}. The dialogue lines must match the Dialogue bullets "
        "exactly and in order, each bullet used once across the panels"
        + (f" (the bullets are: {json.dumps(lines, ensure_ascii=False)})" if lines else " (this scene has none, so every dialogue list is empty)")
        + "; keep Chinese as Chinese. Each gloss is English. "
        "characters lists character card ids in the panel; props lists {id, form} for prop card ids in the panel. "
        + SHOT_RULE,
    ]
    notes = _sections(scene.body).get("Author notes", "").strip("\n")
    if notes:
        parts.append(f"Author notes (follow them):\n{notes}")
    return "\n\n".join(parts) + "\n" + NARRATION_RULE


def validate_static_prompts(film: Film, terms: list[str]) -> None:
    for scene in film.scenes:
        validate_scene_links(scene, film)
        lint_prompt("\n".join([scene.action, scene.dialogue] + [card.prompt_text for card in scene_cards(scene, film)]), terms)


def validate_panels(scene: Scene, reply: dict, film: Film, terms: list[str]) -> list[dict]:
    panels = reply.get("panels") if isinstance(reply, dict) else None
    if not isinstance(panels, list):
        raise ScriptValidationError(f"scene {scene.scene} reply has no panels list")
    if not 1 <= len(panels) <= MAX_SCENE_PANELS:
        raise ScriptValidationError(f"scene {scene.scene} has {len(panels)} panels; expected 1-4")
    flat_lines: list[Any] = []
    for i, panel in enumerate(panels, start=1):
        expected = f"{scene.scene}-p{i}"
        _require_exact_keys(panel, PANEL_KEYS, f"panel {expected}")
        if panel.get("id") != expected:
            raise ScriptValidationError(f"panel id {panel.get('id')!r} for scene {scene.scene} must be {expected}")
        panel_id = expected
        narration = panel["narration"]
        if not isinstance(narration, str) or not narration.strip():
            raise ScriptValidationError(f"panel {panel_id} narration must be non-empty text")
        if has_han(narration):
            raise ScriptValidationError(f"panel {panel_id} narration contains Han characters")
        words = len(narration.split())
        if words > MAX_NARRATION_WORDS:
            raise ScriptValidationError(f"panel {panel_id} narration has {words} words; maximum 40")
        shot = panel["shot"]
        if not isinstance(shot, str) or not shot.strip():
            raise ScriptValidationError(f"panel {panel_id} shot must be non-empty text")
        try:
            lint_prompt(shot, terms)
        except BlockedTerm as exc:
            raise ScriptValidationError(f"panel {panel_id} shot contains blocked term {exc.term}") from None
        characters = panel["characters"]
        if not isinstance(characters, list) or not all(isinstance(c, str) for c in characters):
            raise ScriptValidationError(f"panel {panel_id} characters must be a list of card ids")
        for card_id in characters:
            card = film.cards.get(card_id)
            if card is None or card.type != "character":
                raise ScriptValidationError(f"unknown character card id: {card_id}")
        props = panel["props"]
        if not isinstance(props, list):
            raise ScriptValidationError(f"panel {panel_id} props must be a list")
        for prop in props:
            _require_exact_keys(prop, PROP_KEYS, f"panel {panel_id} prop")
            card = film.cards.get(prop["id"]) if isinstance(prop["id"], str) else None
            if card is None or card.type != "prop":
                raise ScriptValidationError(f"unknown prop card id: {prop['id']}")
            if not isinstance(prop["form"], str):
                raise ScriptValidationError(f"panel {panel_id} prop form must be text")
        dialogue = panel["dialogue"]
        if not isinstance(dialogue, list):
            raise ScriptValidationError(f"panel {panel_id} dialogue must be a list")
        for item in dialogue:
            _require_exact_keys(item, DIALOGUE_KEYS, f"panel {panel_id} dialogue")
            if not isinstance(item["speaker"], str) or not isinstance(item["line"], str):
                raise ScriptValidationError(f"panel {panel_id} dialogue speaker and line must be text")
            gloss = item["gloss"]
            if not isinstance(gloss, str) or not gloss.strip() or has_han(gloss):
                raise ScriptValidationError(f"panel {panel_id} dialogue gloss must be non-empty English")
            flat_lines.append(item["line"])
    if flat_lines != dialogue_lines(scene.dialogue):
        raise ScriptValidationError(f"scene {scene.scene} dialogue lines do not match Dialogue bullets")
    return panels


def _render_markdown(title: str, logline: str, scenes: list[dict]) -> str:
    out = [f"# {title}\n\n{logline}\n\n"]
    for scene in scenes:
        out.append(f"## {scene['scene']} · {scene['title']}\n\n")
        for panel in scene["panels"]:
            out.append(f"**{panel['id']}**\n\n")
            out.append(f"Narration: {panel['narration']}\n\n")
            out.append(f"Shot: {panel['shot']}\n\n")
            if panel["dialogue"]:
                out.append("Dialogue:\n")
                for item in panel["dialogue"]:
                    out.append(f"- {item['speaker']}: {item['line']} ({item['gloss']})\n")
                out.append("\n")
            else:
                out.append("Dialogue: _(none)_\n\n")
    return "".join(out)


MAX_REWRITES = 2


def _flagged(panels: list[dict]) -> list[tuple[dict, list[str]]]:
    """Each panel whose narration has planning notes, with the notes."""
    return [(panel, notes) for panel in panels if (notes := planning_notes(panel.get("narration") or ""))]


def script_film(
    film_path: str | Path,
    force: bool = False,
    post_json: Callable[[str, dict[str, str], dict], dict] | None = None,
) -> tuple[Report, bool]:
    report = Report(f"VDLC script: {film_path}")
    film = load_film(film_path)
    json_path = film.path / "book/script.json"
    md_path = film.path / "book/script.md"
    if not force and json_path.is_file() and md_path.is_file():
        report.add("ok", "script", "exists")
        return report, True
    try:
        title, logline = extract_title_logline(film.canvas)
        terms = blocklist(film.root)
        validate_static_prompts(film, terms)
        sender = post_json if post_json is not None else globals()["post_json"]
        cfg = load_config()
        scenes_out: list[dict] = []
        previous_panels: list[dict] = []
        total = 0
        for scene in film.scenes:
            prompt = scene_prompt(scene, film, title, logline, previous_panels)
            lint_prompt(prompt, terms)
            reply = chat(prompt, cfg.text_model, as_json=True, post_json=sender)
            panels = validate_panels(scene, reply, film, terms)
            flagged = _flagged(panels)
            attempts = 0
            while flagged and attempts < MAX_REWRITES:
                detail = "; ".join(f"{panel['id']}: {', '.join(notes)}" for panel, notes in flagged)
                retry_prompt = prompt + "\nRewrite the narration; these panels contain planning notes: " + detail
                reply = chat(retry_prompt, cfg.text_model, as_json=True, post_json=sender)
                attempts += 1
                try:
                    retried = validate_panels(scene, reply, film, terms)
                except ScriptValidationError:
                    # An invalid rewrite ends the retries; the last valid panels stay.
                    break
                panels = retried
                flagged = _flagged(panels)
            for panel, notes in flagged:
                report.add("warn", f"panel {panel['id']} narration", "planning note: " + ", ".join(notes))
            total += len(panels)
            if total > MAX_PANELS:
                raise ScriptValidationError(f"film has {total} panels; maximum 20")
            scenes_out.append({"scene": scene.scene, "title": scene.title, "layer": scene.layer, "panels": panels})
            previous_panels = panels
        data = {"film": film.path.name, "title": title, "logline": logline, "scenes": scenes_out}
    except (ScriptValidationError, BlockedTerm) as exc:
        note = f"blocked term {exc.term}" if isinstance(exc, BlockedTerm) else str(exc)
        report.add("fail", "script", note)
        return report, False
    book_dir = film.path / "book"
    book_dir.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(_render_markdown(title, logline, scenes_out), encoding="utf-8")
    report.add("ok", "script", f"{len(scenes_out)} scenes, {total} panels")
    return report, True
