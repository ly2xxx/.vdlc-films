"""When every scene, line, caption, movement and sound of a film comes, in seconds."""

from typing import Any

from vdlc_cartoon.lines import WORDS_A_SECOND, sentences
from vdlc_cartoon.timeline import FPS
from vdlc_explain.lines import Line, scenes
from vdlc_explain.map import Map
from vdlc_explain.scan import ExplainInputError

LEAD = {"door": 1.5, "belt": 0.75, "gate": 1.5, "talk": 0.9, "rooms": 0.8, "desk": 0.8, "end": 0.9}    # before a scene's first line
TAIL = {"door": 1.1, "belt": 1.1, "gate": 1.7, "talk": 0.6, "rooms": 0.7, "desk": 0.8, "end": 1.9}    # after its last
PAUSE = {"narrator": 0.35, "traveller": 0.45}    # after a line, by who spoke
CAPTION = 44   # characters
SHOWN = {"belt": "part:", "rooms": "part:", "desk": "start:", "gate": "decision:", "talk": "", "door": "", "end": ""}


def silent(lines: list[Line]) -> dict[str, Any]:
    """What the voices would take, guessed from the words: for the stills, before anything is recorded."""
    found = {}
    for line in lines:
        parts, now = [], 0.0
        for text in sentences(line["text"]):
            took = max(0.6, len(text.split()) / WORDS_A_SECOND + 0.15)
            parts.append({"text": text, "start": round(now, 3), "end": round(now + took, 3)})
            now += took
        found[str(line["id"])] = {"seconds": round(now, 3), "parts": parts}
    return found


def phrases(text: str) -> list[str]:
    """A caption's worth of words at a time; it breaks after a comma where it can."""
    rows: list[str] = []
    words = text.split()
    while words:
        row = words[0]
        fits = 1
        for n in range(1, len(words)):
            if len(row) + 1 + len(words[n]) > CAPTION:
                break
            row, fits = f"{row} {words[n]}", n + 1
        if fits < len(words):
            comma = next((n for n in range(fits, max(2, fits // 2), -1) if words[n - 1][-1] in ",;:"), 0)
            fits = comma or (fits if len(words) - fits > 1 or fits < 4 else fits - 1)   # no last word alone
        rows.append(" ".join(words[:fits]))
        words = words[fits:]
    return rows


def _cues(kind: str, claims: list[str], here: list[dict[str, Any]]) -> dict[str, float]:
    """When each claim is first told; the ones that nobody tells come with the last line."""
    cues: dict[str, float] = {}
    for line in here:
        told = [claim for claim in line["from"] if claim.startswith(SHOWN[kind])] if not line["joke"] else []
        for n, claim in enumerate(told):
            cues.setdefault(claim, round(line["start"] + n / len(told) * (line["end"] - line["start"]), 3))
    last = next((line["start"] for line in reversed(here) if not line["joke"]), here[-1]["start"])
    return {claim: cues.get(claim, last) for claim in claims if claim.startswith(SHOWN[kind])}


def _sounds(kind: str, scene: dict[str, Any], first: bool) -> list[tuple[float, str, float]]:
    start, end, cues = scene["start"], scene["end"], sorted(scene["cues"].values())
    out = [] if first else [(start - 0.4, "whoosh", 0.6)]
    if kind == "door":
        out += [(start + 0.1, "footsteps", 0.35), (end - 0.95, "door", 0.6)]
    elif kind == "belt":
        out += [sound for at in cues for sound in ((at + 0.15, "clunk", 0.45), (at + 0.5, "clunk", 0.3))]
    elif kind == "gate":
        out += [(start + 1.2, "clunk", 0.4), (scene["open"], "stamp", 0.75), (scene["open"] + 0.3, "whoosh", 0.4)]
    elif kind == "talk":
        out += [(at, "whoosh", 0.35) for at in cues[:1]]
    elif kind in ("rooms", "desk"):
        out += [(at, "clunk", 0.25) for at in cues]
    else:
        out += [(end - 1.9, "applause", 0.45)]
    return out


def timeline(made: Map, film: str, lines: list[Line], recorded: dict[str, Any]) -> dict[str, Any]:
    now, told, found, sounds = 0.0, [], [], []
    for number, scene in enumerate(scenes(made, film)):
        kind, start, here = scene["scene"].partition(":")[0], now, []
        now += LEAD[kind]
        mine = [line for line in lines if line["scene"] == scene["scene"]]
        if not mine:
            raise ExplainInputError(f"{film}.json has no line for the scene {scene['scene']}; write the lines again")
        for line in mine:
            take = recorded.get(str(line["id"]))
            if not take:
                raise ExplainInputError(f"line {line['id']} is not recorded; run the voices step again")
            if here:
                now += PAUSE[here[-1]["who"]]
            here.append({**line, "start": round(now, 3), "end": round(now + take["seconds"], 3), "parts": take["parts"]})
            now += take["seconds"]
        spoken_until, now = now, now + TAIL[kind]
        entry = scene | {"start": round(start, 3), "end": round(now, 3), "open": round(spoken_until + 0.1, 3), "cues": _cues(kind, scene["claims"], here)}
        found.append(entry)
        told += here
        sounds += [{"at": round(max(0.0, at), 3), "sound": sound, "loud": loud} for at, sound, loud in _sounds(kind, entry, number == 0)]
    captions = []
    for line in told:
        for part in line["parts"]:
            rows, passed = phrases(part["text"]), 0
            whole = sum(map(len, rows))
            for row in rows:
                begin = line["start"] + part["start"] + (part["end"] - part["start"]) * passed / whole
                passed += len(row)
                captions.append({"text": row, "who": line["who"], "start": round(begin, 3), "end": round(line["start"] + part["start"] + (part["end"] - part["start"]) * passed / whole, 3)})
    return {"film": film, "seconds": round(now, 3), "frames": round(now * FPS), "scenes": found, "lines": told, "captions": captions, "sounds": sorted(sounds, key=lambda one: one["at"])}
