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
- Piece 4, `vdlc_cartoon/acting.py`: `acting.json` = `{film, source, panels: {id: {camera:
  {move, on}, cues: [{line, at, who, do, to}]}}}`, with `CAMERAS`, `PERSON`, `PROP`, `FACES`,
  `SIDES`, `SOUNDS` (`footsteps`, `door`, `clunk`, `slither`, `whoosh`, `splash`, `engine`,
  `birds`, `traffic`) and `MAX_CUES`; `check(plan, script, cast)` gives every picture's
  camera and cues; `read_acting(film, script, cast)`, `default_plan(script, cast, shots)`,
  `read_shots(film)`, `said(text, word)`, the command `acting` (`--force`).
- `cast.json` = `{film, people: {name: {name, …}}, voices: {name: {name, speakers, …}},
  panels: {id: {people: [names, in the drawing's order], props: [names, "" without one]}}}`.

## Piece 1: Share the shows' voice

Merged; see Done.

## Piece 2: Read the book and find the people

Merged; see Done.

## Piece 3: The added lines

Merged; see Done.

## Piece 4: The acting plan

Merged; see Done.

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

Proven with local stand-ins for GitHub; build these shapes. `films/<film>/cartoon/` lives on
the branch `cartoon/<film>`; sound and video only in artifacts.

- `vdlc_cartoon/request.py`, command `request [--pull FILE]`: `read_request(event, fields,
  pull) -> {do (lines, line, acting, film, nothing), film, words, number}` from Run
  workflow's fields (`FIELD_FILM`, `FIELD_STEP`, `FIELD_NOTE`), an issue's `film:` line, or a
  reply; `read_reply(text)`. A stranger, a fork or another branch gives `nothing`.
  `output(values)` writes `GITHUB_OUTPUT` with a random end mark. `main` also writes the
  reason of a failure there, as `problem`.
- `vdlc_cartoon/page.py`, command `page <film> [--address] [--video] [--run]` prints the pull
  request's text: the replies, the numbered lines, a still of each picture.
- `lines.edits(script, reply, terms)`: several `/line` rows in one reply, by the numbers the
  author sees.
- `.github/workflows/vdlc-github-cartoon.yml` (`workflow_call`: `film`, `step`, `note`, the
  secret `OLLAMA_API_KEY`): **Read the request**; for `lines` **1 · Read the book**, **2 ·
  Write the lines**, **3 · Plan the acting** (with the stills), **4 · ✋ Open the pull
  request**, where `/line` starts at 2 and `/acting` at 3; for `film` **5 · Record the
  voices**, **6 · Mix the sound**, **7 · Film**, **8 · Link the video**, all at one commit;
  **Say what went wrong** after a failure, as a comment. Actions pinned to full commits; the
  engine at `job.workflow_sha`; no `${{ }}` inside a script.
- `.github/actions/cartoon-save/action.yml` commits only `films/<film>/cartoon`.
  `.github/actionlint.yaml` allows the two `job` fields that actionlint doesn't know.
- `templates/vdlc-cartoon.yml`, the studio's caller: Run workflow, the label `vdlc-cartoon`,
  or a reply `/line`, `/lines`, `/acting`, `/film` on a pull request by an owner, a member or
  a collaborator.
- Tests: `test_request.py`, `test_page.py`, `test_cartoon_workflow.py` (jobs, guards,
  permissions, pinned actions, every script parses, nothing committed but the folder).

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
