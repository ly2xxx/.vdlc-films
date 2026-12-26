"""Draw the frames of both films in Chrome, join them with the sound, and check what came out."""

import json
import re
import subprocess
import tempfile
from pathlib import Path

import soundfile as sf

from vdlc.report import Report
from vdlc_cartoon.frames import _Frames, shoot
from vdlc_cartoon.timeline import FPS
from vdlc_explain.lines import to_make
from vdlc_explain.map import read_map
from vdlc_explain.scan import ExplainInputError
from vdlc_explain.stage import Stage
from vdlc_shows import film as shows_film

NAMES = {"everyone": "for-everyone", "developer": "for-developers"}
BIGGEST = 10_000_000   # bytes: what can be attached to a comment on GitHub
LONGEST = {"everyone": 120, "developer": 210}   # seconds; the aim is 60 to 90, and 120 to 150


def video_name(repository: str, film: str) -> str:
    return f"{re.sub(r'[^A-Za-z0-9]+', '-', repository.rpartition('/')[2]).strip('-').lower() or 'repository'}-{NAMES[film]}.mp4"


def smaller(video: Path, limit: int = BIGGEST) -> None:
    """The same film in fewer bytes, only when it is too big."""
    for quality in (26, 30, 34):
        if video.stat().st_size < limit:
            return
        half = video.with_suffix(".part.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-c:v", "libx264", "-preset", "medium", "-crf", str(quality), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "112k",
                        "-movflags", "+faststart", str(half)], check=True)
        half.replace(video)


def look(video: Path) -> tuple[float, bool]:
    """Its seconds, and whether it has both a picture and a sound."""
    said = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type", "-of", "json", str(video)], capture_output=True, text=True, check=True).stdout
    found = json.loads(said)
    return float(found["format"]["duration"]), {stream["codec_type"] for stream in found["streams"]} >= {"video", "audio"}


def film_repo(root: str | Path = ".", out: str | Path = "explain-work") -> tuple[Report, bool]:
    made, folder, report = read_map(root), Path(out), Report("VDLC explain: the films")
    for film in to_make(root):
        try:
            plan = json.loads((folder / f"{film}.timeline.json").read_text(encoding="utf-8"))
            sound, _ = sf.read(folder / f"{film}.wav", dtype="float32")
        except (OSError, ValueError, RuntimeError):
            raise ExplainInputError(f"{folder} has no sound for {film}; run the sound step first") from None
        video = folder / video_name(made["repo"], film)
        with tempfile.TemporaryDirectory(dir=folder) as temporary:
            shoot(Stage(made, plan), [(number / FPS, Path(temporary) / f"{number}.jpg") for number in range(plan["frames"])])
            shows_film.render(_Frames(Path(temporary)), sound, plan["frames"], video)
        smaller(video)
        seconds, whole = look(video)
        size, loud = video.stat().st_size, shows_film.loudness(video)
        says = f"{seconds // 60:.0f}:{seconds % 60:02.0f}, {size / 1e6:.1f} MB, {loud}"
        if not whole or abs(seconds - plan["seconds"]) > 0.5:
            report.add("fail", video.name, f"{says}: it has no picture, no sound, or not its whole length of {plan['seconds']:.0f} seconds")
        elif size >= BIGGEST:
            report.add("warn", video.name, f"{says}: too big for a comment on GitHub")
        elif seconds > LONGEST[film]:
            report.add("warn", video.name, f"{says}: long; at most {LONGEST[film]} seconds are better")
        else:
            report.add("ok", video.name, says)
    return report, not any(row.status == "fail" for row in report.rows)
