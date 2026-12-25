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

## Piece 1: Share the shows' voice

Repository `ly2xxx/.vdlc-shows`. Any program can speak a line in any of the model's
voices. No show changes.

- `voice.narrator(name, words=None) -> Speak`: the English half of `speaker`, by voice
  name; `speaker` calls it. An unknown name is a `ValueError`.
- `voice.say(line, speak) -> (sound, parts)`: today's `_line`, public.
- `film.openness(voice, frames) -> list[float]`: how far the mouth is open, 0 to 1 a
  frame. `film.mouth` stays as it is.
- Tests: the same samples as before through both paths; every existing test passes.

## Piece 2: Read the book and find the people

`python -m vdlc_cartoon cast films/<film>` writes `cartoon/cast.json`. Proven in a
prototype on the three books; build these shapes.

- `vdlc_cartoon/book.py`: `CartoonInputError(ValueError)`; `read_book(film_path) ->
  {film, title, logline, panels}`, a panel being `{id, scene (its title), narration,
  lines: [{speaker, text (the gloss)}], cards, props, drawing (the SVG text)}`. It uses
  `vdlc.book._read_script` and `_illustration_target`. No book, or a panel without its
  drawing, raises and says to finish the book.
- `vdlc_cartoon/figures.py`: `figures(svg) -> {people, props, drawing}`. A person:
  `{person (1, 2…), label, transform (with its parents'), shirt, skin, hair, arms: {left,
  right: {elbow, hand}}, mouth, eyes}`. A prop is any other group at the top:
  `{prop, label, transform, colours}`. `label` comes from `id="who:…"` or `id="prop:…"`.
  `drawing` is the same picture, nothing moved, with marks to animate it: `data-person`,
  `data-prop`, `data-part` (`head`, `hair`, `eye`, `mouth`, `face`, `shirt`, `arm-left`,
  `arm-right`, `hand-left`, `hand-right`) and `data-layer` (`background`, `people`,
  `front`). `plain(drawing)` takes the marks off again. A shape outside the list in the
  Facts, or a document type, is a `DrawingError(ValueError)`.
- `vdlc_cartoon/cast.py`: `cast_film(film_path, root=None)`, `read_cast(film_path)`,
  `build(book, root)`, `slug`. `cast.json`: `people` `{name: {name (to show)}}`, `voices`
  `{name: {name, speakers (as the book writes them)}}` with `narrator` first, `panels`
  `{id: {people: [name of person 1, …], props: [card or ""]}}`.
- Naming, in this order: its label; a shirt colour only one character's kit has; the
  shirt of the only person where only one card is listed; the one person left without a
  name when somebody without a card speaks; else `extra-1`, the same number for the same
  shirt and hair, with a `warn` row. A second person of one name is `<name>-2`.
- An existing `cast.json` is kept. `vdlc_cartoon/__main__.py`: commands, exit 0/1/2.
- Tests run on copies of the three books in `tests/cartoon/studio/**` (a target): 65
  people in 36 of 44 drawings, every one with a mouth, two arms and two hands; `plain`
  gives the same shapes; everybody in The Field Snail has a name.

## Piece 3: The added lines

`python -m vdlc_cartoon lines films/<film> [--note TEXT]` writes `cartoon/script.json` and
`script.md`.

- `vdlc_cartoon/lines.py`: Ollama gets the whole book and adds short lines. It may
  cut a narration between two sentences to put a line there, and move a book line, as the
  test did with "Seal it in!".
- Checks: narration and glosses all there, word for word; at most 5 added lines a picture
  and 12 words each; speakers are in the cast, two of them together, or one unseen voice
  who is in the story;
  nothing on the blocklist; estimated length at most 1.6 times the book's words alone.
- Each line: `id`, `panel`, `who`, `text`, `mood` (`happy`, `excited`, `shock`,
  `deadpan` or none), `added`. `script.md` numbers the added lines for the replies.
- `edit(script, reply)`: `/line N words`, `/line N drop`. `/lines note` writes them again.
- Tests: each rule broken by a faked answer; the retry; the fallback; every reply;
  the ten added lines of Yang's version B pass.

## Piece 4: The acting plan

`python -m vdlc_cartoon acting films/<film>` writes `cartoon/acting.json`.

- `vdlc_cartoon/acting.py`: for each panel a camera (`hold`, `push-in`, `pull-back`,
  `pan-left`, `pan-right`, `close-up` on a name) and cues, each tied to a line's start,
  end or word.
- Cues for a person: `look`, `face` (`calm`, `smile`, `worried`, `scared`, `sly`),
  `point`, `reach`, `shake`, `walk-in`, `walk-out`. For a prop: `slide`, `hop`, `shake`,
  `rise`, `drop`, `appear`, `vanish`. For the room: a `sound` from piece 5's list.
- The default plan needs no model: people look at who speaks, moods set faces, the camera
  follows `book/shots.json`. Breathing, blinking and talking are always on.
- A cue that names nobody in the panel, or an unknown word, is refused.
- Tests: the default plan for the three books is valid; each refusal; the fallback.

## Piece 5: Voices and sound

`python -m vdlc_cartoon voices` and `sound` write WAV files and `timeline.json` outside
the repository's tracked files.

- `vdlc_cartoon/voices.py`: a voice for each name, from `cast.json`, else by role:
  narrator `bm_george`, then different voices for each. `small`, `muffled` and `deep`
  change one. Each line's sound, mouth and words come from piece 1.
- `vdlc_cartoon/sound.py`: made from noise and tones like the shows', no samples:
  `footsteps`, `door`, `clunk`, `slither`, `whoosh`, `splash`, `engine`, `birds`,
  `traffic`, and quiet music, `tense` or `warm`. The mix ends through `film.loud`.
- `requirements-cartoon.txt`, and `.github/workflows/cartoon-tests.yml`: the pinned shows
  engine and these tests, on pull requests.
- Tests: with a faked voice: order, gaps, overlaps, length, nothing clipped.

## Piece 6: The film

`python -m vdlc_cartoon film films/<film>` makes `<story-name>-cartoon.mp4`.

- `vdlc_cartoon/stage.py`: `svg(t)`: the drawing at any moment: background widened to
  16:9, props, people posed by the plan, captions with the spoken word lit and the
  speaker's name, a title card and an end card.
- `vdlc_cartoon/frames.py`: Chrome draws the frames on 4 pages at once;
  `vdlc_shows.film.render` joins them with the sound.
- `--stills`: one picture for each panel, for the pull request, without the voices.
- Tests: `svg(t)` is valid and inside the frame for every panel of the three books;
  captions fit two lines; the talking mouth moves only for the speaker.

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
