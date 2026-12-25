# VDLC cartoon: a finished book becomes a film with voices

Asked for by Yang on Dec 25, 2026. A picture book ends in a silent animatic. This epic
turns the same book into a cartoon: a narrator, characters who talk and move, sounds and
captions, in English, 1280×720. Yang watched a two-version test of The Field Snail's last
scene and chose version B: the book's words plus a few added lines. Built in 9 pieces, in
order. Pieces 1, 7 (caller) and 8 touch other repositories.

```text
/cartoon run   read the book → write the added lines → plan the acting → ✋ pull request
the author     reads the lines; /line 3 new words · /line 3 drop · /lines a note
/film reply    record the voices → mix the sound → film → the video, linked on the pull request
```

## Approaches

- **Moving comic**: the animatic plus voices. Quick, but only the camera moves.
- **Acted cartoon (chosen)**: the book's own drawings, moved piece by piece. No paid calls
  for pictures or video, and the look stays the author's.
- **AI video** from the pictures: paid for each clip; faces drift between scenes.

The code lives here, beside the book it reads, as its own package. A third engine
repository would copy the vault, Ollama and blocklist code; `.vdlc-shows` knows nothing
of films. The shows' code is imported at a pinned commit, never copied.

## Rules for every piece

- **The picture book flow does not change**: nothing in `vdlc/`,
  `vdlc-github-book.yml`, `templates/vdlc-book.yml` or `requirements.txt` is edited.
  New code is the package `vdlc_cartoon/`; it may import `vdlc`, never the reverse.
- **The shows do not change**: Bounce Back and Safe Mode sound and look the same.
- **The book's words are kept**: narration and glosses are spoken word for word. Added
  lines are marked `"added": true` everywhere and can each be dropped.
- **A person approves the lines before anything is recorded or filmed**, and merges.
- **Deterministic checks decide**: an Ollama answer that breaks a rule gets one retry with
  the reasons, then the fallback: no added lines, or the default acting. A film is always
  possible.
- **Outputs** go to `films/<film>/cartoon/` on the branch `cartoon/<film>`. Sound and
  video are run artifacts, never committed. A film is never posted anywhere.
- **Shape**: one module per step with `<step>_film(film_path, …) -> tuple[Report, bool]`,
  a command in `vdlc_cartoon/__main__.py`, exit 0/1/2, model calls only through
  `vdlc.ollama.chat`, blocked terms through `vdlc.lint`.
- **Tests**: `tests/cartoon/test_<module>.py` (a package: `__init__.py` is there), no network, no keys, no voice model, no
  browser. Tests that need numpy or the shows engine run in `cartoon-tests.yml` (piece 5).
- **Never in scope**: Chinese voices, YouTube, paid pictures or video, Gemini.

## Facts the plan must not guess

Read from the code on Dec 25, 2026 (`main` at 419159f; studio and shows `main`).

- `book/script.json`: `film`, `title`, `logline`, `scenes[]` with `scene`, `title`,
  `layer`, `panels[]` with `id`, `narration`, `dialogue[]` (`speaker`, `line` in Chinese,
  `gloss` in English), `shot`, `characters`, `props`.
- A speaker is free text: "Dad", "Sister, possessed", "The creature (field-snail), beside
  her". `cards/characters/<card>.md` and `cards/props/<card>.md` have YAML front
  matter with `name`; `cards/kit/<card>.svg` is that card's drawing. `book.json` is not
  needed.
- `book/illustrations/<panel>.svg`: `viewBox="0 0 800 600"`, only rect, circle, ellipse,
  line, polyline, polygon, path and g.
- **The person template.** Most people are one `<g transform="translate(…) rotate(…)
  scale(…)">` whose head is `<circle cx="0" cy="-188" r="24">`; the shirt is the path that
  starts `M-30 -160`, eyes are circles at y −190, the mouth a path near y −175, an arm is
  two paths from `M±28 -152` and a hand circle. In the three books this finds 65 people in
  36 of 44 drawings. The other 8 are close-ups and landscapes: 001 2A-p3, 2B-p2; 002
  1-p4, 2-p3, 3-p2; 003 2-p2, 2-p3, 3-p3.
- Torsos may end at y −86 with no legs, so a raised camera can show a gap.
- `vdlc.book`: `_read_script`, `_illustration_target`, `book_slug`. `vdlc.lint`:
  `blocklist(root)`, `lint_prompt(text, terms)` raises `BlockedTerm`. `vdlc.report.Report`:
  `add(status, item, note)`, `emit()`.
- `vdlc_shows` (at `3d686ad`): `voice.model()` loads Kokoro once, `voice.narrator(name,
  words, model)` is one voice, `voice.say(line, speak)` gives the sound and its parts,
  `film.openness(sound, frames)` the mouth, `sfx.band/low/room/envelope/norm`; `aloud.sentences`, `aloud.speakable`; `film.render(stage,
  sound, frames, out)` needs only `stage.frame(seconds) -> RGB image`; `film.loud`,
  `film.loudness`; `sfx.RATE` 24000; `timing.FPS` 24. `voice.record` and `film.mix` are
  for one host and an audience: not used here.
- GitHub's Ubuntu 24.04 runner has Google Chrome. Playwright uses it with
  `channel="chrome"`. The test drew 2,248 frames in under a minute on 4 cores.

## Done

- Piece 1, in `.vdlc-shows` at `3d686ad05851062161a18881fdf57e769f030dbb`: the names in the
  Facts above. The hosts' voices are the same samples as before.
- Piece 2, in `vdlc_cartoon/`: `book.read_book`, `figures.figures` and `plain`,
  `cast.cast_film`, `read_cast`, `build` and `slug`, `CartoonInputError`, `DrawingError`,
  the command `cast`. Tests share `tests/cartoon/studio/`, copies of the three books and
  the cards; `vdlc.ollama` is imported through `vdlc.book`.
- Piece 3, `vdlc_cartoon/lines.py`: `script.json` = `{film, title, source (ollama, book,
  edited), lines: [{id ("4-p1-2"), panel, who, text, mood, added}]}`, where `who` is a name
  of `cast.json`, `brother+sister` or `narrator`, and `mood` is `happy`, `excited`,
  `shock`, `deadpan` or ""; `script.md` numbers the added lines. `read_script(film)`,
  `book_lines`, `arrange`, `plain_lines(book, cast)`, `seconds(lines)`, `show(script, cast)`,
  `edit(script, reply, terms)`, `slow_post` (300 seconds), `LinesError`, the command `lines`
  (`--note`, `--reply`, `--force`).

## Piece 1: Share the shows' voice

Merged; see Done.

## Piece 2: Read the book and find the people

Merged; see Done.

## Piece 3: The added lines

Merged; see Done.

## Piece 4: The acting plan

`python -m vdlc_cartoon acting films/<film> [--force]` writes `cartoon/acting.json`.
Proven in a prototype; build these shapes.

- `vdlc_cartoon/acting.py`. `{film, source, panels: {id: {camera: {move, on}, cues:
  [{line, at, who, do, to}]}}}`. `move`: `hold`, `push-in`, `pull-back`, `pan-left`,
  `pan-right`, `close-up` (`on` a name). `at`: `start`, `end` or a word of that line.
- A person can `look`, `point`, `reach` (to a name or a side: `left`, `right`, `up`,
  `down`, `camera`), `face` (`calm`, `smile`, `worried`, `scared`, `sly`), `shake`,
  `walk-in`, `walk-out` (`left`, `right`). A prop can `slide`, `hop` (to a name or side),
  `shake`, `rise`, `drop`, `appear`, `vanish`. `who: room, do: sound` has one of piece 5's
  sounds. A prop is its card or `prop-1`; an `extra-N` keeps still.
- `check(plan, script, cast)` gives every panel or `ActingError` with the first thing that
  can't be played; at most 8 cues a panel. `cast_of(panel, cast)`: who may be named.
- `default_plan(script, cast, shots)` needs no model: people look at who speaks, to the
  right for an unseen voice; moods set faces; words of the narration make the sounds; the
  camera follows `book/shots.json`, else pushes in.
- `acting_film(film_path, force=False, post_json=None)`: one retry, then the default with a
  `warn` row. An existing plan is kept while it fits the lines, else made again.
  `read_acting(film_path, script, cast)` checks the file again: people edit it.
- Tests in `tests/cartoon/test_acting.py`: the default is valid for the three books; each
  refusal; the retry; the fallback; a plan for other lines.

## Piece 5: Voices and sound

`python -m vdlc_cartoon voices films/<film> [--out DIR]`, then `sound`, write to
`cartoon-work/<film>/`, which `.gitignore` names. Proven in a prototype; build these shapes.

- `vdlc_cartoon/timeline.py`, plain Python: `work_folder(film_path, out)`, `FPS` 24,
  `moment(line, at)` (a word's second), `timeline(script, recorded, acting) -> {title, end,
  seconds, frames, panels: [{id, start, end}], lines: [script's line + start, end, parts],
  sounds: [{at, sound}]}`; 2.4 s title, 0.7 s before the first line, 0.9 s between
  pictures, 3 s end card. `silent(script)` stands in for `voices.json` before recording.
- `vdlc_cartoon/voices.py`: `choose(script, cast, root) -> {name: {voice, pace, change}}`:
  `cast.json`'s own `voice`, `pace`, `change`, else narrator `bm_george` at 0.92, a woman's
  or man's voice by the card's prompt, a prop's card `small`, an unseen person `muffled`;
  all different. `change`: "", `small`, `deep`, `muffled`. `speakers(voices)` loads
  Kokoro once; `record(script, voices, speak, folder)` writes `voice/<line>.wav`;
  `voices_film(film_path, out, root, speak)` writes `voices.json` = `{voices, lines: {id:
  {seconds, parts: [{text, start, end}]}}}`.
- `vdlc_cartoon/sound.py`: `SOUNDS`, one function for each of piece 4's sounds, made from
  noise and tones; quiet music, darker where the words are; `mix(plan, folder)` gives the
  sound through `film.loud` and each line its `first` frame and `mouth`; `sound_film`
  writes `sound.wav` and `timeline.json`.
- `requirements-cartoon.txt`: `-r requirements.txt` and exact numpy, scipy, soundfile,
  kokoro-onnx, playwright. `__main__.py` imports these modules only for their commands.
- `.github/actions/cartoon-prepare/action.yml`: Python 3.12, those packages, the shows'
  engine at the commit it names, `PYTHONPATH`, and with `tools: true` ffmpeg.
  `.github/workflows/cartoon-tests.yml` uses it for `python -m pytest -q tests/cartoon`, on
  pull requests and on `main` and `feature/**`.
- Tests: `test_timeline.py` in the usual suite; `test_voices.py` skips without the packages
  and hums instead of speaking: different voices, `cast.json` first, every sentence kept,
  order, gaps, nothing clipped, each sound short, quiet and the same every time.

## Piece 6: The film

`python -m vdlc_cartoon film films/<film> [--out DIR] [--stills]`. Proven in a prototype.

- `vdlc_cartoon/stage.py`, with Pillow and no browser: `Stage(book, cast, acting,
  plan).svg(t)` is what stands in the 1280 by 720 frame at second `t`. Backgrounds go on
  past the page's sides and foot, so that captions leave people free; where something ends
  at the page's edge the camera stays on the page. People whom the book ends at the waist
  get legs down to what they stand behind. Everybody breathes, blinks and turns; the
  speaker's mouth follows the sound; `extra-N` keeps still. In a conversation the camera
  leans in on who speaks. A look lasts until the next look or 0.3 s after its line, a face
  until the next face. A thing with two eyes and a mouth that nobody named takes the one
  speaker of `cast.json` who is missing from the picture.
- Captions: at most two rows, the spoken word lit, the speaker's name above; a title card
  and an end card; the font is reportlab's `VeraBd.ttf`.
- `vdlc_cartoon/frames.py`: `shoot(stage, moments)` draws on 4 pages of Chrome
  (`channel="chrome"`, or `VDLC_CHROME`'s path); `stills_film` writes
  `films/<film>/cartoon/stills/<panel>.jpg` without any sound; `film_film` writes
  `<story-name>-cartoon.mp4` through `vdlc_shows.film.render`.
- Tests: `test_stage.py` on every half second of the three books: valid, on the page, heads
  whole, captions fit, only the speaker talks, each cue does what it says; `test_frames.py`
  with the drawing faked, and once with Chrome where it is installed.

## Piece 7: The workflow

- `.github/workflows/vdlc-github-cartoon.yml` (`workflow_call`, `film`, `pull`, `reply`),
  numbered jobs whose page says what each made: **1 · Read the book**, **2 · Write the
  lines**, **3 · Plan the acting**, **4 · ✋ Open the pull request**; and after `/film`:
  **5 · Record the voices**, **6 · Mix the sound**, **7 · Film**, **8 · Link the video**.
- `templates/vdlc-cartoon.yml`, copied to the studio: Run workflow with a film, an issue
  labelled `vdlc-cartoon` with a `film:` line, or a reply on the cartoon's pull request.
  Only an owner, member or collaborator is heard; replies reach scripts through `env`.
- The pull request shows the added lines, numbered, a still of each picture, and the
  replies. The video is an artifact for 30 days. A failed film says why; the lines stay.
- Tests: like `tests/test_workflow.py`, and the reply guard.

## Piece 8: The skill

Repository `ly2xxx/vdlc-plugin`: the skill `vdlc-github-cartoon`, a section in
`vdlc-github-setup`, and one rule in `vdlc-github-book`.

- It starts and follows a run, and shows the author the added lines.
- Before `/film` it looks at the stills and improves `cast.json` and `acting.json`: names
  for the unnamed, labels for props, the moments that need more than the default. A run
  without Claude still gives a film, only plainer.
- New drawings label their pieces (`id="who:sister"`, `id="prop:jar"`), which
  `figures.py` reads first.
- Closing: The Field Snail made by the workflow, watched beside Yang's test.

## Piece 9: The README

`README.md` of this repository explains every skill of the `vdlc-github` plugin and how
they connect, for a reader who has never seen the project.

- First what you get and which skill makes it: `vdlc-github-setup`, `vdlc-github-book`,
  `vdlc-github-cartoon`, `vdlc-github-show`; for each: when to use it, what to say, what
  it gives back, what only a person decides.
- One diagram of the connections: skills, workflows, engines, the studio and what passes
  between them. Drawn with the archify skill where the session has it, else as Mermaid,
  which GitHub shows by itself.
- The engine's own reference (inputs, variables, local commands) stays, below that.
  `tests/test_readme.py` keeps passing, with a check that every skill is named.
