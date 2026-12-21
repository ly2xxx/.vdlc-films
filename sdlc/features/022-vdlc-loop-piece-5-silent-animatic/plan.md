<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-loop.md#rules-for-every-piece,docs/vdlc-loop.md#facts-the-plan-must-not-guess,docs/vdlc-loop.md#done,docs/vdlc-loop.md#piece-5@1eca4d7 -->
## Approach
Add pure animatic helpers and tests first, then render through `animatic_film` and the CLI, then wire the workflow, then update README, so each phase proves one reviewable layer while keeping every existing test file untouched except where the intent names it.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `python -m vdlc animatic films/<film> [--force]` writes `book/<slug>-animatic.mp4` from the panels, `book/shots.json` and the narration, using the approved frame fallback, zoom/pan expression, SRT timing, segment and concat behavior; missing shots exits 2, missing ffmpeg reports `fail animatic "ffmpeg not found"` and exits 1, and success reports `ok animatic "<file>, <n> shots, <t> s"`. | 1–13 | 1–2 |
| Workflow job `animatic`, displayed as `7 · Silent animatic`, needs resolve and qc, runs only when qc succeeded, installs ffmpeg, runs `shots` then `animatic --force`, uploads the `animatic` artifact and commits with `STAGE: animatic`. | 14–16 | 3 |
| Workflow job `pull-request` becomes `8 · ✋ Open the pull request`, needs resolve, qc and animatic, and its body says `Silent animatic: the animatic artifact of run <id>.` when the animatic job succeeded. | 17–20 | 3 |
| README adds the silent animatic stage under `## What it does` and an animatic bullet under Outputs. | 21 | 4 |
| `tests/test_animatic.py` covers commands, zoom, SRT and, when ffmpeg is available, one real render checking 960×720 and total length; workflow tests are updated. | 22–23 | 1–3 |
| The existing tests still pass. | 24 | 1–4 |

## Phase 1: Pure animatic helpers

<!-- phase: 1 -->
<!-- targets: vdlc/animatic.py, tests/test_animatic.py -->
<!-- frozen: tests/test_book.py, tests/test_shots.py, tests/test_workflow.py, tests/test_readme.py, vdlc/book.py, vdlc/shots.py, vdlc/__main__.py -->

**Goal:** A reviewer can run the new animatic tests and see exact frame fallback, zoompan expressions, SRT output and ffmpeg argument lists without starting ffmpeg.

**Changes:**
- `vdlc/animatic.py`: create the module with:
  - `FPS = 24`, `WIDTH = 960`, `HEIGHT = 720`, `WHITE_FRAME = "color=c=white:s=960x720"`.
  - `def _timestamp(seconds: float) -> str:` returning `HH:MM:SS,mmm` with hours/minutes/seconds zero-padded and milliseconds rounded from `int(round(seconds * 1000))`.
  - `def _frame_for_panel(film_path: str | Path, panel: str) -> str | Path:` building `book = Path(film_path) / "book" / "pictures"`. First return `book / f"{panel}.svg"` if it exists and `vdlc.book._load_illustration(candidate)` is not `None`; then return `book / f"{panel}.png"` under the same test; then return `book / f"{panel}.jpg"` if it exists; otherwise return `WHITE_FRAME`.
  - `def zoom_expr(move: str, n: int) -> tuple[str, str, str]:` returning exactly:
    - hold or unknown: `("1", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)")`
    - `"zoom-in"`: `("min(1+0.15*on/n,1.15)", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)")`
    - `"zoom-out"`: `("max(1.15-0.15*on/n,1)", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)")`
    - `"pan"`: `("1.15", "(iw-iw/zoom)*on/n", "ih/2-(ih/zoom/2)")`
  - `def srt(shots: list[dict], script: dict) -> str:` build `{panel["id"]: panel.get("narration", "") for scene in script.get("scenes", []) for panel in scene.get("panels", [])}`. Emit one cue per shot in order, numbering from 1, using cumulative `float(shot["seconds"])`, text `narration.get(shot["panel"], "")`, and return cues joined by `"\n\n"` plus one trailing `"\n"`.
  - `def segment_command(frame: str | Path, zoom: tuple[str, str, str], frames: int, output: str | Path) -> list[str]:` returning `["ffmpeg", "-y", "-i", str(frame), "-vf", filter_text, "-frames:v", str(frames), "-c:v", "libx264", str(output)]` for file frames. When `str(frame)` starts with `"color="`, use `["ffmpeg", "-y", "-f", "lavfi", "-i", str(frame), ...]` instead. `filter_text` is exactly `f"scale=1920:1440:force_original_aspect_ratio=decrease,pad=1920:1440:(ow-iw)/2:(oh-ih)/2:color=white,zoompan={z}:{x}:{y}:d={frames}:s=960x720:fps=24,format=yuv420p"`.
  - `def concat_command(list_file: str | Path, subtitles: str | Path, output: str | Path) -> list[str]:` returning `["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file), "-vf", f"subtitles={subtitles}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]`.
- `tests/test_animatic.py`: create the test module using the existing `vault` fixture. Build `film = vault / "films/001-walter-dad"` and `pictures = film / "book/pictures"`. For the illustration case write a valid SVG such as `<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><rect width="10" height="10" fill="red"/></svg>` to `pictures / "p1.svg"`. For the JPEG fallback case write `b"jpeg"` to `pictures / "p2.jpg"`. No threads, servers or external processes are started.

**Definition of done:**
- [ ] `tests/test_animatic.py`, test `test_frame_fallback_prefers_illustration_then_jpeg_then_white`: asserts a readable `book/pictures/p1.svg` is returned, a `book/pictures/p2.jpg` is returned when no readable illustration exists, and `WHITE_FRAME` is returned when neither file exists.
- [ ] `tests/test_animatic.py`, test `test_zoom_expressions`: asserts the exact three strings from `zoom_expr("hold", 48)`, `zoom_expr("zoom-in", 100)`, `zoom_expr("zoom-out", 100)` and `zoom_expr("pan", 100)`, including `on/n` and the pan x expression.
- [ ] `tests/test_animatic.py`, test `test_srt_times_narration_to_shots`: uses two shots of `1.5` and `2.0` seconds and script panels `p1`/`p2` with narration `First.`/`Second.`; asserts the exact text `1\n00:00:00,000 --> 00:00:01,500\nFirst.\n\n2\n00:00:01,500 --> 00:00:03,500\nSecond.\n`.
- [ ] `tests/test_animatic.py`, test `test_segment_command`: asserts the fixed ffmpeg prefix, `-vf` filter containing `zoompan=z:x:y:d=48:s=960x720:fps=24`, `-frames:v 48`, `-c:v libx264` and the segment path.
- [ ] `tests/test_animatic.py`, test `test_segment_command_uses_lavfi_for_white_frame`: asserts a white frame adds `-f lavfi` before `-i color=c=white:s=960x720`.
- [ ] `tests/test_animatic.py`, test `test_concat_command`: asserts the exact concat list `ffmpeg -y -f concat -safe 0 -i ... -vf subtitles=... -c:v libx264 -pix_fmt yuv420p -movflags +faststart ...`.

**Verify:**
```bash
python -m pytest tests/test_animatic.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Render and CLI

<!-- phase: 2 -->
<!-- targets: vdlc/animatic.py, vdlc/__main__.py, tests/test_animatic.py -->
<!-- frozen: tests/test_main.py, tests/test_book.py, tests/test_shots.py, tests/test_workflow.py, tests/test_readme.py -->

**Goal:** A reviewer can run the animatic tests and see missing shots map to exit 2, missing ffmpeg map to the required fail row and exit 1, and a successful run write the final MP4 from a temporary folder.

**Changes:**
- `vdlc/animatic.py`: add the remaining imports and `def animatic_film(film_path: str | Path, force: bool = False, run=subprocess.run) -> tuple[Report, bool]:`
  - `film = Path(film_path)`; `shots_path = film / "book" / "shots.json"`; if missing, `raise FileNotFoundError(str(shots_path))`.
  - Parse JSON with `json.loads(shots_path.read_text(encoding="utf-8"))`; read `shots = data["shots"]` and `total = float(data.get("seconds", sum(float(s["seconds"]) for s in shots)))`.
  - If `shutil.which("ffmpeg") is None`, return a `Report` containing the row created exactly as `report.add("fail", "animatic", "ffmpeg not found")`, and `False`. Use the same `Report` construction/append API already used by `vdlc/shots.py`; do not invent a new report class.
  - Load `film` with `vdlc.vault.load_film`, read the title with `vdlc.script.extract_title_logline(film.canvas or {})`, fall back to `film.name` on `vdlc.script.ScriptValidationError`, and compute `slug = vdlc.book.book_slug(title, film.name)`. `output = film / "book" / f"{slug}-animatic.mp4"`.
  - If `output.exists()` and `not force`, return `ok animatic "<relative-file>, <n> shots, <t> s"` with `<n> = len(shots)`, `<t> = f"{total:g}"`, and the file path relative to `Path.cwd()` when possible. Check ffmpeg first, so missing ffmpeg still fails.
  - Otherwise create `with tempfile.TemporaryDirectory(prefix="animatic-") as tmp:`; write `seg-000.mp4`, ... for each shot using `frames = max(1, int(round(float(shot["seconds"]) * FPS)))`, `zoom_expr(shot.get("move", "hold"), frames)` and `segment_command(_frame_for_panel(film, shot["panel"]), zoom, frames, seg_name)`, calling `run(cmd, cwd=work, check=True)` with `seg_name` relative to `work`.
  - Write `list.txt` with one line per segment, exactly `file 'seg-000.mp4'\n`. Read `book/script.json` with `vdlc.book._read_script` when present, else `{}`; write `subs.srt` with `srt(shots, script)`.
  - Call `run(concat_command("list.txt", "subs.srt", "animatic.mp4"), cwd=work, check=True)`, create `output.parent.mkdir(parents=True, exist_ok=True)`, and `shutil.move(work / "animatic.mp4", output)`.
  - Return `report.add("ok", "animatic", f"{display}, {len(shots)} shots, {total:g} s")`, `True`.
- `vdlc/__main__.py`: import `animatic_film` from `vdlc.animatic`; in `build_parser()` add subcommand `animatic` with positional `film` and `--force` (`action="store_true"`); in `main()` add the branch that catches `FileNotFoundError` and returns `2`, otherwise calls `animatic_film(args.film, force=args.force)`, renders the report with the same helper the `shots` branch uses, and returns `0` or `1`.
- `tests/test_animatic.py`: add a small `_write_shots(film, shots, seconds=None)` helper writing `book/shots.json`, and a `_write_script(film)` helper writing `book/script.json` with `{"scenes": [{"panels": [{"id": "p1", "narration": "First."}, {"id": "p2", "narration": "Second."}]}]}`. Use `monkeypatch.setattr("vdlc.animatic.shutil.which", lambda name: "/usr/bin/ffmpeg")` for success tests and `lambda name: None` for missing ffmpeg. For fake `run`, record `cmd` and `kwargs`, and when `cmd[-1] == "animatic.mp4"` write `Path(kwargs["cwd"]) / "animatic.mp4"` with `b"mp4"` so the move succeeds.

**Definition of done:**
- [ ] `tests/test_animatic.py`, test `test_animatic_missing_shots_raises`: removes `book/shots.json` and asserts `pytest.raises(FileNotFoundError)` from `animatic_film(film)`; also asserts no `book/*-animatic.mp4` was created.
- [ ] `tests/test_animatic.py`, test `test_animatic_missing_ffmpeg_reports_fail`: writes a shot plan, monkeypatches `shutil.which` to `None`, asserts the returned report has a row with status `fail`, item `animatic`, detail `ffmpeg not found`, and the boolean is `False`.
- [ ] `tests/test_animatic.py`, test `test_animatic_fake_run_writes_final_file`: writes a shot plan and script, uses a fake `run`, asserts `book/<slug>-animatic.mp4` exists and the fake saw one `-f lavfi -i color=c=white:s=960x720` segment command when no pictures exist, a concat command with `subs.srt` and `list.txt`, and the success row text ends with `2 shots, 2 s`.
- [ ] `tests/test_animatic.py`, test `test_main_animatic_force_calls_animatic_film`: monkeypatches `vdlc.__main__.animatic_film` with a fake that records `force`, returns `(Report(), True)` using the existing report constructor, calls `vdlc.__main__.main(["animatic", str(film), "--force"])`, asserts exit `0` and `force is True`.
- [ ] `tests/test_animatic.py`, test `test_main_animatic_missing_shots_exits_two`: removes shots and asserts `vdlc.__main__.main(["animatic", str(film)]) == 2`.
- [ ] `tests/test_animatic.py`, test `test_main_animatic_missing_ffmpeg_exits_one`: writes shots and monkeypatches `vdlc.animatic.shutil.which` to `None`; asserts exit `1` and captured stdout contains `fail animatic "ffmpeg not found"`.
- [ ] `tests/test_animatic.py`, test `test_real_render_width_height_and_duration`, marked `pytest.mark.skipif(shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None, reason="ffmpeg not available")`: writes a two-shot white-frame plan totalling `2` seconds, calls `animatic_film(film)`, runs `ffprobe -v error -select_streams v:0 -show_entries stream=width,height -show_entries format=duration -of json <mp4>`, and asserts width `960`, height `720`, and `abs(float(format.duration) - 2.0) <= 0.1`.

**Verify:**
```bash
python -m pytest tests/test_animatic.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Workflow job and PR body

<!-- phase: 3 -->
<!-- targets: .github/workflows/vdlc-github-book.yml, tests/test_workflow.py -->
<!-- frozen: tests/test_animatic.py, tests/test_readme.py, vdlc/animatic.py, vdlc/__main__.py -->

**Goal:** A reviewer can load the workflow file in tests and see `7 · Silent animatic` after qc, then `8 · ✋ Open the pull request` after animatic with the conditional body sentence.

**Changes:**
- `.github/workflows/vdlc-github-book.yml`: add job id `animatic` with `name: 7 · Silent animatic`, `needs: [resolve, qc]`, `if: needs.qc.result == 'success'`, the existing runner/Python/engine checkout/pip install/commit patterns used by the other stage jobs, and steps: `sudo apt-get update && sudo apt-get install -y ffmpeg`; `python -m vdlc shots "films/${{ needs.resolve.outputs.film }}"` with `PYTHONPATH: ${{ github.workspace }}/.vdlc-engine`; `python -m vdlc animatic "films/${{ needs.resolve.outputs.film }}" --force` with the same `PYTHONPATH`; `actions/upload-artifact@v4` with `name: animatic` and `path: films/${{ needs.resolve.outputs.film }}/book/*-animatic.mp4`; commit step env `STAGE: animatic`. Copy engine checkout and commit step bodies from the existing `qc`/`book` jobs rather than inventing token or git names.
- `.github/workflows/vdlc-github-book.yml`: change `pull-request` to `name: 8 · ✋ Open the pull request`, `needs: [resolve, qc, animatic]`, keep its existing `if` expression. In the body-building shell before publishing the PR, append exactly `Silent animatic: the animatic artifact of run ${{ github.run_id }}.` only inside `if [ "${{ needs.animatic.result }}" = "success" ]; then ... fi`.
- `tests/test_workflow.py`: update `EXPECTED_NAMES` to include `7 · Silent animatic` and `8 · ✋ Open the pull request` in job order; update pull-request needs/name tests; add tests using `load_workflow()`, `_job("animatic")`, `_job("pull-request")`, `step_by_id`, `_runs` and `_simulate`.

**Definition of done:**
- [ ] `tests/test_workflow.py`, test `test_animatic_job_definition`: asserts display name `7 · Silent animatic`, needs contain `resolve` and `qc`, `if` is `needs.qc.result == 'success'`, the runs include `sudo apt-get install -y ffmpeg`, `python -m vdlc shots`, `python -m vdlc animatic ... --force`, an upload step with artifact name `animatic`, and a commit step with env `STAGE: animatic`.
- [ ] `tests/test_workflow.py`, test `test_pull_request_follows_animatic_and_mentions_artifact`: asserts display name `8 · ✋ Open the pull request`, needs contain `resolve`, `qc`, `animatic`, and the `Open pull request` run contains `Silent animatic: the animatic artifact of run` guarded by `needs.animatic.result`.
- [ ] `tests/test_workflow.py`, test `test_failed_qc_skips_animatic`: `_simulate("animatic", failing="qc")` reports `animatic` as skipped.
- [ ] `tests/test_workflow.py`, test `test_failed_animatic_does_not_skip_pull_request`: `_simulate("pull-request", failing="animatic")` reports `pull-request` not skipped and its body source omits or conditionally omits the animatic sentence.

**Verify:**
```bash
python -m pytest tests/test_workflow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: README stage and output bullet

<!-- phase: 4 -->
<!-- targets: README.md, tests/test_readme.py -->
<!-- frozen: tests/test_animatic.py, tests/test_workflow.py, .github/workflows/vdlc-github-book.yml, vdlc/animatic.py, vdlc/__main__.py -->

**Goal:** A reviewer reading `## What it does` sees the silent animatic stage, and Outputs names the animatic MP4 as a run artifact.

**Changes:**
- `README.md`: inside existing `## What it does`, add one bullet after quality control and before the pull-request sentence:
  `- **7 · Silent animatic**: installs ffmpeg, runs `python -m vdlc shots` and `python -m vdlc animatic ... --force`, renders `book/<slug>-animatic.mp4`, and uploads it as the `animatic` run artifact.`
  Change the final job wording from `7 · ✋ Open the pull request` to `8 · ✋ Open the pull request`.
- `README.md`: add one Outputs bullet:
  `- **Animatic**: `book/<slug>-animatic.mp4` is uploaded as the `animatic` run artifact and is never committed (`.gitignore` keeps `*.mp4`).`
  Do not add a new `##` heading.
- `tests/test_readme.py`: update `test_stage_display_names` for `7 · Silent animatic` and `8 · ✋ Open the pull request`; update `test_outputs_lists_committed_and_excluded` if it enumerates bullets; add `test_outputs_lists_animatic` asserting the Outputs section contains `animatic`; add/assert the key phrase `silent animatic` in `_section("## What it does").lower()`.

**Definition of done:**
- [ ] `tests/test_readme.py`, test `test_what_it_does_names_silent_animatic`: `_section("## What it does").lower()` contains `silent animatic`.
- [ ] `tests/test_readme.py`, test `test_outputs_lists_animatic`: `_section("## Outputs").lower()` contains `animatic` and `run artifact`.
- [ ] `tests/test_readme.py`, updated `test_stage_display_names`: contains `7 · Silent animatic` and `8 · ✋ Open the pull request`.

**Verify:**
```bash
python -m pytest tests/test_readme.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The illustration path convention (`book/pictures/<panel>.svg`, then `.png`, then `.jpg`) is the one compatibility risk; phase 1’s fallback test and phase 2’s real white-frame render catch a wrong frame input.
- Subtitle and concat path escaping can break real ffmpeg; phase 2 uses relative `list.txt` and `subs.srt` inside the temporary folder, and the real render test catches filter failures.
- Workflow `if` and needs interactions are easy to regress; phase 3’s `_simulate` tests catch qc-skip and failed-animatic behaviour.
- README stage numbering can drift from workflow display names; phase 4 updates the readme test that enumerates display names.

## Open questions
None.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/022-vdlc-loop-piece-5-silent-animatic/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/022-vdlc-loop-piece-5-silent-animatic`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

