"""Render a silent animatic, book/<story-name>-animatic.mp4, from the shot plan with ffmpeg."""

from pathlib import Path
from typing import Any

from vdlc.book import _illustration_target, _load_illustration, _picture_target

FPS = 24
WIDTH = 960
HEIGHT = 720
WHITE_FRAME = f"color=c=white:s={WIDTH}x{HEIGHT}"
ZOOM = 0.15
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
