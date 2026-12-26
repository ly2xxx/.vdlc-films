"""Record both films' lines, and mix voices, sounds and a small plucked tune. Every sound is made here, none is a sample."""

import json
from pathlib import Path
from typing import Any, Callable

import numpy as np
import soundfile as sf

from vdlc.report import Report
from vdlc_cartoon import sound as cartoon
from vdlc_cartoon import voices as cast
from vdlc_cartoon.timeline import FPS
from vdlc_explain.lines import check_lines, read_lines, to_make
from vdlc_explain.map import read_map
from vdlc_explain.scan import ExplainInputError
from vdlc_explain.timeline import timeline
from vdlc_shows import film as shows_film
from vdlc_shows import sfx

RATE = sfx.RATE
VOICES = {"narrator": {"voice": "bm_george", "pace": 1.0, "change": ""}, "traveller": {"voice": "am_puck", "pace": 0.74, "change": "small"}}
BEAT = 0.3   # seconds
TUNE = (0, 7, 12, 7, 4, 7, 12, 16, 5, 9, 12, 9, 7, 11, 14, 11)
BASS = (0, 0, 5, 7)
KEYS = (0, 2, -3, 0, 5)   # one after the other, a scene each


def stamp() -> np.ndarray:
    return sfx.norm(cartoon._thud(70, 0.4, 0.8, 4), 0.6)


SOUNDS: dict[str, Callable[[], np.ndarray]] = {**cartoon.SOUNDS, "stamp": stamp, "applause": lambda: sfx.applause(2.2)}


def voices_repo(root: str | Path = ".", out: str | Path = "explain-work", speak: Callable[[dict[str, dict[str, Any]]], dict[str, Any]] | None = None) -> tuple[Report, bool]:
    report, folder = Report("VDLC explain: the voices"), Path(out)
    for problem in check_lines(root, read_map(root)):
        report.add("fail", "lines", problem)
    if report.rows:
        return report, False
    lines = [{"id": str(line["id"]), "who": line["who"], "text": line["text"], "mood": line["mood"]} for film in to_make(root) for line in read_lines(root, film)]
    folder.mkdir(parents=True, exist_ok=True)
    recorded = cast.record({"lines": lines}, VOICES, (speak or cast.speakers)(VOICES), folder / "voice")
    (folder / "voices.json").write_text(json.dumps({"said": {line["id"]: line["text"] for line in lines}, **recorded}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    report.add("ok", "voices", f"{len(lines)} lines, {sum(one['seconds'] for one in recorded['lines'].values()):.0f} seconds")
    return report, True


def _tune(plan: dict[str, Any], n: int) -> np.ndarray:
    out, scenes = np.zeros(n + RATE), plan["scenes"]
    t = np.arange(int(0.5 * RATE)) / RATE
    pluck, low = np.exp(-t * 11), np.exp(-t * 6)
    for beat in range(int(plan["seconds"] / BEAT)):
        at = beat * BEAT
        scene = max((k for k, one in enumerate(scenes) if one["start"] <= at), default=0)
        hz, first = 196 * 2 ** ((TUNE[beat % 16] + KEYS[scene % len(KEYS)]) / 12), int(at * RATE)
        out[first:first + len(t)] += (np.sin(2 * np.pi * hz * t) + 0.4 * np.sin(4 * np.pi * hz * t)) * pluck * (1 if beat % 4 == 0 else 0.65)
        if beat % 4 == 0:
            out[first:first + len(t)] += 1.1 * np.sin(2 * np.pi * 98 * 2 ** ((BASS[beat // 4 % 4] + KEYS[scene % len(KEYS)]) / 12) * t) * low
    return out[:n]


def mix(plan: dict[str, Any], folder: Path) -> np.ndarray:
    """The whole film's sound; every line of the plan also gets its `mouth`, how far open it is in each frame."""
    n = plan["frames"] * RATE // FPS
    voices, sounds = np.zeros(n + RATE, np.float32), np.zeros(n + RATE, np.float32)

    def put(track: np.ndarray, at: float, sound: np.ndarray, loud: float = 1.0) -> None:
        first = max(0, int(at * RATE))
        sound = sound[:max(0, len(track) - first)]
        track[first:first + len(sound)] += loud * sound.astype(np.float32)

    for line in plan["lines"]:
        said, rate = sf.read(folder / "voice" / f"{line['id']}.wav", dtype="float32")
        if rate != RATE:
            raise ExplainInputError(f"{line['id']}.wav is at {rate} Hz, not {RATE}")
        put(voices, line["start"], said)
        line["first"] = int(line["start"] * FPS)
        lead = np.zeros(int(line["start"] * RATE) - line["first"] * RATE // FPS, np.float32)
        line["mouth"] = [round(float(one), 2) for one in shows_film.openness(np.concatenate([lead, said]), int(np.ceil((len(lead) + len(said)) * FPS / RATE)))]
    for one in plan["sounds"]:
        put(sounds, one["at"], SOUNDS[one["sound"]](), one["loud"])
    t = np.arange(n) / RATE
    quiet = 1 - 0.45 * _smooth(np.abs(voices[:n]) > 0.02)
    music = _tune(plan, n) * 0.085 * quiet * np.clip(t / 0.5, 0, 1) * np.clip((plan["seconds"] - t) / 1.2, 0, 1)
    return shows_film.loud(voices[:n] * 0.95 + sounds[:n] * 0.8 + music.astype(np.float32))


def _smooth(on: np.ndarray) -> np.ndarray:
    """1 while somebody speaks and just around it, softly."""
    wide = RATE // 3
    total = np.cumsum(np.concatenate([np.zeros(wide), on.astype(np.float64), np.zeros(wide)]))
    return np.clip(2 * (total[2 * wide:] - total[:-2 * wide]) / (2 * wide), 0, 1)[:len(on)]


def sound_repo(root: str | Path = ".", out: str | Path = "explain-work") -> tuple[Report, bool]:
    made, folder, report = read_map(root), Path(out), Report("VDLC explain: the sound")
    try:
        recorded = json.loads((folder / "voices.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ExplainInputError(f"there is no {folder / 'voices.json'}; run the voices step first") from None
    for film in to_make(root):
        lines = read_lines(root, film)
        for line in lines:
            if recorded["said"].get(str(line["id"])) != line["text"]:
                raise ExplainInputError(f"line {line['id']} has changed since it was recorded; run the voices step again")
        plan = timeline(made, film, lines, recorded["lines"])
        sf.write(folder / f"{film}.wav", mix(plan, folder), RATE)
        (folder / f"{film}.timeline.json").write_text(json.dumps(plan, ensure_ascii=False) + "\n", encoding="utf-8")
        report.add("ok", film, f"{plan['seconds']:.0f} seconds, {len(plan['lines'])} lines, {len(plan['sounds'])} sounds")
    return report, True
