"""Plan a duration and a camera move for every script panel: book/shots.json."""

import json
from pathlib import Path
from typing import Any, Callable

from vdlc.book import _read_script
from vdlc.config import load_config
from vdlc.ollama import chat
from vdlc.report import Report

PostJson = Callable[[str, dict[str, str], dict], dict]

MOVES = ("hold", "zoom-in", "zoom-out", "pan-left", "pan-right")
MIN_SECONDS = 2
MAX_SECONDS = 8
SHOT_KEYS = {"panel", "seconds", "move"}


class ShotsValidationError(ValueError):
    pass


def _script_panels(script: dict[str, Any]) -> list[dict[str, Any]]:
    """Every panel of the script, in script order."""
    return [panel for scene in script.get("scenes", []) if isinstance(scene, dict)
            for panel in scene.get("panels", []) if isinstance(panel, dict)]


def _panel_id(panel: dict[str, Any]) -> str:
    return str(panel.get("id", ""))


def shots_prompt(script: dict[str, Any]) -> str:
    lines = [
        "You are planning a silent animatic of a picture book. For every panel, choose how many "
        "seconds it stays on screen and one camera move.",
        'Reply with JSON exactly: {"shots": [{"panel", "seconds", "move"}]}',
        "Use every panel exactly once, in script order.",
        f"seconds must be a whole number from {MIN_SECONDS} to {MAX_SECONDS}: longer for more words "
        "or a quiet moment, shorter for action.",
        "move must be one of: " + ", ".join(MOVES) + ".",
        "Panels:",
    ]
    for panel in _script_panels(script):
        dialogue = panel.get("dialogue") or []
        lines.append(f"- panel {_panel_id(panel)}: narration={panel.get('narration', '')!r}; "
                     f"shot={panel.get('shot', '')!r}; dialogue={len(dialogue)}")
    return "\n".join(lines) + "\n"


def validate_shots(reply: Any, panel_ids: list[str]) -> None:
    """Raise ShotsValidationError unless reply plans every panel once, in order, within the rules."""
    if not isinstance(reply, dict) or set(reply) != {"shots"}:
        raise ShotsValidationError('reply must be an object with only "shots"')
    shots = reply["shots"]
    if not isinstance(shots, list):
        raise ShotsValidationError('"shots" must be a list')
    if len(shots) != len(panel_ids):
        raise ShotsValidationError(f"expected {len(panel_ids)} shots, got {len(shots)}")
    for index, (shot, panel_id) in enumerate(zip(shots, panel_ids)):
        if not isinstance(shot, dict) or set(shot) != SHOT_KEYS:
            raise ShotsValidationError(f"shot {index + 1} must have exactly panel, seconds, move")
        if shot["panel"] != panel_id:
            raise ShotsValidationError(f"shot {index + 1} must be panel {panel_id}, got {shot['panel']!r}")
        seconds = shot["seconds"]
        if type(seconds) is not int or not MIN_SECONDS <= seconds <= MAX_SECONDS:
            raise ShotsValidationError(f"panel {panel_id}: seconds must be a whole number "
                                       f"{MIN_SECONDS}-{MAX_SECONDS}, got {seconds!r}")
        if shot["move"] not in MOVES:
            raise ShotsValidationError(f"panel {panel_id}: move {shot['move']!r} is not allowed")


def default_shots(script: dict[str, Any]) -> list[dict[str, Any]]:
    """One hold per panel, about three words a second, 3 to 8 seconds."""
    shots = []
    for panel in _script_panels(script):
        narration = panel.get("narration")
        words = len(narration.split()) if isinstance(narration, str) else 0
        shots.append({"panel": _panel_id(panel), "seconds": min(MAX_SECONDS, max(3, round(words / 3))),
                      "move": "hold"})
    return shots


def _existing_panel_ids(path: Path) -> list[str] | None:
    """The panel ids of an existing shots.json, in file order, or None when it can't be read."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    shots = data.get("shots") if isinstance(data, dict) else None
    if not isinstance(shots, list) or not all(isinstance(s, dict) and isinstance(s.get("panel"), str)
                                              for s in shots):
        return None
    return [shot["panel"] for shot in shots]


def _ollama_shots(script: dict[str, Any], panel_ids: list[str],
                  post_json: PostJson | None) -> tuple[list[dict[str, Any]] | None, str]:
    """Ask Ollama for the plan, with one retry after an invalid reply: (shots, "") or (None, reason)."""
    prompt = shots_prompt(script)
    model = load_config().text_model
    kwargs = {"post_json": post_json} if post_json is not None else {}
    reason = ""
    for attempt in range(2):
        asked = prompt if attempt == 0 else prompt + f"\nYour previous reply was invalid: {reason}\nReturn only valid JSON.\n"
        try:
            reply = chat(asked, model, as_json=True, **kwargs)
        except (OSError, ValueError) as exc:
            # A failed call is not retried: the network or the model is the problem, not the reply.
            return None, f"Ollama call failed: {exc}"
        try:
            validate_shots(reply, panel_ids)
        except ShotsValidationError as exc:
            reason = f"invalid shot plan: {exc}"
            continue
        return [dict(shot) for shot in reply["shots"]], ""
    return None, reason


def shots_film(film_path: str | Path, force: bool = False,
               post_json: PostJson | None = None) -> tuple[Report, bool]:
    film = Path(film_path)
    if not film.is_dir() or not (film / "scenes").is_dir():
        raise FileNotFoundError(f"film folder or scenes/ not found: {film}")
    script_path = film / "book" / "script.json"
    if not script_path.is_file():
        raise FileNotFoundError(f"missing {script_path}; run the script stage first")
    script = _read_script(film)
    report = Report(f"VDLC shots: {film_path}")
    panel_ids = [_panel_id(panel) for panel in _script_panels(script)]
    shots_path = film / "book" / "shots.json"
    if not force and _existing_panel_ids(shots_path) == panel_ids:
        report.add("ok", "shots", "exists")
        return report, True
    source = "default"
    if panel_ids:
        shots, reason = _ollama_shots(script, panel_ids, post_json)
        if shots is not None:
            source = "ollama"
        else:
            shots = default_shots(script)
            report.add("warn", "shots", f"{reason}; default plan")
    else:
        shots = []
    total = sum(shot["seconds"] for shot in shots)
    data = {"film": film.name, "source": source, "seconds": total, "shots": shots}
    shots_path.parent.mkdir(parents=True, exist_ok=True)
    shots_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if source == "ollama" or not shots:
        report.add("ok", "shots", f"{len(shots)} shots, {total} s")
    return report, True
