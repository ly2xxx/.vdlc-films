"""Put the lines on a timeline, and mix voices, sounds and quiet music. Every sound is made here, none is a sample."""

import json
import re
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

from vdlc.report import Report
from vdlc_cartoon.acting import read_acting
from vdlc_cartoon.book import CartoonInputError
from vdlc_cartoon.cast import read_cast
from vdlc_cartoon.lines import read_script
from vdlc_cartoon.timeline import FPS, timeline, work_folder
from vdlc_shows import film as shows_film
from vdlc_shows import sfx

RATE = sfx.RATE
DARK = r"\b(dark\w*|shadow\w*|fangs?|scream\w*|shak\w+|froze\w*|fear\w*|afraid|creature|teeth|twist\w*|twitch\w*|blood|alone|night|vanish\w*|wrong|possess\w*|crash\w*|fall\w*|chas\w*)\b"


def _time(n: int) -> np.ndarray:
    return np.arange(n) / RATE


def _noise(seconds: float, low: float, high: float, seed: int) -> np.ndarray:
    return sfx.band(np.random.default_rng(seed).standard_normal(int(seconds * RATE)), low, high)


def _thud(pitch: float, seconds: float, hard: float, seed: int) -> np.ndarray:
    n = int(seconds * RATE)
    t = _time(n)
    return (np.sin(2 * np.pi * pitch * t * (1 - 0.8 * t)) * np.exp(-t * 20)
            + hard * sfx.low(np.random.default_rng(seed).standard_normal(n), 500) * np.exp(-t * 45))


def footsteps() -> np.ndarray:
    out = np.zeros(int(2.3 * RATE))
    for step in range(4):
        thud = _thud(62 if step % 2 else 74, 0.22, 0.3, step) * (0.3 + 0.15 * step)
        first = int(step * 0.55 * RATE)
        out[first:first + len(thud)] += thud
    return sfx.norm(out, 0.4)


def door() -> np.ndarray:
    n = int(0.9 * RATE)
    t = _time(n)
    creak = np.sin(2 * np.pi * np.cumsum(180 + 60 * np.sin(2 * np.pi * 1.3 * t) + 25 * np.sin(2 * np.pi * 17 * t)) / RATE)
    out = creak * sfx.envelope(n, 0.15, 0.3) * 0.35
    thud = _thud(80, 0.3, 0.5, 5)
    out[-len(thud):] += thud
    return sfx.norm(sfx.room(out, 0.4, 0.25), 0.4)


def clunk() -> np.ndarray:
    t = _time(int(0.7 * RATE))
    rings = ((1850, 0.5, 9), (2790, 0.35, 12), (4120, 0.2, 16), (160, 0.9, 26))
    return sfx.norm(sfx.room(sum(size * np.sin(2 * np.pi * hz * t) * np.exp(-t * decay) for hz, size, decay in rings), 0.4, 0.2), 0.45)


def slither() -> np.ndarray:
    n = int(1.9 * RATE)
    t = _time(n)
    wet = _noise(1.9, 250, 1100, 5) * (0.5 + 0.5 * np.sin(2 * np.pi * (5 + 2 * np.sin(3 * t)) * t)) ** 3
    wet += 0.5 * np.sin(2 * np.pi * np.cumsum(260 + 120 * np.sin(2 * np.pi * 3.1 * t)) / RATE) * (np.sin(2 * np.pi * 4.3 * t) > 0.6)
    return sfx.norm(wet * sfx.envelope(n, 0.15, 0.4), 0.22)


def whoosh() -> np.ndarray:
    n = int(0.8 * RATE)
    swell = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return sfx.norm((_noise(0.8, 300, 1200, 7) * (1 - swell) + _noise(0.8, 900, 3800, 8) * swell) * swell, 0.3)


def splash() -> np.ndarray:
    n = int(1.1 * RATE)
    t = _time(n)
    out = _noise(1.1, 500, 5000, 9) * np.exp(-t * 6) * sfx.envelope(n, 0.01, 0.4)
    for drop, at in enumerate((0.35, 0.5, 0.72)):
        first, tail = int(at * RATE), _time(int(0.12 * RATE))
        out[first:first + len(tail)] += 0.8 * np.sin(2 * np.pi * (900 + 250 * drop + 2500 * tail) * tail) * np.exp(-tail * 30)
    return sfx.norm(out, 0.32)


def engine() -> np.ndarray:
    n = int(2.6 * RATE)
    t = _time(n)
    phase = 2 * np.pi * np.cumsum(46 + 12 * np.sin(np.pi * t / 2.6)) / RATE
    out = sum(np.sin(k * phase) / k for k in range(1, 9)) + 0.4 * _noise(2.6, 60, 400, 11)
    return sfx.norm(sfx.low(out, 700) * sfx.envelope(n, 0.6, 0.9), 0.26)


def birds() -> np.ndarray:
    out, rng = np.zeros(int(2.6 * RATE)), np.random.default_rng(13)
    for at in (0.1, 0.32, 0.5, 1.3, 1.48, 2.0):
        t = _time(int(0.13 * RATE))
        hz = rng.uniform(2600, 3900)
        first = int(at * RATE)
        out[first:first + len(t)] += np.sin(2 * np.pi * (hz + 900 * np.sin(2 * np.pi * 11 * t)) * t) * np.sin(np.pi * t / 0.13) ** 2
    return sfx.norm(sfx.room(out, 0.5, 0.3), 0.14)


def traffic() -> np.ndarray:
    n = int(3.2 * RATE)
    t = _time(n)
    out = _noise(3.2, 80, 700, 15) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.5 * t)) * sfx.envelope(n, 0.7, 1.0)
    horn = _time(int(0.22 * RATE))
    first = int(1.4 * RATE)
    out[first:first + len(horn)] += 0.5 * (np.sin(2 * np.pi * 420 * horn) + np.sin(2 * np.pi * 530 * horn)) * sfx.envelope(len(horn), 0.02, 0.05)
    return sfx.norm(out, 0.2)


SOUNDS = {sound.__name__: sound for sound in (footsteps, door, clunk, slither, whoosh, splash, engine, birds, traffic)}


def pad(n: int, notes: tuple[float, ...]) -> np.ndarray:
    t = _time(n)
    out = sum(np.sin(2 * np.pi * hz * t + k) / (k + 1) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.13 * (k + 1) * t)) for k, hz in enumerate(notes))
    return out / (np.abs(out).max() + 1e-9)


def mix(plan: dict[str, Any], folder: Path) -> np.ndarray:
    """The whole film's sound; every line of the plan also gets its `mouth`, how far open it is in each frame."""
    n = plan["frames"] * RATE // FPS
    voices, sounds = np.zeros(n + RATE, np.float32), np.zeros(n + RATE, np.float32)

    def put(track: np.ndarray, start: float, sound: np.ndarray) -> None:
        first = max(0, int(start * RATE))
        sound = sound[:max(0, len(track) - first)]
        track[first:first + len(sound)] += sound.astype(np.float32)

    for line in plan["lines"]:
        said, rate = sf.read(folder / "voice" / f"{line['id']}.wav", dtype="float32")
        if rate != RATE:
            raise CartoonInputError(f"{line['id']}.wav is at {rate} Hz, not {RATE}")
        put(voices, line["start"], said)
        first = int(line["start"] * FPS)
        lead = np.zeros(int(line["start"] * RATE) - first * RATE // FPS, np.float32)
        line["first"] = first
        line["mouth"] = shows_film.openness(np.concatenate([lead, said]), int(np.ceil((len(lead) + len(said)) * FPS / RATE)))
    for entry in plan["sounds"]:
        put(sounds, entry["at"], SOUNDS[entry["sound"]]())
    for panel in plan["panels"][1:]:
        put(sounds, panel["start"] - 0.4, whoosh() * 0.25)
    t = _time(n)
    dark = np.zeros(n)
    for panel in plan["panels"]:
        words = " ".join(line["text"] for line in plan["lines"] if line["panel"] == panel["id"])
        dark[int(panel["start"] * RATE):] = 1.0 if re.search(DARK, words, re.IGNORECASE) else 0.0
    slow = int(1.5 * RATE)
    ramp = np.cumsum(np.concatenate([np.full(slow, dark[0] if n else 0.0), dark]))
    dark = (ramp[slow:] - ramp[:-slow]) / slow
    music = pad(n, (55, 82.4, 110, 116.5)) * dark + pad(n, (65.4, 98, 130.8, 164.8, 196)) * (1 - dark)
    music *= 0.07 * np.clip(t / 1.5, 0, 1) * np.clip((plan["seconds"] - t) / 1.5, 0, 1)
    return shows_film.loud(voices[:n] * 0.9 + sounds[:n] * 0.9 + music.astype(np.float32) + sfx.room_tone(n))


def sound_film(film_path: str | Path, out: str | Path | None = None) -> tuple[Report, bool]:
    film = Path(film_path)
    folder = work_folder(film, out)
    script, cast = read_script(film), read_cast(film)
    try:
        recorded = json.loads((folder / "voices.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise CartoonInputError(f"missing {folder / 'voices.json'}; run the voices step first") from None
    plan = timeline(script, recorded, read_acting(film, script, cast))
    sound = mix(plan, folder)
    sf.write(folder / "sound.wav", sound, RATE)
    (folder / "timeline.json").write_text(json.dumps(plan, ensure_ascii=False) + "\n", encoding="utf-8")
    report = Report(f"VDLC cartoon sound: {film_path}")
    report.add("ok", "sound", f"{plan['seconds']:.0f} seconds, {len(plan['lines'])} lines, {len(plan['sounds'])} sounds")
    return report, True
