<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#done,docs/vdlc-explain.md#piece-6@4fa0a8d -->
## Approach
Add `vdlc_explain/sound.py` and `vdlc_explain/film.py` beside the completed scan/map/page/lines/timeline stages, reuse `vdlc_cartoon.voices.record`, `vdlc_cartoon.sound.mix` and `vdlc_shows.film.render` without touching old packages, add lazy `voices`, `sound` and `film` CLI branches, and prove each step with injected doubles plus a byte-for-byte old-parts snapshot.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| Running `voices` writes `voices.json` in `--out` with each line’s `said` text and `lines` holding seconds and mouth, plus the recordings under `voice/`. | 1, 2, 3, 19 | Phase 1 |
| Running `sound` writes `<film>.wav` and `<film>.timeline.json` in `--out`; a line changed since its recording stops `sound` instead of using the stale take. | 4, 5, 6, 7, 8, 9, 19 | Phase 2 |
| Running `film` writes `<repository>-for-everyone.mp4` and `<repository>-for-developers.mp4`, each checked for length, sound, loudness and size under 10 MB. | 10, 11, 12, 13, 14, 15, 16, 19 | Phase 3 |
| A scene lasts as long as its lines, and movements are timed to the words that name them. | 5, 6, 7 | Phase 2 |
| `__main__.py` imports `sound` and `film` only inside `run`; the cartoon’s voices, sounds and music and the shows’ mix and renderer are reused, with no existing film, cartoon or show step changed. | 17, 18, 19, 20 | Phase 4 for 17, 18, 20; Phases 1–3 for 19 |
| The existing tests still pass. | 21 | Final whole-suite verification after Phase 4 |

## Phase 1: Voices recording and the `voices` command
<!-- phase: 1 -->
<!-- targets: vdlc_explain/sound.py, vdlc_explain/__main__.py, tests/explain/test_voices.py -->
<!-- frozen: tests/explain/conftest.py, tests/explain/test_files.py, tests/explain/test_lines.py, tests/explain/test_lines_command.py, tests/explain/test_lines_write.py, tests/explain/test_map.py, tests/explain/test_map_check.py, tests/explain/test_map_safety.py, tests/explain/test_mask_read.py, tests/explain/test_outline.py, tests/explain/test_page_command.py, tests/explain/test_page_pull_request.py, tests/explain/test_page_readme.py, tests/explain/test_scan.py, tests/explain/test_stage.py, tests/explain/test_stage_text.py, tests/explain/test_still_command.py, tests/explain/test_timeline.py, tests/explain/test_workflow.py, tests/test_readme.py, vdlc/**, vdlc_cartoon/**, vdlc_shows/**, vdlc_explain/lines.py, vdlc_explain/timeline.py, vdlc_explain/map.py, vdlc_explain/page.py, vdlc_explain/scan.py, vdlc_explain/stage.py -->

**Goal:** Running the new `voices` command writes `voices.json` and one recording under `voice/` for every approved line, or writes neither when there are no films to make.

**Changes:**
- `vdlc_explain/sound.py`: create the module with top-level imports `json`, `Path`, `Any`, `from vdlc.report import Report`, `from vdlc_explain.lines import to_make, read_lines`. Add private helpers:
  - `def _script(lines: list[Any]) -> dict[str, Any]:` returns `{"lines": [{"id": line.id, "who": line.who, "text": line.text, "mood": line.mood} for line in lines]}`.
  - `def _voices(lines: list[Any]) -> dict[str, dict[str, Any]]:` returns `{line.who: {"voice": line.who, "pace": 1.0, "change": 0} for line in lines}` with duplicate speakers collapsed by dict comprehension.
  - `def _recorded_lines(recorded: Any) -> dict[str, Any]:` returns `recorded["lines"]` when `recorded` is a dict with a `"lines"` key, else `recorded` when it is a dict, else `{}`.
- `vdlc_explain/sound.py`: add exactly:
  ```python
  def voices_repo(root: str | Path, out: str | Path, speak) -> tuple[Report, bool]:
  ```
  It calls `to_make(root)`; if empty it returns `Report(), False` and creates no `out/voices.json` and no `out/voice/`. Otherwise it reads `read_lines(root, film)` for every film in order, concatenates the lines, builds `script = _script(lines)`, builds `voices = _voices(lines)`, creates `folder = Path(out) / "voice"`, imports `record` inside the function with `from vdlc_cartoon.voices import record`, and calls `record(script, voices, speak, folder)`. It then writes `Path(out) / "voices.json"` with UTF-8 JSON `{"said": {line.id: line.text for line in lines}, "lines": lines_out}` where each `lines_out[line.id]` is `{"seconds": float(got.get("seconds", 0.0)), "mouth": got.get("mouth", "closed")}` from `_recorded_lines(recorded).get(line.id, {})`. It returns `Report(), True`.
- `vdlc_explain/__main__.py`: extend `build_parser()` with a `voices` subparser taking `--out` default `"."`; keep the existing global `--root`. In `run(args)`, before the existing branches, add `if args.command == "voices":` which imports `voices_repo` with `from vdlc_explain.sound import voices_repo`, imports the caller-supplied production speaker with `from vdlc_cartoon.voices import speak`, and returns `voices_repo(args.root, args.out, speak)`. Do not add a top-level import of `vdlc_explain.sound` or `vdlc_explain.film`.

**Definition of done:**
- [ ] `tests/explain/test_voices.py`, test `test_voices_writes_said_and_lines_and_recordings`: monkeypatch `vdlc_explain.sound.to_make` to return `["everyone"]`, monkeypatch `vdlc_explain.sound.read_lines` to return `[SimpleNamespace(id="l1", who="narrator", text="Hello", mood="calm")]`, inject `sys.modules["vdlc_cartoon.voices"] = SimpleNamespace(record=fake_record)` where `fake_record` creates `Path(folder)/"l1.wav"` and returns `{"lines": {"l1": {"seconds": 1.25, "mouth": "open"}}}`, call `voices_repo(tmp_path, out, speak)`, assert `ok is True`, `voices.json` has `{"said": {"l1": "Hello"}, "lines": {"l1": {"seconds": 1.25, "mouth": "open"}}}`, `voice/l1.wav` exists, and the fake received the same `speak` object.
- [ ] `tests/explain/test_voices.py`, test `test_voices_with_no_films_writes_nothing`: monkeypatch `to_make` to return `[]`, call `voices_repo`, assert `(Report, False)` result, `voices.json` absent, and `out/voice` absent.
- [ ] `tests/explain/test_voices.py`, test `test_voices_command_calls_voices_repo`: monkeypatch `vdlc_explain.sound.voices_repo` to a spy returning `(Report(), True)`, monkeypatch `sys.modules["vdlc_cartoon.voices"] = SimpleNamespace(speak=object())`, call `main(["voices", "--out", str(out)])`, assert exit code `0` and the spy saw `root="."`, `out=str(out)`, and the patched speaker.
- [ ] CLI smoke check: `python -m vdlc_explain --help` lists `voices`; `python -m vdlc_explain voices --help` lists `--out` and no `--film` selector.

**Verify:**
```bash
python -m pytest tests/explain/test_voices.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Sound mix, timeline guard and the `sound` command
<!-- phase: 2 -->
<!-- targets: vdlc_explain/sound.py, vdlc_explain/__main__.py, tests/explain/test_sound.py -->
<!-- frozen: tests/explain/conftest.py, tests/explain/test_voices.py, tests/explain/test_files.py, tests/explain/test_lines.py, tests/explain/test_lines_command.py, tests/explain/test_lines_write.py, tests/explain/test_map.py, tests/explain/test_map_check.py, tests/explain/test_map_safety.py, tests/explain/test_mask_read.py, tests/explain/test_outline.py, tests/explain/test_page_command.py, tests/explain/test_page_pull_request.py, tests/explain/test_page_readme.py, tests/explain/test_scan.py, tests/explain/test_stage.py, tests/explain/test_stage_text.py, tests/explain/test_still_command.py, tests/explain/test_timeline.py, tests/explain/test_workflow.py, tests/test_readme.py, vdlc/**, vdlc_cartoon/**, vdlc_shows/**, vdlc_explain/lines.py, vdlc_explain/timeline.py, vdlc_explain/map.py, vdlc_explain/page.py, vdlc_explain/scan.py, vdlc_explain/stage.py -->

**Goal:** Running the new `sound` command writes `<film>.wav` and `<film>.timeline.json` for each made film only when every current line still matches its recorded `said` text and has a recording.

**Changes:**
- `vdlc_explain/sound.py`: add `import wave`, `from vdlc_explain.map import read_map`, and `from vdlc_explain.timeline import timeline` at top level. Add:
  ```python
  def mix(plan: dict[str, Any], folder: Path) -> "np.ndarray":
  ```
  Use `if TYPE_CHECKING: import numpy as np` so no top-level numpy import. The body is exactly `from vdlc_cartoon.sound import mix as cartoon_mix; return cartoon_mix(plan, folder)`.
- `vdlc_explain/sound.py`: add `def _write_wav(samples: Any, path: Path) -> None:` which imports `numpy as np` and `from vdlc_cartoon.sfx import RATE` inside the function, converts `np.asarray(samples)` to mono `int16` (clip float data to `[-1.0, 1.0]`, multiply by `32767`, cast to `np.int16`), and writes with `wave.open(str(path), "wb")`, `setnchannels(1)`, `setsampwidth(2)`, `setframerate(RATE)`, `writeframes(data.tobytes())`. Tests may monkeypatch `_write_wav`.
- `vdlc_explain/sound.py`: add exactly:
  ```python
  def sound_repo(root: str | Path, out: str | Path) -> tuple[Report, bool]:
  ```
  It sets `out = Path(out)`, calls `to_make(root)` and returns `Report(), False` when empty. It returns `Report(), False` when `out/voices.json` is missing or unreadable. It reads `voices` JSON, builds `recorded = {"lines": voices.get("lines", {})}`, and calls `read_map(root)`. For each film in `to_make(root)` order it reads `lines = read_lines(root, film)`, then validates every line: `voices["said"].get(line.id) == line.text` and `(out / "voice" / f"{line.id}.wav").is_file()`. On a text mismatch it returns a stale-take `Report, False` and writes neither `out/<film>.wav` nor `out/<film>.timeline.json`. On a missing recording it returns `Report, False` and writes neither. After validation it calls `plan = timeline(made, film, lines, recorded)`, `audio = mix(plan, out / "voice")`, writes `out/<film>.wav` with `_write_wav(audio, ...)`, and writes `out/<film>.timeline.json` as UTF-8 JSON with `json.dumps(plan, indent=2, ensure_ascii=False)`. It returns `Report(), True` after all made films succeed.
- `vdlc_explain/__main__.py`: add a `sound` subparser taking `--out` default `"."`. In `run(args)`, add `if args.command == "sound":` which imports `sound_repo` inside the branch with `from vdlc_explain.sound import sound_repo` and returns `sound_repo(args.root, args.out)`. Preserve the existing branches.

**Definition of done:**
- [ ] `tests/explain/test_sound.py`, test `test_sound_writes_wav_and_timeline_for_each_film`: monkeypatch `to_make` to return `["everyone", "developer"]`, `read_map` to return `object()`, `read_lines` to return `[SimpleNamespace(id="l1", who="narrator", text="Hello", mood="calm")]`, `timeline` to a spy returning a `PLAN` dict, and `_write_wav` to write `b"RIFF"`; create `voices.json` with matching `said` and `lines`, and `voice/l1.wav`; assert both `.wav` and `.timeline.json` files exist, `timeline` was called twice with `(made, film, lines, {"lines": voices["lines"]})`, and each timeline JSON equals the spy `PLAN`.
- [ ] `tests/explain/test_sound.py`, test `test_scene_and_cues_follow_the_lines`: use a `PLAN` fixture containing all keys `film`, `seconds`, `frames`, `scenes`, `lines`, `captions`, `sounds`; each scene has `start`, `open`, `end`; each line has `id`, `scene`, `start`, `end`, `from`; each scene `cues` maps cue names to times. Assert `scene["start"] < first_line["start"]`, `scene["open"] > last_line["end"]`, `scene["end"] > scene["open"]`, and for every cue `(name, at)` the line with `line["from"] == name` satisfies `line["start"] <= at <= line["end"]`.
- [ ] `tests/explain/test_sound.py`, test `test_stale_line_stops_sound_without_writing`: create `voices.json` where `said["l1"] == "Old"` but `read_lines` returns `text="New"` and `voice/l1.wav` exists; assert the result is `(Report, False)`, no `everyone.wav`, and no `everyone.timeline.json`.
- [ ] `tests/explain/test_sound.py`, tests `test_missing_voices_json_stops_sound` and `test_missing_recording_stops_sound`: in each case assert `(Report, False)` and neither `everyone.wav` nor `everyone.timeline.json` exists.
- [ ] `tests/explain/test_sound.py`, test `test_sound_uses_cartoon_mix`: inject `sys.modules["vdlc_cartoon.sound"] = SimpleNamespace(mix=fake_mix)` where `fake_mix` records `(plan, folder)` and returns `[0.0]`, monkeypatch `_write_wav` to a no-op, run a valid `sound_repo`, assert `fake_mix` was called with the timeline plan and `out / "voice"`; also call `sound_module.mix(plan, folder)` directly and assert it returns the fake’s return value.
- [ ] CLI smoke check: `python -m vdlc_explain sound --help` lists `--out`; `python -m vdlc_explain --help` lists `sound`.

**Verify:**
```bash
python -m pytest tests/explain/test_sound.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Film rendering, media checks and the `film` command
<!-- phase: 3 -->
<!-- targets: vdlc_explain/film.py, vdlc_explain/__main__.py, tests/explain/test_film.py -->
<!-- frozen: tests/explain/conftest.py, tests/explain/test_voices.py, tests/explain/test_sound.py, tests/explain/test_files.py, tests/explain/test_lines.py, tests/explain/test_lines_command.py, tests/explain/test_lines_write.py, tests/explain/test_map.py, tests/explain/test_map_check.py, tests/explain/test_map_safety.py, tests/explain/test_mask_read.py, tests/explain/test_outline.py, tests/explain/test_page_command.py, tests/explain/test_page_pull_request.py, tests/explain/test_page_readme.py, tests/explain/test_scan.py, tests/explain/test_stage.py, tests/explain/test_stage_text.py, tests/explain/test_still_command.py, tests/explain/test_timeline.py, tests/explain/test_workflow.py, tests/test_readme.py, vdlc/**, vdlc_cartoon/**, vdlc_shows/**, vdlc_explain/lines.py, vdlc_explain/timeline.py, vdlc_explain/map.py, vdlc_explain/page.py, vdlc_explain/scan.py, vdlc_explain/stage.py, vdlc_explain/sound.py -->

**Goal:** Running the new `film` command writes the two correctly named MP4s for the repository only when each rendered temp video passes length, audio-stream, loudness and `< 10_000_000` byte checks.

**Changes:**
- `vdlc_explain/film.py`: create the module with top-level imports `json`, `Path`, `Any`, `subprocess`, `from vdlc.report import Report`, `from vdlc_explain.map import repository_name`, `from vdlc_explain.lines import to_make`.
- `vdlc_explain/film.py`: add exactly:
  ```python
  def video_name(repository: str, film: str) -> str:
  ```
  returns `f"{repository}-for-everyone.mp4"` for `film == "everyone"`, `f"{repository}-for-developers.mp4"` for `film == "developer"`, and raises `ValueError(f"unknown film: {film}")` otherwise.
- `vdlc_explain/film.py`: add `class _Stage` with `__init__(self, plan: dict[str, Any])` and `svg(self, t: float) -> str` returning the inside of a 1280×720 SVG. It picks the scene whose `start <= t < end`, picks the caption whose `start <= t < end` from `plan["captions"]`, XML-escapes text with `xml.sax.saxutils.escape`, and draws a dark background plus the scene name and caption. Do not copy any cartoon stage file.
- `vdlc_explain/film.py`: add `def _make_frames(plan: dict[str, Any], stage: Any, folder: Path) -> Any:` which imports `shoot, _Frames` inside the function with `from vdlc_cartoon.frames import shoot, _Frames`, creates `shots = [(i / 24.0, folder / f"{i:05d}.svg") for i in range(int(plan["frames"]))]`, calls `shoot(stage, shots)`, and returns `_Frames(folder)`. Tests may monkeypatch `_make_frames`.
- `vdlc_explain/film.py`: add `def _probe(path: Path) -> dict[str, Any]:` returning `{"frames": int, "has_audio": bool, "loudness_ok": bool}`. Use `subprocess.run` with `ffprobe` for `frames` and audio-stream presence. For `loudness_ok`, call the existing show film loudness check `vdlc_shows.film.loud(str(path))` and accept its boolean result or the boolean half of a `(Report, bool)` tuple; do not introduce a new numeric loudness threshold. Tests monkeypatch `_probe`.
- `vdlc_explain/film.py`: add exactly:
  ```python
  def film_repo(root: str | Path, out: str | Path) -> tuple[Report, bool]:
  ```
  It sets `out = Path(out)`, `repository = repository_name(root)`, `films = to_make(root)`, and returns `Report(), False` when empty. It pre-validates every film: `out/<film>.wav` and `out/<film>.timeline.json` must exist, otherwise it returns `Report, False` and writes no `.mp4`. For each film it reads the plan JSON, builds `stage = _Stage(plan)`, creates `frames_folder = out / "frames" / film`, gets `frames = _make_frames(plan, stage, frames_folder)`, computes `final = out / video_name(repository, film)` and `temp = out / f".{video_name(repository, film)}.tmp.mp4"`, imports renderer inside the function with `from vdlc_shows.film import render`, and calls `render(stage, str(out / f"{film}.wav"), frames, str(temp))`. It then calls `_probe(temp)` and checks `abs(probe["frames"] - int(plan["frames"])) <= 1`, `probe["has_audio"] is True`, `probe["loudness_ok"] is True`, and `temp.stat().st_size < 10_000_000`. On any failed check it removes `temp` and `final`, reports the failure, and returns `Report, False`. On success it `temp.replace(final)` and continues. It returns `Report(), True` after all films pass.
- `vdlc_explain/__main__.py`: add a `film` subparser taking `--out` default `"."`. In `run(args)`, add `if args.command == "film":` which imports `film_repo` inside the branch with `from vdlc_explain.film import film_repo` and returns `film_repo(args.root, args.out)`. Preserve all existing branches.

**Definition of done:**
- [ ] `tests/explain/test_film.py`, test `test_video_name`: assert the two exact names and assert `ValueError` for `"other"`.
- [ ] `tests/explain/test_film.py`, test `test_film_writes_both_videos_when_checks_pass`: create both `.wav` and `.timeline.json` files, monkeypatch `to_make` to return `["everyone", "developer"]`, `repository_name` to return `"repo"`, `_make_frames` to return `sentinel.frames`, `_probe` to return `{"frames": plan["frames"], "has_audio": True, "loudness_ok": True}`, and inject `sys.modules["vdlc_shows.film"] = SimpleNamespace(render=fake_render)` where `fake_render(stage, sound, frames, out_path)` writes `b"mp4"` to `Path(out_path)` and records the call. Assert `repo-for-everyone.mp4` and `repo-for-developers.mp4` exist, `fake_render` was called twice, and `sound` is the matching `.wav` path.
- [ ] `tests/explain/test_film.py`, tests `test_length_failure_leaves_no_mp4`, `test_sound_failure_leaves_no_mp4`, `test_loudness_failure_leaves_no_mp4`: use the passing setup but override `_probe` with `frames = plan["frames"] + 2`, `has_audio = False`, or `loudness_ok = False` respectively; assert `(Report, False)`, the final MP4 is absent, and the temp `.tmp.mp4` is absent.
- [ ] `tests/explain/test_film.py`, test `test_size_failure_leaves_no_mp4`: have `fake_render` create a temp file of exactly `10_000_000` bytes with `with open(out_path, "wb") as handle: handle.seek(9_999_999); handle.write(b"\0")`; leave `_probe` passing; assert `(Report, False)`, final absent, temp absent.
- [ ] `tests/explain/test_film.py`, test `test_missing_wav_or_timeline_writes_no_mp4`: omit `everyone.wav`; assert `(Report, False)`, no final MP4, and `fake_render` was not called.
- [ ] `tests/explain/test_film.py`, test `test_empty_films_writes_no_mp4`: monkeypatch `to_make` to return `[]`; assert `(Report, False)` and no `.mp4` in `out`.
- [ ] CLI smoke check: `python -m vdlc_explain film --help` lists `--out`; `python -m vdlc_explain --help` lists `film`.

**Verify:**
```bash
python -m pytest tests/explain/test_film.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Lazy imports and unchanged old parts
<!-- phase: 4 -->
<!-- targets: tests/explain/test_film_imports.py -->
<!-- frozen: vdlc_explain/__main__.py, vdlc_explain/sound.py, vdlc_explain/film.py, vdlc_explain/lines.py, vdlc_explain/timeline.py, vdlc_explain/map.py, vdlc_explain/page.py, vdlc_explain/scan.py, vdlc_explain/stage.py, tests/explain/conftest.py, tests/explain/test_voices.py, tests/explain/test_sound.py, tests/explain/test_film.py, tests/explain/test_files.py, tests/explain/test_lines.py, tests/explain/test_lines_command.py, tests/explain/test_lines_write.py, tests/explain/test_map.py, tests/explain/test_map_check.py, tests/explain/test_map_safety.py, tests/explain/test_mask_read.py, tests/explain/test_outline.py, tests/explain/test_page_command.py, tests/explain/test_page_pull_request.py, tests/explain/test_page_readme.py, tests/explain/test_scan.py, tests/explain/test_stage.py, tests/explain/test_stage_text.py, tests/explain/test_still_command.py, tests/explain/test_timeline.py, tests/explain/test_workflow.py, tests/test_readme.py, vdlc/**, vdlc_cartoon/**, vdlc_shows/** -->

**Goal:** Prove `vdlc_explain.__main__` is lazy and every pre-change old part is byte-for-byte identical to the approved tag.

**Changes:**
- `tests/explain/test_film_imports.py`: create with `import importlib`, `import subprocess`, `import sys`, `from pathlib import Path`, `from types import SimpleNamespace`, `import pytest`, `from vdlc.report import Report`. Add constant `TAG = "sdlc/036-vdlc-explain-piece-6-the-films/approved"` and `OLD_PARTS = ("vdlc", "vdlc_cartoon", "vdlc_shows", ".github/workflows", "templates", "requirements.txt", "requirements-cartoon.txt")`.
- `tests/explain/test_film_imports.py`: add `def test_importing_main_does_not_load_sound_or_film():` which pops `"vdlc_explain.__main__"`, `"vdlc_explain.sound"` and `"vdlc_explain.film"` from `sys.modules`, imports `vdlc_explain.__main__` with `importlib.import_module`, and asserts neither `"vdlc_explain.sound"` nor `"vdlc_explain.film"` is in `sys.modules`.
- `tests/explain/test_film_imports.py`: add `def test_run_imports_each_command_module_inside_the_call(monkeypatch):` which installs fake modules in `sys.modules`: `"vdlc_explain.sound"` with `voices_repo` and `sound_repo` spies returning `(Report(), True)`, `"vdlc_explain.film"` with `film_repo` spy returning `(Report(), True)`, and `"vdlc_cartoon.voices"` with `speak=object()`. It calls `run(SimpleNamespace(command="voices", root=".", out="."))`, `run(SimpleNamespace(command="sound", root=".", out="."))` and `run(SimpleNamespace(command="film", root=".", out="."))`, asserting each spy was called once.
- `tests/explain/test_film_imports.py`: add `def test_old_parts_are_byte_identical_to_approved_tag():` which runs `subprocess.run(["git", "ls-tree", "-r", "--name-only", TAG, "--", *OLD_PARTS], check=True, capture_output=True, text=True)`, splits stdout into `paths`, and for each path compares `subprocess.run(["git", "show", f"{TAG}:{path}"], check=True, capture_output=True).stdout` with `(Path.cwd() / path).read_bytes()`. No network, no services, no teardown needed.

**Definition of done:**
- [ ] `tests/explain/test_film_imports.py`, test `test_importing_main_does_not_load_sound_or_film`: proves spec 17 by importing `vdlc_explain.__main__` with both modules absent from `sys.modules`.
- [ ] `tests/explain/test_film_imports.py`, test `test_run_imports_each_command_module_inside_the_call`: proves spec 18 for `voices`, `sound` and `film` by executing `run` with injected module doubles and observing each call.
- [ ] `tests/explain/test_film_imports.py`, test `test_old_parts_are_byte_identical_to_approved_tag`: proves spec 20 for every file listed by the approved tag under `vdlc/`, `vdlc_cartoon/`, `vdlc_shows/`, `.github/workflows/`, `templates/`, `requirements.txt` and `requirements-cartoon.txt`.
- [ ] The final whole-suite verification, run by the pipeline after this phase, executes `python -m pytest -q` and passes with at least one collected test, proving spec 21.

**Verify:**
```bash
python -m pytest tests/explain/test_film_imports.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- `vdlc_cartoon.voices.record` return shape and recording filenames may differ from the assumed dict with `"lines"` and `voice/<id>.wav`; Phase 1’s tests and Phase 2’s stale/missing-recording tests catch it.
- The production speaker name in `vdlc_cartoon.voices` is not shown in the approved facts; Phase 1’s CLI test injects a fake and the final run would fail fast if the real name differs.
- The existing show film check entry points and loudness return shape are not shown; Phase 3 isolates them in `_probe`, and its failure tests catch an incorrect adapter before the final verification.
- `numpy` is needed at runtime but is not in `requirements.txt`, which spec 20 freezes; tests avoid top-level numpy by using doubles, and the final run needs the operator’s environment to provide `requirements-cartoon` as noted below.
- The approved tag snapshot test will fail if the tag is missing or if any old file is accidentally edited; Phase 4 catches this.
- Running the whole suite only at final verification could miss an interaction earlier; each phase’s own tests plus the final `python -m pytest -q` catch phase-local and suite-wide regressions.

## Open questions
- `vdlc_cartoon.voices.record`’s return value and file naming are not shown in the approved facts. Assumption: it returns a dict with a `"lines"` mapping, and writes `voice/<line id>.wav`; `voices_repo` normalises both possibilities and Phase 1/2 tests pin the assumed shape.
- The approved material names no production `speak` callable. Assumption: the CLI imports `speak` from `vdlc_cartoon.voices`; library callers pass their own `speak`, and tests inject a fake.
- The show film check functions’ exact names and return shapes are not shown. Assumption: loudness is available through `vdlc_shows.film.loud`; `_probe` is the single adapter and tests patch it, so a different real signature requires changing only `_probe`.
- `numpy` is required by `sound.py`/`film.py` at runtime, but spec 20 freezes `requirements.txt` and `requirements-cartoon.txt`. Assumption: verification’s `uv pip install -r requirements.txt` environment still has the cartoon dependencies available; if not, the spec must allow a dependency-file change.
- Line ids are assumed unique across both films, as the spec’s open question states, so one `voices.json` can be keyed by line id for all recorded films; Phase 1 tests use one id and Phase 2 tests reuse the same id per film.
- The approved size limit is taken as `10,000,000` bytes, and a file at exactly that size fails, per spec 14 and the spec’s open question.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/036-vdlc-explain-piece-6-the-films/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/036-vdlc-explain-piece-6-the-films`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

