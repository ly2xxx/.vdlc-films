"""Render a silent animatic, book/<story-name>-animatic.mp4, from the shot plan with ffmpeg."""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable

from vdlc.book import BookInputError, _illustration_target, _load_illustration, _picture_target, _read_script, book_slug
from vdlc.report import Report
from vdlc.shots import ShotsValidationError, validate_shots

FPS = 24
WIDTH = 960
HEIGHT = 720
WHITE_FRAME = f"color=c=white:s={WIDTH}x{HEIGHT}"
ZOOM = 0.15


class AnimaticInputError(ValueError):
    pass
CENTRE_X = "iw/2-(iw/zoom/2)"
CENTRE_Y = "ih/2-(ih/zoom/2)"


def _timestamp(seconds: float) -> str:
    total_ms = int(round(seconds * 1000))
    hours, rest = divmod(total_ms, 3_600_000)
    minutes, rest = divmod(rest, 60_000)
    secs, ms = divmod(rest, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def _frame_for_panel(film_path: str | Path, panel: str) -> str | Path:
    """The illustration when it can be read, else the picture, else a white ffmpeg colour source."""
    film = Path(film_path)
    illustration = _illustration_target(film, panel)
    if illustration.is_file() and _load_illustration(illustration) is not None:
        return illustration
    picture = _picture_target(film, panel)
    if picture.is_file():
        return picture
    return WHITE_FRAME


def zoom_expr(move: str, n: int) -> tuple[str, str, str]:
    """zoompan's z, x and y expressions for a move lasting n frames (on counts the frames from 0)."""
    n = max(1, int(n))
    end = 1 + ZOOM
    if move == "zoom-in":
        return f"min(1+{ZOOM}*on/{n},{end})", CENTRE_X, CENTRE_Y
    if move == "zoom-out":
        return f"max({end}-{ZOOM}*on/{n},1)", CENTRE_X, CENTRE_Y
    if move == "pan-right":
        return f"{end}", f"(iw-iw/zoom)*on/{n}", CENTRE_Y
    if move == "pan-left":
        return f"{end}", f"(iw-iw/zoom)*(1-on/{n})", CENTRE_Y
    return "1", CENTRE_X, CENTRE_Y


def srt(shots: list[dict[str, Any]], script: dict[str, Any]) -> str:
    """One subtitle cue per shot: the panel's narration, timed to the shot."""
    narration = {panel.get("id"): panel.get("narration", "")
                 for scene in script.get("scenes", []) if isinstance(scene, dict)
                 for panel in scene.get("panels", []) if isinstance(panel, dict)}
    cues = []
    start = 0.0
    for number, shot in enumerate(shots, start=1):
        end = start + float(shot["seconds"])
        text = str(narration.get(shot["panel"]) or "").strip()
        cues.append(f"{number}\n{_timestamp(start)} --> {_timestamp(end)}\n{text}")
        start = end
    return "\n\n".join(cues) + "\n" if cues else ""


def segment_filter(zoom: tuple[str, str, str], frames: int) -> str:
    z, x, y = zoom
    return ("scale=1920:1440:force_original_aspect_ratio=decrease,"
            "pad=1920:1440:(ow-iw)/2:(oh-ih)/2:color=white,"
            f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={WIDTH}x{HEIGHT}:fps={FPS},format=yuv420p")


def segment_command(frame: str | Path, zoom: tuple[str, str, str], frames: int,
                    output: str | Path) -> list[str]:
    source = ["-f", "lavfi", "-i", str(frame)] if str(frame).startswith("color=") else ["-i", str(frame)]
    return ["ffmpeg", "-y", *source, "-vf", segment_filter(zoom, frames), "-frames:v", str(frames),
            "-c:v", "libx264", str(output)]


def concat_command(list_file: str | Path, subtitles: str | Path, output: str | Path) -> list[str]:
    return ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file), "-vf", f"subtitles={subtitles}",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]


def _read_shots(path: Path) -> list[dict[str, Any]]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise AnimaticInputError(f"cannot read {path}: {exc}") from None
    shots = data.get("shots") if isinstance(data, dict) else None
    if not isinstance(shots, list):
        raise AnimaticInputError(f"{path} has no shots list")
    try:
        validate_shots({"shots": shots}, [shot.get("panel") if isinstance(shot, dict) else None for shot in shots])
    except ShotsValidationError as exc:
        raise AnimaticInputError(f"{path}: {exc}") from None
    return shots


def _display(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(path)


def animatic_film(film_path: str | Path, force: bool = False,
                  run: Callable[..., Any] = subprocess.run) -> tuple[Report, bool]:
    film = Path(film_path)
    shots_path = film / "book" / "shots.json"
    if not shots_path.is_file():
        raise FileNotFoundError(f"missing {shots_path}; run the shots stage first")
    shots = _read_shots(shots_path)
    report = Report(f"VDLC animatic: {film_path}")
    if shutil.which("ffmpeg") is None:
        report.add("fail", "animatic", "ffmpeg not found")
        return report, False
    try:
        script = _read_script(film)
        title = script["title"]
    except BookInputError:
        script, title = {}, film.name
    output = film / "book" / f"{book_slug(title, film.name)}-animatic.mp4"
    total = sum(shot["seconds"] for shot in shots)
    summary = f"{len(shots)} shots, {total:g} s"
    if not shots:
        report.add("warn", "animatic", "no shots; nothing to render")
        return report, True
    if output.is_file() and not force:
        report.add("ok", "animatic", f"{_display(output)} exists, {summary}")
        return report, True
    with tempfile.TemporaryDirectory(prefix="animatic-") as tmp:
        work = Path(tmp)
        names = []
        try:
            for index, shot in enumerate(shots):
                frames = max(1, int(round(float(shot["seconds"]) * FPS)))
                frame = _frame_for_panel(film, shot["panel"])
                # ffmpeg runs inside the temporary folder, so a file frame needs its full path.
                source = frame if isinstance(frame, str) else frame.resolve()
                name = f"seg-{index:03d}.mp4"
                run(segment_command(source, zoom_expr(shot["move"], frames), frames, name), cwd=work, check=True)
                names.append(name)
            (work / "list.txt").write_text("".join(f"file '{name}'\n" for name in names), encoding="utf-8")
            (work / "subs.srt").write_text(srt(shots, script), encoding="utf-8")
            run(concat_command("list.txt", "subs.srt", "animatic.mp4"), cwd=work, check=True)
        except (OSError, subprocess.CalledProcessError) as exc:
            report.add("fail", "animatic", f"ffmpeg failed: {exc}")
            return report, False
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(work / "animatic.mp4"), str(output))
    report.add("ok", "animatic", f"{_display(output)}, {summary}")
    return report, True
