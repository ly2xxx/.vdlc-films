"""Give everybody a voice and record every line with the shows' voice code (ly2xxx/.vdlc-shows)."""

import json
import re
from pathlib import Path
from typing import Any, Callable

import numpy as np
import soundfile as sf
from scipy.signal import resample

from vdlc.report import Report
from vdlc_cartoon.book import CartoonInputError
from vdlc_cartoon.cast import read_cast
from vdlc_cartoon.lines import read_script
from vdlc_cartoon.timeline import work_folder

Speak = Callable[[str, float], tuple[np.ndarray, int]]

NARRATOR = {"voice": "bm_george", "pace": 0.92}
WOMEN = ("af_heart", "af_bella", "bf_emma", "af_nova", "af_kore", "bf_isabella")
MEN = ("am_michael", "am_puck", "bm_lewis", "am_eric", "bm_fable", "am_liam")
CREATURES = ("am_fenrir", "am_echo", "af_sky")
CHANGES = ("", "small", "deep", "muffled")
SMALL, DEEP = 1.38, 0.82   # how much higher and lower
WOMAN = r"\b(woman|girl|female|lady|mum|mom|mother|sister|daughter|aunt|grandma|grandmother|wife|queen|she|her)\b"
MAN = r"\b(man|boy|male|gentleman|dad|father|brother|son|uncle|grandpa|grandfather|husband|king|he|his)\b"


def _looks(name: str, shown: str, root: Path) -> str:
    """The words that tell what somebody is: the card's prompt, else the name."""
    card = root / "cards" / "characters" / f"{name}.md"
    text = card.read_text(encoding="utf-8") if card.is_file() else ""
    prompt = " ".join(re.findall(r"^> ?(.*)$", text, re.MULTILINE))
    return f"{shown}. {prompt}".lower()


def choose(script: dict[str, Any], cast: dict[str, Any], root: Path) -> dict[str, dict[str, Any]]:
    """A voice for everybody who speaks: cast.json's own choice, else one by who they are, all different."""
    names = list(dict.fromkeys(["narrator", *(part for line in script["lines"] for part in line["who"].split("+"))]))
    given = {name: {key: entry[key] for key in ("voice", "pace", "change") if key in entry}
             for name, entry in cast["voices"].items()}
    used = {entry["voice"] for entry in given.values() if entry.get("voice")} | {NARRATOR["voice"]}
    voices: dict[str, dict[str, Any]] = {}
    for name in names:
        own = {key: value for key, value in given.get(name, {}).items() if key != "voice" or value}
        entry = dict(NARRATOR) if name == "narrator" else {}
        if not entry and "voice" not in own:
            looks = _looks(name, str(cast["voices"].get(name, {}).get("name") or name), root)
            known = name in cast["voices"] or name in cast["people"]
            creature = (root / "cards" / "props" / f"{name}.md").is_file()
            woman, man = re.search(WOMAN, looks), re.search(MAN, looks)
            pool = CREATURES if creature else WOMEN if woman and (not man or woman.start() < man.start()) else MEN
            entry = {"voice": next((voice for voice in pool if voice not in used), pool[0])}
            if creature:
                entry |= {"pace": 0.82, "change": "small"}
            elif not known:
                entry |= {"pace": 0.95, "change": "muffled"}   # heard through a door
        entry = {"pace": 1.0, "change": ""} | entry | own
        if entry["change"] not in CHANGES or not isinstance(entry["pace"], (int, float)) or not 0.5 <= entry["pace"] <= 1.6:
            raise CartoonInputError(f"cast.json: {name}'s voice needs a pace from 0.5 to 1.6 and a change of small, deep or muffled")
        used.add(entry["voice"])
        voices[name] = entry
    return voices


def change(sound: np.ndarray, parts: list[dict[str, Any]], how: str) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """A small creature, a deep one, or somebody behind a door."""
    from vdlc_shows import sfx
    if how == "muffled":
        return sfx.norm(sfx.low(sfx.room(sound, 0.5, 0.45), 1500), 0.62), parts
    if how in ("small", "deep"):
        size = 1 / (SMALL if how == "small" else DEEP)
        sound = resample(sound, max(1, int(len(sound) * size))).astype(np.float32)
        parts = [part | {"start": round(part["start"] * size, 3), "end": round(part["end"] * size, 3)} for part in parts]
    return sound, parts


def speakers(voices: dict[str, dict[str, Any]]) -> dict[str, Speak]:
    """The real voices, all from one loaded model."""
    from vdlc_shows import voice
    loaded = voice.model()
    speak = {}
    for name, entry in voices.items():
        try:
            read = voice.narrator(entry["voice"], None, loaded)
        except ValueError as exc:
            raise CartoonInputError(f"cast.json: {exc}") from None
        speak[name] = lambda text, pace, read=read, own=entry["pace"]: read(text, pace * own)
    return speak


def record(script: dict[str, Any], voices: dict[str, dict[str, Any]], speak: dict[str, Speak], folder: Path) -> dict[str, Any]:
    """Every line as a WAV file in `folder`, and when each of its sentences is said."""
    from vdlc_shows import aloud, sfx, voice
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.wav"):
        old.unlink()
    lines = {}
    for line in script["lines"]:
        takes = []
        for name in line["who"].split("+"):
            sound, parts = voice.say({"text": line["text"], "mood": line["mood"]}, speak[name])
            takes.append(change(sound, parts, voices[name]["change"]))
        sound = np.zeros(max(len(take) for take, _ in takes), np.float32)
        for take, _ in takes:
            sound[:len(take)] += take * (1.0 if len(takes) == 1 else 0.7)
        sf.write(folder / f"{line['id']}.wav", sound, sfx.RATE)
        parts = max((parts for _, parts in takes), key=lambda parts: parts[-1]["end"])
        lines[line["id"]] = {"seconds": round(len(sound) / sfx.RATE, 3), "parts": [
            {"text": text, "start": part["start"], "end": part["end"]} for text, part in zip(aloud.sentences(line["text"]), parts)]}
    return {"voices": voices, "lines": lines}


def voices_film(film_path: str | Path, out: str | Path | None = None, root: str | Path | None = None,
                speak: Callable[[dict[str, dict[str, Any]]], dict[str, Speak]] | None = None) -> tuple[Report, bool]:
    film = Path(film_path)
    script, cast = read_script(film), read_cast(film)
    folder = work_folder(film, out)
    voices = choose(script, cast, Path.cwd() if root is None else Path(root))
    recorded = record(script, voices, (speak or speakers)(voices), folder / "voice")
    (folder / "voices.json").write_text(json.dumps(recorded, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report = Report(f"VDLC cartoon voices: {film_path}")
    for name, entry in voices.items():
        count = sum(name in line["who"].split("+") for line in script["lines"])
        report.add("ok", name, f"{entry['voice']}{', ' + entry['change'] if entry['change'] else ''}: {count} lines")
    return report, True
