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


# animatic_film and the CLI

import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402

import vdlc.__main__  # noqa: E402
from vdlc.animatic import AnimaticInputError, animatic_film  # noqa: E402
from vdlc.report import Report  # noqa: E402

HAVE_FFMPEG = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


def _write_shots(film: Path, shots) -> Path:
    data = {"film": film.name, "source": "ollama", "seconds": sum(s["seconds"] for s in shots), "shots": shots}
    return _put(film / "book/shots.json", json.dumps(data))


def _write_script(film: Path, title="The Quiet Rows") -> None:
    panels = [{"id": "p1", "narration": "First.", "shot": "wide", "dialogue": []},
              {"id": "p2", "narration": "Second.", "shot": "close", "dialogue": []},
              {"id": "p3", "narration": "Third.", "shot": "wide", "dialogue": []}]
    _put(film / "book/script.json", json.dumps({"film": film.name, "title": title, "logline": "L.",
                                                "scenes": [{"scene": "1", "panels": panels}]}))


TWO = [{"panel": "p1", "seconds": 2, "move": "zoom-in"}, {"panel": "p2", "seconds": 3, "move": "pan-left"}]


class FakeRun:
    def __init__(self, fail_on=None):
        self.calls = []
        self.fail_on = fail_on

    def __call__(self, cmd, **kwargs):
        self.calls.append((cmd, kwargs))
        if self.fail_on and self.fail_on in cmd:
            raise subprocess.CalledProcessError(1, cmd)
        if cmd[-1] == "animatic.mp4":
            work = Path(kwargs["cwd"])
            self.list_txt = (work / "list.txt").read_text(encoding="utf-8")
            self.subs = (work / "subs.srt").read_text(encoding="utf-8")
            (work / "animatic.mp4").write_bytes(b"mp4")


@pytest.fixture
def ffmpeg(monkeypatch):
    monkeypatch.setattr("vdlc.animatic.shutil.which", lambda name: "/usr/bin/ffmpeg")


def _rows(report, item="animatic"):
    return [(row.status, row.note) for row in report.rows if row.item == item]


def test_animatic_missing_shots_raises(vault, ffmpeg):
    film = _film(vault)
    with pytest.raises(FileNotFoundError):
        animatic_film(film, run=FakeRun())
    assert not list(film.glob("book/*-animatic.mp4"))


@pytest.mark.parametrize("text", ["not json", json.dumps({"film": "x"}),
                                  json.dumps({"shots": [{"panel": "p1", "seconds": 20, "move": "hold"}]})])
def test_animatic_bad_shots_raises_input_error(vault, ffmpeg, text):
    film = _film(vault)
    _put(film / "book/shots.json", text)
    with pytest.raises(AnimaticInputError):
        animatic_film(film, run=FakeRun())


def test_animatic_missing_ffmpeg_reports_fail(vault, monkeypatch):
    film = _film(vault)
    _write_shots(film, TWO)
    monkeypatch.setattr("vdlc.animatic.shutil.which", lambda name: None)
    run = FakeRun()
    report, clean = animatic_film(film, run=run)
    assert clean is False
    assert _rows(report) == [("fail", "ffmpeg not found")]
    assert run.calls == []


def test_animatic_fake_run_writes_final_file(vault, ffmpeg):
    film = _film(vault)
    _write_shots(film, TWO)
    _write_script(film)
    picture = _put(film / "book/pictures/p2.jpg", b"jpeg")
    run = FakeRun()
    report, clean = animatic_film(FILM, run=run)
    assert clean is True
    output = film / "book/the-quiet-rows-animatic.mp4"
    assert output.read_bytes() == b"mp4"
    assert _rows(report) == [("ok", f"{FILM}/book/the-quiet-rows-animatic.mp4, 2 shots, 5 s")]
    (first, first_kw), (second, _), (concat, concat_kw) = run.calls
    assert first[:6] == ["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=white:s=960x720"]
    assert "zoompan=z='min(1+0.15*on/48,1.15)'" in first[first.index("-vf") + 1]
    assert first[-1] == "seg-000.mp4" and first_kw["check"] is True
    # A file frame is passed with its full path, because ffmpeg runs in the temporary folder.
    assert second[3] == str(picture.resolve())
    assert "-frames:v" in second and second[second.index("-frames:v") + 1] == "72"
    assert concat == ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "list.txt", "-vf", "subtitles=subs.srt",
                      "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "animatic.mp4"]
    assert concat_kw["cwd"] == first_kw["cwd"]
    assert run.list_txt == "file 'seg-000.mp4'\nfile 'seg-001.mp4'\n"
    assert run.subs.startswith("1\n00:00:00,000 --> 00:00:02,000\nFirst.\n\n2\n00:00:02,000 --> 00:00:05,000\nSecond.")
    # The temporary folder is gone.
    assert not Path(first_kw["cwd"]).exists()


def test_animatic_without_script_uses_folder_name(vault, ffmpeg):
    film = _film(vault)
    _write_shots(film, TWO)
    report, clean = animatic_film(film, run=FakeRun())
    assert clean is True
    assert (film / "book/001-walter-dad-animatic.mp4").is_file()


def test_animatic_keeps_existing_file_without_force(vault, ffmpeg):
    film = _film(vault)
    _write_shots(film, TWO)
    _write_script(film)
    output = _put(film / "book/the-quiet-rows-animatic.mp4", b"old")
    run = FakeRun()
    report, _ = animatic_film(FILM, run=run)
    assert run.calls == []
    assert output.read_bytes() == b"old"
    assert _rows(report) == [("ok", f"{FILM}/book/the-quiet-rows-animatic.mp4 exists, 2 shots, 5 s")]
    animatic_film(FILM, force=True, run=run)
    assert output.read_bytes() == b"mp4"


def test_animatic_ffmpeg_failure_reports_fail_and_keeps_old_file(vault, ffmpeg):
    film = _film(vault)
    _write_shots(film, TWO)
    _write_script(film)
    output = _put(film / "book/the-quiet-rows-animatic.mp4", b"old")
    report, clean = animatic_film(FILM, force=True, run=FakeRun(fail_on="seg-001.mp4"))
    assert clean is False
    assert [status for status, _ in _rows(report)] == ["fail"]
    assert _rows(report)[0][1].startswith("ffmpeg failed:")
    assert output.read_bytes() == b"old"


def test_animatic_no_shots_warns(vault, ffmpeg):
    film = _film(vault)
    _write_shots(film, [])
    run = FakeRun()
    report, clean = animatic_film(film, run=run)
    assert clean is True
    assert _rows(report) == [("warn", "no shots; nothing to render")]
    assert run.calls == []


def test_main_animatic_force_calls_animatic_film(vault, monkeypatch):
    seen = {}

    def fake(film, force=False):
        seen["film"], seen["force"] = film, force
        return Report("VDLC animatic"), True

    monkeypatch.setattr(vdlc.__main__, "animatic_film", fake)
    assert vdlc.__main__.main(["animatic", FILM, "--force"]) == 0
    assert seen == {"film": FILM, "force": True}
    assert vdlc.__main__.main(["animatic", FILM]) == 0
    assert seen["force"] is False


def test_main_animatic_missing_shots_exits_two(vault, capsys):
    assert vdlc.__main__.main(["animatic", FILM]) == 2
    assert "shots" in capsys.readouterr().out


def test_main_animatic_bad_shots_exits_two(vault):
    _put(_film(vault) / "book/shots.json", "not json")
    assert vdlc.__main__.main(["animatic", FILM]) == 2


def test_main_animatic_missing_ffmpeg_exits_one(vault, monkeypatch, capsys):
    _write_shots(_film(vault), TWO)
    monkeypatch.setattr("vdlc.animatic.shutil.which", lambda name: None)
    assert vdlc.__main__.main(["animatic", FILM]) == 1
    out = capsys.readouterr().out
    assert "fail" in out and "ffmpeg not found" in out


@pytest.mark.skipif(not HAVE_FFMPEG, reason="ffmpeg not available")
def test_real_render_width_height_and_duration(vault):
    from PIL import Image

    film = _film(vault)
    _write_script(film)
    _put(film / "book/illustrations/p1.svg", SVG)
    (film / "book/pictures").mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (400, 300), (40, 120, 200)).save(film / "book/pictures/p2.jpg", "JPEG")
    shots = [{"panel": "p1", "seconds": 2, "move": "zoom-in"}, {"panel": "p2", "seconds": 2, "move": "pan-left"},
             {"panel": "p3", "seconds": 2, "move": "zoom-out"}]
    _write_shots(film, shots)
    report, clean = animatic_film(FILM)
    assert clean is True, [(r.status, r.note) for r in report.rows]
    output = film / "book/the-quiet-rows-animatic.mp4"
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height:format=duration", "-of", "json", str(output)],
                           capture_output=True, text=True, check=True)
    info = json.loads(probe.stdout)
    assert (info["streams"][0]["width"], info["streams"][0]["height"]) == (960, 720)
    assert abs(float(info["format"]["duration"]) - 6.0) <= 0.1


@pytest.mark.skipif(not HAVE_FFMPEG, reason="ffmpeg not available")
def test_real_render_every_move(tmp_path):
    for move in MOVES:
        cmd = segment_command(WHITE_FRAME, zoom_expr(move, 12), 12, tmp_path / f"{move}.mp4")
        subprocess.run(cmd, capture_output=True, check=True)
        assert (tmp_path / f"{move}.mp4").stat().st_size > 0
