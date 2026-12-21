from pathlib import Path

import pytest

from vdlc.animatic import (WHITE_FRAME, _frame_for_panel, _timestamp, concat_command, segment_command, srt,
                           zoom_expr)
from vdlc.shots import MOVES

FILM = "films/001-walter-dad"
SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><rect width="10" height="10" fill="red"/></svg>'
CENTRE = ("iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)")


def _film(vault) -> Path:
    return vault / FILM


def _put(path: Path, data) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, bytes):
        path.write_bytes(data)
    else:
        path.write_text(data, encoding="utf-8")
    return path


def test_frame_fallback_prefers_illustration_then_jpeg_then_white(vault):
    film = _film(vault)
    illustration = _put(film / "book/illustrations/p1.svg", SVG)
    _put(film / "book/pictures/p1.jpg", b"jpeg")
    picture = _put(film / "book/pictures/p2.jpg", b"jpeg")
    assert _frame_for_panel(film, "p1") == illustration
    assert _frame_for_panel(film, "p2") == picture
    assert _frame_for_panel(film, "p3") == WHITE_FRAME
    assert WHITE_FRAME == "color=c=white:s=960x720"


def test_frame_fallback_skips_unreadable_illustration(vault):
    film = _film(vault)
    _put(film / "book/illustrations/p1.svg", "<svg><not closed")
    picture = _put(film / "book/pictures/p1.jpg", b"jpeg")
    assert _frame_for_panel(film, "p1") == picture
    _put(film / "book/illustrations/p2.svg", "<svg><not closed")
    assert _frame_for_panel(film, "p2") == WHITE_FRAME


def test_zoom_expressions():
    assert zoom_expr("hold", 48) == ("1", *CENTRE)
    assert zoom_expr("zoom-in", 100) == ("min(1+0.15*on/100,1.15)", *CENTRE)
    assert zoom_expr("zoom-out", 100) == ("max(1.15-0.15*on/100,1)", *CENTRE)
    assert zoom_expr("pan-right", 100) == ("1.15", "(iw-iw/zoom)*on/100", CENTRE[1])
    assert zoom_expr("pan-left", 100) == ("1.15", "(iw-iw/zoom)*(1-on/100)", CENTRE[1])


def test_zoom_expr_covers_every_move_and_holds_unknown():
    assert len({zoom_expr(move, 48) for move in MOVES}) == len(MOVES)
    assert zoom_expr("shake", 48) == zoom_expr("hold", 48)
    assert zoom_expr("zoom-in", 0) == ("min(1+0.15*on/1,1.15)", *CENTRE)


def test_timestamp():
    assert _timestamp(0) == "00:00:00,000"
    assert _timestamp(1.5) == "00:00:01,500"
    assert _timestamp(3723.0456) == "01:02:03,046"


def test_srt_times_narration_to_shots():
    shots = [{"panel": "p1", "seconds": 1.5, "move": "hold"}, {"panel": "p2", "seconds": 2.0, "move": "hold"}]
    script = {"scenes": [{"panels": [{"id": "p1", "narration": "First."}, {"id": "p2", "narration": "Second."}]}]}
    assert srt(shots, script) == ("1\n00:00:00,000 --> 00:00:01,500\nFirst.\n\n"
                                  "2\n00:00:01,500 --> 00:00:03,500\nSecond.\n")


def test_srt_unknown_panel_gets_empty_cue_and_no_shots_is_empty():
    shots = [{"panel": "x", "seconds": 2, "move": "hold"}]
    assert srt(shots, {}) == "1\n00:00:00,000 --> 00:00:02,000\n\n"
    assert srt([], {}) == ""


def test_segment_command():
    cmd = segment_command("pictures/p1.jpg", ("z", "x", "y"), 48, "seg-000.mp4")
    assert cmd[:5] == ["ffmpeg", "-y", "-i", "pictures/p1.jpg", "-vf"]
    assert cmd[5] == ("scale=1920:1440:force_original_aspect_ratio=decrease,"
                      "pad=1920:1440:(ow-iw)/2:(oh-ih)/2:color=white,"
                      "zoompan=z='z':x='x':y='y':d=48:s=960x720:fps=24,format=yuv420p")
    assert cmd[6:] == ["-frames:v", "48", "-c:v", "libx264", "seg-000.mp4"]


def test_segment_command_uses_lavfi_for_white_frame():
    cmd = segment_command(WHITE_FRAME, zoom_expr("hold", 24), 24, "seg-001.mp4")
    assert cmd[:6] == ["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=white:s=960x720"]


def test_concat_command():
    assert concat_command("list.txt", "subs.srt", "animatic.mp4") == [
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "list.txt", "-vf", "subtitles=subs.srt",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "animatic.mp4"]
