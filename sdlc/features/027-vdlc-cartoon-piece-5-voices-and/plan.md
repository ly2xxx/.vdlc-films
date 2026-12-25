<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-5@cb45be8 -->
## Approach
Add the plain-Python timeline first, then the voices module with a fake/hum `speak` protocol, then the deterministic sound module and mixer, and finally wire the `voices` and `sound` commands plus the pinned optional dependency file and GitHub prepare/test workflow. Each phase leaves existing tests untouched and proves itself with new cartoon tests that use `tmp_path`, stdlib WAV reading, and monkeypatched/fake model adapters, so no network, secrets, browser, or voice model is needed in the normal suite.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `python -m vdlc_cartoon voices films/<film> [--out DIR]` chooses each speaker’s `voice`, `pace` and `change` with `cast.json` first, otherwise narrator `bm_george` at 0.92, a woman’s or man’s voice by card prompt, a prop’s `small`, an unseen person’s `muffled`, and all different; it loads Kokoro once and writes `cartoon-work/<film>/voices.json` plus `voice/<line>.wav`, with every approved script line spoken in order, its `seconds` and timed `parts`, and nothing clipped. | 1–10 | 2, 4 |
| `python -m vdlc_cartoon sound films/<film>` writes `cartoon-work/<film>/sound.wav` and `timeline.json` with `{title, end, seconds, frames, panels, lines, sounds}`, 24 FPS, a 2.4 s title, 0.7 s before the first line, 0.9 s between pictures and a 3 s end card; `timeline.py` supplies `work_folder`, `FPS`, `moment`, `timeline` and `silent`, and the mix uses `film.loud` with each line’s `first` frame and `mouth`. | 11–18 | 1, 3, 4 |
| `sound.py` has the nine piece-4 sounds made from noise and tones, plus quiet music that is darker where the words are; each sound is short, quiet and the same every time. | 19–21 | 3 |
| `requirements-cartoon.txt` lists `-r requirements.txt` and pins numpy, scipy, soundfile, kokoro-onnx and playwright exactly; `.github/actions/cartoon-prepare/action.yml` prepares Python 3.12, those packages, the shows engine at its named commit, `PYTHONPATH` and, with `tools: true`, ffmpeg; `cartoon-tests.yml` runs `python -m pytest -q tests/cartoon` on pull requests and on `main` and `feature/**`. | 22–24 | 4 |
| `test_timeline.py` runs in the usual suite; `test_voices.py` skips without the packages and hums instead of speaking, checking different voices, `cast.json` first, every sentence kept, order, gaps, nothing clipped, and each sound short, quiet and the same every time. | 25–26 | 1, 2, 3 |
| The existing tests still pass. | 27 | 4 |

## Phase 1: Timeline placement
<!-- phase: 1 -->
<!-- targets: vdlc_cartoon/timeline.py, tests/cartoon/test_timeline.py -->
<!-- frozen: tests/cartoon/test_acting.py, tests/cartoon/test_book.py, tests/cartoon/test_cast.py, tests/cartoon/test_figures.py, tests/cartoon/test_imports.py, tests/cartoon/test_lines.py -->

**Goal:** A reviewer can call `timeline(script, recorded, acting)` and see 24 FPS panel/line/sound placement, including `silent(script)`, without any audio packages.

**Changes:**
- `vdlc_cartoon/timeline.py` (new): plain Python only.
  - `FPS = 24`, `TITLE_SECONDS = 2.4`, `FIRST_LINE_GAP = 0.7`, `PICTURE_GAP = 0.9`, `END_CARD_SECONDS = 3.0`.
  - `def work_folder(film_path: str | Path, out: str | Path | None) -> Path`: return `Path(out)` when `out is not None`; otherwise return `Path("cartoon-work") / Path(film_path).name`.
  - `def moment(line: Mapping[str, Any], at: str) -> float`: for `"start"` return `float(line.get("start", 0.0))`; for `"end"` return `float(line.get("end", line.get("start", 0.0)))`; otherwise find `at` with `re.search(rf"(?<!\w){re.escape(at)}(?!\w)", part["text"], re.IGNORECASE)` in each relative part in order, and return `line_start + part_start + (part_end - part_start) * match.start() / max(1, len(part_text))`; if absent return the line start.
  - `def silent(script: Mapping[str, Any]) -> dict[str, Any]`: return `{"voices": {}, "lines": {id: {"seconds": seconds, "parts": [{"text": text, "start": 0.0, "end": seconds}]}}}` for every script line, with `seconds = round(max(1.0, len(text) / 12.0), 3)`.
  - `def timeline(script: Mapping[str, Any], recorded: Mapping[str, Any], acting: Mapping[str, Any]) -> dict[str, Any]`:
    - group script lines by first-seen `panel`;
    - first panel `start = 0.0`, first line `start = TITLE_SECONDS + FIRST_LINE_GAP` (`3.1`), later panel `start = previous_panel_end + PICTURE_GAP` (`0.9`), later panel first line `start = panel_start`;
    - line duration from `recorded["lines"][id]["seconds"]`, falling back to `silent(script)` entry, then `0.0`; line `end = start + seconds`; copy line dict and add `start`, `end`, `parts` (parts stay relative to the line);
    - panel `end` is the last line end for that panel; `end = last_panel_end + 3.0`, or `TITLE_SECONDS + 3.0` when there are no panels;
    - return exactly `{"title": {"text": str(script.get("title", "")), "start": 0.0, "end": 2.4}, "end": round(end, 3), "seconds": round(end, 3), "frames": int(round(end * FPS)), "panels": [{"id", "start", "end"}], "lines": timed lines, "sounds": sorted [{"at", "sound"}]}`;
    - `sounds` comes only from acting cues where `who == "room"`, `do == "sound"`, `to in vdlc_cartoon.acting.SOUNDS`, and the cue’s line exists; `at = round(moment(timed_line, cue.get("at") or "start"), 3)`, sorted by `(at, sound)`.
- `tests/cartoon/test_timeline.py` (new): pure-Python tests against the shapes above.

**Definition of done:**
- [ ] `tests/cartoon/test_timeline.py`, test `test_work_folder_default_and_out`: `work_folder(Path("films/001-walter-dad"), None) == Path("cartoon-work/001-walter-dad")`; `work_folder(Path("films/001-walter-dad"), tmp_path) == tmp_path`.
- [ ] `tests/cartoon/test_timeline.py`, test `test_moment_start_end_and_word`: build a timed line with `start=3.1`, `end=5.1`, parts `[{"text":"Hello ","start":0.0,"end":0.8},{"text":"world","start":0.8,"end":2.0}]`; assert `moment(line, "start") == pytest.approx(3.1)`, `moment(line, "end") == pytest.approx(5.1)`, and `moment(line, "world") == pytest.approx(3.9)`.
- [ ] `tests/cartoon/test_timeline.py`, test `test_timeline_places_title_lines_panels_and_sounds`: two panels and three lines; assert title is `{"text":"T","start":0.0,"end":2.4}`, first line starts `3.1`, second line in first panel starts `5.1`, third panel starts `6.1 + 0.9 == 7.0`, final `end == 10.5`, `frames == 252`, panel entries `[{"id","start","end"}]`, and `sounds == [{"at":3.9,"sound":"door"},{"at":7.5,"sound":"birds"}]` in that order.
- [ ] `tests/cartoon/test_timeline.py`, test `test_silent_shape_and_empty_lines`: `silent` returns exactly `{voices, lines}`; every line entry has `seconds` and one part whose `text` is the script text, `start == 0.0`, `end == seconds`; a script with `lines == []` builds a timeline with `panels == []`, `lines == []`, `sounds == []`, `end == 5.4`, `frames == 130`.

**Verify:**
```bash
python -m pytest tests/cartoon/test_timeline.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Voice choice and recording
<!-- phase: 2 -->
<!-- targets: vdlc_cartoon/voices.py, tests/cartoon/test_voices.py -->
<!-- frozen: tests/cartoon/test_timeline.py, tests/cartoon/test_acting.py, tests/cartoon/test_book.py, tests/cartoon/test_cast.py -->

**Goal:** A reviewer can call `choose`, `record` and `voices_film` with a hum `speak` and get deterministic voice choices plus WAV files and a `voices.json` shape, without loading Kokoro in the normal suite.

**Changes:**
- `vdlc_cartoon/voices.py` (new):
  - Constants: `RATE = 24000`, `NARRATOR = "bm_george"`, `WOMAN = "af_heart"`, `MAN = "am_michael"`, `CHANGE_VALUES = ("", "small", "deep", "muffled")`, `VOICE_POOL = ("bm_george", "af_heart", "am_michael", "af_bella", "am_fenrir", "bf_emma", "bm_fable", "af_nicole", "am_puck", "bf_isabella")`.
  - `class VoicesError(CartoonInputError): pass`.
  - `Speak = Callable[[str, str, float, str], tuple[Sequence[float], list[dict[str, Any]]]]`.
  - `def choose(script: dict[str, Any], cast: dict[str, Any], root: str | Path) -> dict[str, dict[str, Any]]`: collect speaker names from `script["lines"]` by splitting each `who` on `"+"` and preserving first-seen order; for each name, start from fallback, then overwrite only present `cast["voices"][name]` fields `voice`, `pace`, `change`; fallback rules: narrator `bm_george` / `0.92` / `""`; prop (name in any `cast["panels"][panel]["props"]` or startswith `"prop-"`) gets `change="small"`; unseen person (`name not in cast["people"]` and not narrator/prop) gets `change="muffled"`; card person gets `WOMAN` when the card text matches `r"\b(woman|female|girl|she|her|mother|sister|wife|queen|lady|daughter)\b"` case-insensitively, else `MAN`; default `pace=1.0`, `change=""`; validate every `change in CHANGE_VALUES`; enforce distinct `voice` values in order by keeping the first and replacing later duplicates with the first unused `VOICE_POOL` entry, raising `VoicesError("not enough distinct voices")` if none remains.
  - `def speakers(voices: Mapping[str, Mapping[str, Any]]) -> Speak`: import `from vdlc_shows import sfx` and `from vdlc_shows import voice as show_voice`; call `model = show_voice.model()` exactly once; return a `speak(text, voice, pace, change)` closure that calls `result = show_voice.narrator(voice, text, model)`; if `result` is a 2-tuple use `samples, parts = result`, otherwise call `show_voice.say({"text": text, "voice": voice, "pace": pace, "change": change}, result)` and use its `(samples, parts)`; never call `voice.record` or `film.mix`.
  - `def record(script: dict[str, Any], voices: Mapping[str, Mapping[str, Any]], speak: Speak, folder: str | Path) -> dict[str, dict[str, Any]]`: create `folder / "voice"`; iterate `script["lines"]` in order; choose `voices.get(line["who"])` or `voices.get(line["who"].split("+")[0])`; call `speak(line["text"], choice["voice"], float(choice["pace"]), str(choice["change"]))`; normalize `parts` to a list of dicts; if empty create one part `{"text": line["text"], "start": 0.0, "end": round(len(samples)/RATE, 3)}`; set `seconds = float(parts[-1]["end"])`; pad samples with `0.0` to `int(round(seconds * RATE))`; write `folder / "voice" / f"{line['id']}.wav"` as mono 16-bit PCM at `RATE` using stdlib `wave` and `array("h")`, clamping each sample to `[-32767, 32767]`; return `{id: {"seconds": round(seconds, 3), "parts": parts}}`.
  - `def voices_film(film_path: str | Path, out: str | Path | None = None, root: str | Path | None = None, speak: Speak | None = None) -> tuple[Report, bool]`: read script with `vdlc_cartoon.lines.read_script(film_path)`; read `Path(film_path) / "cartoon" / "cast.json"` with UTF-8 JSON, raising `CartoonInputError("can't read ...")` on `OSError`/`JSONDecodeError`; default `root = Path(film_path).resolve().parents[1]`; `choices = choose(script, cast, root)`; `folder = work_folder(film_path, out)`; if `speak is None` use `speak = speakers(choices)`; `lines = record(script, choices, speak, folder)`; write `folder / "voices.json"` with `json.dumps({"voices": choices, "lines": lines}, ensure_ascii=False, indent=2) + "\n"`; return `(Report("VDLC cartoon") with one `add("ok", "voices", ...)` item, True)`.
- `tests/cartoon/test_voices.py` (new): module contains pure tests and a fake-module test for `speakers`; it does not require Kokoro or numpy.

**Definition of done:**
- [ ] `tests/cartoon/test_voices.py`, test `test_choose_cast_first_fallbacks_and_distinct`: temp root with `cards/characters/sister.md` containing `a woman` and `cards/characters/dad.md` containing `a man`; script lines for `narrator`, `Sister`, `Dad`, `prop-1`, `extra`; cast has `Dad.voice == "am_fenrir"`, `Dad.pace == 0.8`, `Dad.change == "deep"`; assert Dad keeps those, narrator is `bm_george`/`0.92`/`""`, Sister is `af_heart`, prop-1 has `change == "small"`, extra has `change == "muffled"`, and all `voice` values are distinct.
- [ ] `tests/cartoon/test_voices.py`, test `test_record_calls_speak_in_order_and_writes_unclipped_wav`: script has two lines; fake `hum(text, voice, pace, change)` records calls and returns `[0.2] * 2400` plus one part `{"text": text, "start": 0.0, "end": 0.1}`; assert call order equals script order, both `voice/<id>.wav` exist, `wave` reads `nchannels == 1`, `framerate == 24000`, `sampwidth == 2`, and every sample is strictly between `-32768` and `32768`.
- [ ] `tests/cartoon/test_voices.py`, test `test_voices_film_writes_voices_json_shape`: create `film/cartoon/script.json` and `film/cartoon/cast.json`; call `voices_film(film, out=tmp_path / "out", root=tmp_path, speak=hum)`; assert `out/voices.json` exists, top-level keys are exactly `{"voices", "lines"}`, `set(lines) == set(script ids)`, each entry has exactly `seconds` and `parts`, each part has `text`, `start`, `end`, first part starts `0.0`, last part ends `seconds`, and report is `(report, True)`.
- [ ] `tests/cartoon/test_voices.py`, test `test_missing_cast_is_cartoon_input_error`: `pytest.raises(CartoonInputError)` when `voices_film` has a script but no `cast.json`; no `voices.json` is written.
- [ ] `tests/cartoon/test_voices.py`, test `test_speakers_loads_model_once_and_reuses_it`: monkeypatch `sys.modules["vdlc_shows"]`, `sys.modules["vdlc_shows.voice"]` and `sys.modules["vdlc_shows.sfx"]` with `ModuleType` objects; fake `model()` increments a counter and returns a sentinel object; fake `narrator(name, text, model)` records the sentinel and returns `([0.1] * 2400, [{"text": text, "start": 0.0, "end": 0.1}])`; call the returned `speak` twice and assert `model()` was called once and both `narrator` calls received the same sentinel model.

**Verify:**
```bash
python -m pytest tests/cartoon/test_voices.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Deterministic sound and mix
<!-- phase: 3 -->
<!-- targets: vdlc_cartoon/sound.py, tests/cartoon/test_voices.py -->
<!-- frozen: tests/cartoon/test_timeline.py, tests/cartoon/test_acting.py, tests/cartoon/test_book.py, tests/cartoon/test_cast.py -->

**Goal:** A reviewer can call the nine sound generators, the quiet music helper and `mix`, then run `sound_film` on a film with no recorded voices and get `sound.wav` plus `timeline.json`.

**Changes:**
- `vdlc_cartoon/sound.py` (new):
  - Constants: `RATE = 24000`; `SOUNDS = ("footsteps", "door", "clunk", "slither", "whoosh", "splash", "engine", "birds", "traffic")`; `class SoundError(CartoonInputError): pass`.
  - One deterministic generator per sound, exact signatures: `def footsteps(seconds: float = 0.6, seed: int = 1) -> list[float]`, `def door(seconds: float = 0.5, seed: int = 2) -> list[float]`, `def clunk(seconds: float = 0.4, seed: int = 3) -> list[float]`, `def slither(seconds: float = 0.7, seed: int = 4) -> list[float]`, `def whoosh(seconds: float = 0.5, seed: int = 5) -> list[float]`, `def splash(seconds: float = 0.6, seed: int = 6) -> list[float]`, `def engine(seconds: float = 0.8, seed: int = 7) -> list[float]`, `def birds(seconds: float = 0.6, seed: int = 8) -> list[float]`, `def traffic(seconds: float = 0.8, seed: int = 9) -> list[float]`. Each returns `int(seconds * RATE)` floats in `[-0.25, 0.25]`, built from `math.sin` plus `random.Random(seed).uniform(-1, 1)` noise and a short attack/decay envelope; the same arguments must produce identical lists.
  - `def music(seconds: float, lines: Sequence[Mapping[str, Any]], seed: int = 99) -> list[float]`: deterministic quiet bed; for each sample time `t`, base amplitude `0.03` with `0.01` noise; when `t` is inside any `line["start"] <= t <= line["end"]`, multiply the sample by `0.25`; same inputs produce identical lists.
  - `def mix(plan: Mapping[str, Any], folder: str | Path) -> None`: read `end = float(plan["seconds"])`; create an output list of `int(round(end * RATE))` zeros; add `music(end, plan["lines"])`; for every timeline line, compute `first = int(round(float(line["start"]) * FPS))` using `vdlc_cartoon.timeline.FPS`, read `folder / "voice" / f"{line['id']}.wav"` with stdlib `wave`, compute `mouth = _openness(samples, frames)` where `frames = max(1, int(round((line["end"] - line["start"]) * FPS)))`, apply `gain = 0.85 + 0.15 * (sum(mouth) / len(mouth))`, and add at `start_sample = int(round(first / FPS * RATE))`; for every `plan["sounds"]` item, call `globals()[sound["sound"]]()` and add at `int(round(float(item["at"]) * RATE))` with gain `0.5`; apply `_loud(output)` before writing; write `folder / "sound.wav"` as mono 16-bit PCM at `RATE`.
  - `def _loud(samples: list[float]) -> list[float]`: try `from vdlc_shows import film as show_film`; if `show_film.loud` is callable return `list(show_film.loud(samples))`, if numeric multiply, else normalize the peak to `0.9`; on `ImportError` normalize the peak to `0.9`. Never clip above `1.0`.
  - `def _openness(samples: Sequence[float], frames: int) -> list[float]`: split samples into `frames` equal chunks, return each chunk’s RMS divided by the global max RMS, or zeros when silent.
  - `def sound_film(film_path: str | Path, out: str | Path | None = None) -> tuple[Report, bool]`: read `script = read_script(film_path)`; read `Path(film_path) / "cartoon" / "acting.json"` with UTF-8 JSON, raising `CartoonInputError` on missing/unreadable; `folder = work_folder(film_path, out)`; if `folder / "voices.json"` exists read it with UTF-8 JSON and raise `CartoonInputError` if unreadable, otherwise use `silent(script)`; `plan = timeline(script, recorded, acting)`; write `folder / "timeline.json"` with `json.dumps(plan, ensure_ascii=False, indent=2) + "\n"`; call `mix(plan, folder)`; return `(Report("VDLC cartoon") with one `add("ok", "sound", ...)` item, True)`.
- `tests/cartoon/test_voices.py`: extend with sound/mix/sound_film tests using stdlib `wave` and `tmp_path`.

**Definition of done:**
- [ ] `tests/cartoon/test_voices.py`, test `test_sounds_tuple_is_exact`: `sound.SOUNDS == ("footsteps", "door", "clunk", "slither", "whoosh", "splash", "engine", "birds", "traffic")`.
- [ ] `tests/cartoon/test_voices.py`, test `test_each_sound_is_short_quiet_and_identical`: for each name in `sound.SOUNDS`, call the generator twice with no arguments; assert the two lists are exactly equal, `len(samples) < RATE`, `max(abs(x) for x in samples) <= 0.25`, and RMS `< 0.10`.
- [ ] `tests/cartoon/test_voices.py`, test `test_music_is_darker_under_words`: `samples = sound.music(2.0, [{"start": 0.5, "end": 1.0}])`; compute RMS inside `[0.5, 1.0]` and outside; assert inside RMS is less than outside RMS.
- [ ] `tests/cartoon/test_voices.py`, test `test_mix_writes_mono_sound_wav`: create `tmp_path/voice/1.wav` with 12000 zero samples at 24000 Hz mono 16-bit; plan has `seconds=1.0`, one line `{"id":"1","start":0.0,"end":0.5,"parts":[{"text":"a","start":0.0,"end":0.5}]}`, and `sounds=[{"at":0.1,"sound":"door"}]`; call `sound.mix(plan, tmp_path)`; assert `tmp_path/sound.wav` exists, `wave` reads mono 16-bit at 24000 Hz, and frame count is `24000`.
- [ ] `tests/cartoon/test_voices.py`, test `test_sound_film_writes_timeline_and_sound_without_voices`: create `film/cartoon/script.json` with one line and `film/cartoon/acting.json` with `{"panels": {}}`; call `sound_film(film, out=tmp_path / "out")`; assert `out/timeline.json` exists with top-level keys exactly `{"title","end","seconds","frames","panels","lines","sounds"}`, `out/sound.wav` exists, and no `voices.json` is required.
- [ ] `tests/cartoon/test_voices.py`, test `test_sound_missing_acting_is_input_error`: `pytest.raises(CartoonInputError)` when `sound_film` has a script but no `acting.json`; no `timeline.json` is written.

**Verify:**
```bash
python -m pytest tests/cartoon/test_voices.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Commands, pinned dependencies and CI
<!-- phase: 4 -->
<!-- targets: vdlc_cartoon/__main__.py, requirements-cartoon.txt, .github/actions/cartoon-prepare/action.yml, .github/workflows/cartoon-tests.yml, tests/cartoon/test_main.py -->
<!-- frozen: tests/cartoon/test_timeline.py, tests/cartoon/test_voices.py, tests/cartoon/test_acting.py, tests/cartoon/test_book.py, tests/cartoon/test_cast.py, tests/cartoon/test_figures.py, tests/cartoon/test_imports.py, tests/cartoon/test_lines.py -->

**Goal:** A reviewer can run the new `voices` and `sound` commands, see the exact optional dependency pins and GitHub files, and run a CLI test that proves `--out`, `0/1/2` exits, and the CI file contents.

**Changes:**
- `vdlc_cartoon/__main__.py`: keep existing `build_parser() -> argparse.ArgumentParser` and `main(argv: list[str] | None = None) -> int`; add imports `from pathlib import Path` and lazy imports inside dispatch.
  - In `build_parser`, add `voices = commands.add_parser("voices", help="Choose voices and record the lines.")`, `voices.add_argument("film")`, `voices.add_argument("--out", default=None, help="Write to this folder instead of cartoon-work/<film>.")`.
  - Add `sound = commands.add_parser("sound", help="Mix the soundtrack and timeline.")`, `sound.add_argument("film")`, `sound.add_argument("--out", default=None, help="Write to this folder instead of cartoon-work/<film>.")`.
  - In `main`, dispatch explicitly: `cast`, `acting`, `lines`, `voices` uses `from vdlc_cartoon.voices import voices_film` and `root = str(Path(args.film).parent.parent)`, calling `voices_film(args.film, out=args.out, root=root, speak=None)`; `sound` uses `from vdlc_cartoon.sound import sound_film` and calls `sound_film(args.film, out=args.out)`.
  - Keep the existing `except (BookInputError, CartoonInputError)` block, `Report("VDLC cartoon")`, `error.add("fail", "input", str(exc))`, `error.emit()`, and `return 2`; return `0 if clean else 1` after `report.emit()`.
- `requirements-cartoon.txt` (new): first line `-r requirements.txt`; then exact pins `numpy==2.1.3`, `scipy==1.14.1`, `soundfile==0.12.1`, `kokoro-onnx==0.4.9`, `playwright==1.49.0`.
- `.github/actions/cartoon-prepare/action.yml` (new): composite action named `Cartoon prepare`; input `tools` default `"false"`; steps: `actions/setup-python@v5` with `python-version: '3.12'`; `python -m pip install -r requirements-cartoon.txt`; `git clone https://github.com/ly2xxx/.vdlc-shows.git .vdlc-shows`; `git -C .vdlc-shows checkout 3d686ad05851062161a18881fdf57e769f030dbb`; append `PYTHONPATH=$GITHUB_WORKSPACE/.vdlc-shows${PYTHONPATH:+:$PYTHONPATH}` to `$GITHUB_ENV`; when `inputs.tools == 'true'` run `sudo apt-get update && sudo apt-get install -y ffmpeg`.
- `.github/workflows/cartoon-tests.yml` (new): trigger on `pull_request` and `push` to `branches: [main, 'feature/**']`; job `cartoon-tests` on `ubuntu-24.04`; steps `actions/checkout@v4`, `uses: ./.github/actions/cartoon-prepare` with `tools: true`, then `python -m pytest -q tests/cartoon`.
- `tests/cartoon/test_main.py` (new): parser, CLI, and file-content tests using `tmp_path`, `monkeypatch`, `capsys`, and stdlib file reads.

**Definition of done:**
- [ ] `tests/cartoon/test_main.py`, test `test_parser_has_voices_and_sound_with_out`: `build_parser().parse_args(["voices", "films/001", "--out", "x"])` yields `command == "voices"`, `film == "films/001"`, `out == "x"`; same for `sound`.
- [ ] `tests/cartoon/test_main.py`, test `test_voices_cli_writes_under_out_and_returns_zero`: create `film/cartoon/script.json` and `film/cartoon/cast.json`; monkeypatch `vdlc_cartoon.voices.speakers` to return a hum `speak(text, voice, pace, change)` producing `[0.2] * 2400` and one part; call `main(["voices", str(film), "--out", str(tmp_path / "out")])`; assert return `0`, `out/voices.json` exists, and `out/voice/<id>.wav` exists.
- [ ] `tests/cartoon/test_main.py`, test `test_missing_input_exits_two`: call `main(["sound", str(tmp_path / "missing-film")])`; assert return `2`, `capsys.readouterr().out` contains `fail` and `input`, and no `sound.wav` or `timeline.json` exists.
- [ ] `tests/cartoon/test_main.py`, test `test_requirements_cartoon_exact_pins`: read `requirements-cartoon.txt` from repo root; assert first non-empty line is `-r requirements.txt`; for each package in `numpy`, `scipy`, `soundfile`, `kokoro-onnx`, `playwright`, assert exactly one line matches `rf"^{re.escape(package)}==\S+$"`.
- [ ] `tests/cartoon/test_main.py`, test `test_cartoon_prepare_action_and_workflow_contents`: read `.github/actions/cartoon-prepare/action.yml`; assert it contains `python-version: '3.12'`, `requirements-cartoon.txt`, `3d686ad05851062161a18881fdf57e769f030dbb`, `PYTHONPATH`, `tools`, and `ffmpeg`; read `.github/workflows/cartoon-tests.yml`; assert it contains `python -m pytest -q tests/cartoon`, `pull_request`, `main`, and `feature/**`.

**Verify:**
```bash
python -m pytest tests/cartoon/test_main.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Timeline placement off by one gap: caught by Phase 1’s exact `3.1`, `7.0`, `10.5`, `252` assertions.
- Voice choices duplicate or ignore `cast.json`: caught by Phase 2’s `choose` distinctness and cast-first test.
- WAV output clipped or wrong rate: caught by Phase 2’s stdlib `wave` assertions and Phase 3’s `mix` frame-count test.
- Kokoro adapter shape differs from the assumed `narrator`/`say` return: caught by Phase 2’s fake-module test for the call protocol, and by `cartoon-tests.yml` when the real packages are installed.
- Sound generators non-deterministic or too loud/long: caught by Phase 3’s repeated-call, length and RMS checks.
- `sound` writes partial outputs on unreadable input: caught by Phase 3’s missing-acting test and Phase 4’s missing-input exit-2 test.
- CLI accidentally changes existing commands: caught by Phase 4’s parser/CLI tests and by the final whole-suite run.
- Exact dependency pins differ from the prototype: caught by Phase 4’s `==` shape test; only the pin text needs updating.

## Open questions
- The exact prototype pins are not named in the approved documents. Assumption: `numpy==2.1.3`, `scipy==1.14.1`, `soundfile==0.12.1`, `kokoro-onnx==0.4.9`, `playwright==1.49.0`; the Phase 4 test checks exact `==` presence, not a particular number.
- The exact Kokoro adapter return shape is not shown. Assumption: `voice.narrator(voice, text, model)` returns `(samples, parts)`, or a sound object that `voice.say({"text","voice","pace","change"}, result)` converts to `(samples, parts)`; only `speakers` needs adjusting if the real API differs.
- The exact woman/man Kokoro voice ids and card-prompt wording are not shown. Assumption: `af_heart`, `am_michael`, `bm_george`, and the word list in Phase 2.
- The `timeline.json` `title` sub-shape is not explicitly stated. Assumption: `{"text": str, "start": 0.0, "end": 2.4}` so the 2.4 s title is directly checkable.
- The nine sound generator names/signatures and music helper name are not stated. Assumption: one function named exactly each `SOUNDS` value, plus `music(seconds, lines, seed=99)`, as written in Phase 3.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/027-vdlc-cartoon-piece-5-voices-and/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/027-vdlc-cartoon-piece-5-voices-and`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

