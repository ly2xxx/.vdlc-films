"""When every picture, line, cue and sound of the film comes, in seconds."""

from pathlib import Path
from typing import Any

from vdlc_cartoon.acting import said
from vdlc_cartoon.book import CartoonInputError
from vdlc_cartoon.lines import seconds, sentences

FPS = 24   # as the shows
TITLE, OPEN, TURN, END = 2.4, 0.7, 0.9, 3.0   # the title card, before the first line, between two pictures, the end card
PAUSE = {"narrator": 0.45, "shock": 0.2, "deadpan": 0.6, "happy": 0.35, "excited": 0.3, "": 0.35}


def work_folder(film_path: str | Path, out: str | Path | None = None) -> Path:
    """Where sound and video go: never beside the film's own files, so they are never committed."""
    return Path(out) if out else Path("cartoon-work") / Path(film_path).name


def moment(line: dict[str, Any], at: str) -> float:
    """When a cue happens: the line's start, its end, or when a word of it is said."""
    if at in ("start", "end"):
        return line[at]
    where = said(line["text"], at)
    if where < 0:
        return line["start"]
    passed = 0
    for part in line["parts"]:
        after = passed + len(part["text"]) + 1
        if where < after:
            share = (where - passed) / max(1, len(part["text"]))
            return line["start"] + part["start"] + share * (part["end"] - part["start"])
        passed = after
    return line["end"]


def timeline(script: dict[str, Any], recorded: dict[str, Any], acting: dict[str, Any]) -> dict[str, Any]:
    """When every picture, line and sound comes, in seconds."""
    now, lines, panels, sounds = TITLE, [], [], []
    for number, line in enumerate(script["lines"]):
        take = recorded["lines"].get(line["id"])
        if take is None:
            raise CartoonInputError(f"line {line['id']} is not recorded: run the voices step again")
        if not panels or panels[-1]["id"] != line["panel"]:
            if panels:
                panels[-1]["end"] = round(now + TURN / 2, 3)
            panels.append({"id": line["panel"], "start": round(now + (TURN / 2 if panels else 0), 3)})
            now += TURN if len(panels) > 1 else OPEN
        lines.append({**line, "start": round(now, 3), "end": round(now + take["seconds"], 3), "parts": take["parts"]})
        now += take["seconds"]
        after = script["lines"][number + 1] if number + 1 < len(script["lines"]) else None
        if after and after["panel"] == line["panel"]:
            now += PAUSE["narrator"] if line["who"] == "narrator" else PAUSE[line["mood"]]
    now += 0.8
    if panels:
        panels[-1]["end"] = round(now, 3)
    by_id = {line["id"]: line for line in lines}
    for panel in acting.values():
        sounds += [{"at": round(moment(by_id[cue["line"]], cue["at"]), 3), "sound": cue["to"]}
                   for cue in panel["cues"] if cue["who"] == "room" and cue["line"] in by_id]
    end = now + END
    return {"title": TITLE, "end": round(now, 3), "seconds": round(end, 3), "frames": round(end * FPS), "panels": panels,
            "lines": lines, "sounds": sorted(sounds, key=lambda sound: sound["at"])}


def silent(script: dict[str, Any]) -> dict[str, Any]:
    """What the voices step would have written, guessed from the words: for the stills, before anything is recorded."""
    lines = {}
    for line in script["lines"]:
        parts, now = [], 0.0
        for text in sentences(line["text"]):
            took = max(0.5, seconds([{**line, "text": text}]))
            parts.append({"text": text, "start": round(now, 3), "end": round(now + took, 3)})
            now += took
        lines[line["id"]] = {"seconds": round(now, 3), "parts": parts}
    return {"voices": {}, "lines": lines}
