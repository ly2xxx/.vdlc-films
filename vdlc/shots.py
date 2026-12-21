"""Plan a duration and a camera move for every script panel: book/shots.json."""

from typing import Any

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
