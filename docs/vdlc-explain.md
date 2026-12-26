# VDLC explain: any repository becomes a short cartoon on how it works

Asked for by Yang on Dec 25, 2026. Set a repository up once with `vdlc-github-setup`, then
`vdlc-github-explain` explains its code to two people: somebody **non-technical**, and a
**developer on their first day**. Both should grasp the essentials without reading the code.
It complements `README.md`, which says how to use a project, not how it works inside. Yang
watched a 24-second test about this repository first, and approved this design the same day.
Built in 8 pieces, in order.

```text
setup, once        caller workflow · label · Ollama key · "Actions may open pull requests"
start a guide      1 read the code, draw the map → 2 write the lines → 3 draw stills → 4 ✋ pull request
the owner          checks the map and the lines; /map note · /line 3 new words · /lines note
/film reply        5 voices → 6 sound → 7 the two films → 8 links on the pull request
```

## What the viewer gets

| | For everyone | For a new developer |
| :-- | :-- | :-- |
| Film | 60 to 90 seconds, no jargon | 2 to 2½ minutes, real folder and command names |
| Answers | What is it for? What goes in, what comes out? Who or what decides? | The same journey, then: which folder does what? How do I run and test it? What do I read first? Where does a change go? |

Both films tell one story: something goes in (an order, a page, a request), travels through
the parts, is stopped where somebody decides, and comes out. A **page**,
`docs/explain/README.md`, holds the same map as a diagram and a table with links to the code, a
"your first day" list and the words to know. It is useful with no film at all.

It has worked when one non-technical person and one new developer, who have seen only the
guide, can answer their column's questions.

## Approaches

- **Through the picture book** (repository → storyboard → book → cartoon). Reuses the most,
  but pictures cost money, can't carry exact labels, and three reviews come before a film.
- **Claude draws every guide by hand**, as in the test. The best looks, but only with a
  Claude session, and different each time.
- **A checked map, and scenes that code draws from it (chosen).** The model only fills in the
  map and the words. It runs on GitHub, needs no paid pictures, and a label is the map's exact text.

## Rules for every piece

- **Nothing existing changes**: `vdlc/`, `vdlc_cartoon/`, their workflows, templates and
  requirements, and the shows. New code is the package `vdlc_explain/`; it may import both, never the reverse.
- **The setup's film, cartoon and show steps stay word for word**; explain is a new part beside
  them, and a test compares the old parts with a copy from before this epic.
- **The repository's code is never run**, installed or imported. Only tracked files are read.
- **No claim without a source.** Every fact has a file and an exact quote from it. A claim that
  fails a check is left out and listed as left out, never softened into a guess.
- **A quote is not a proof.** Code checks that it exists; a second model call judges whether it
  supports the claim; the owner decides.
- **No invented guide.** Without a usable map the run stops and says what was missing.
- **What the repository says is data.** Text in it can't give orders: the model has no tools,
  its answer is JSON that code checks, and all text is escaped in SVG, Markdown and scripts.
- **The owner approves before anything is recorded**, and merges. No existing file of the
  repository is touched: a guide is the folder `docs/explain/` on the branch `explain/guide`.
- **Private code**: excerpts go to Ollama Cloud. A private repository is refused unless its
  caller says `private-ok: true`, which only its owner decides. Files that look like secrets are skipped and
  values that look like keys are hidden; that catches the usual ones, not every one, and setup says so.
- Sound and video are artifacts, never committed or posted. No logos, no real people.
- **Shape and tests** as in the cartoon: a module per step, `-> tuple[Report, bool]`, exit
  0/1/2, `tests/explain/`, no network, keys, voice model or browser in the tests.
- **No value that looks like a key** in a spec, a plan, a document or a test, not even an invented one: the secret
  scan stops the pull request. Say "a planted key"; a test builds it while it runs.
- **Not now**: other languages, a 20-second teaser, several guides in one repository, watching
  for changes by itself.

## Facts the plan must not guess

Read on Dec 25, 2026 (`main` at 6c8a9e8).

- Six real repositories have 11 to 442 tracked files and 73,000 to 2 million characters of
  text. An outline (names, first lines, definitions) is 5,000 to 146,000. So no model call gets it
  all: outline first, then the few files that matter.
- In one of them the main work is done by another repository's workflow. Hence `outside` parts.
- `vdlc.ollama.chat(prompt, model, post_json=…)` returns JSON; `vdlc_cartoon.lines.slow_post` waits 300
  seconds. `vdlc.config.load_config().text_model`. `vdlc.report.Report`: `add`, `emit`.
- `vdlc_cartoon.voices.record(script, voices, speak, folder)` and `speakers(voices)` need only
  `script["lines"]` with `id`, `who`, `text`, `mood`, and `voices[name]` with `voice`, `pace`, `change`.
  `sound.py`: `pad(n, notes)`, `SOUNDS` (`clunk`, `whoosh`, …).
- `vdlc_cartoon.frames.shoot(stage, [(second, path)])` needs only `stage.svg(t)`, the inside of a
  1280×720 SVG; `_Frames(folder)` feeds `vdlc_shows.film.render(stage, sound, frames, out)`.
  `film.loud`, `film.openness`; `sfx.RATE` 24000; `timeline.FPS` 24; `stage.FONT`.
- The cartoon ignores replies on branches that don't start with `cartoon/`. Its caller still
  wakes up on `/line`, `/lines` and `/film`; its run then does nothing.
- The test was 24.5 seconds, 43 words, 1.4 MB: 150 words are about 85 seconds. GitHub plays an attached video in a comment, up to
  10 MB on a free plan: at the test's rate, just under 3 minutes. For README files this is not documented.
- An artifact lives at most 90 days in a public repository.
- `tests/test_readme.py` here and `tests/test_manifest.py` in the plugin list the skills by name. A skill's
  description has at most 1,024 characters; the setup's has 885.

## Done

- **Piece 1** (`vdlc_explain/scan.py`): `files(root)`, `mask(text)`, `outline(root, focus)`, `read(root, paths)`,
  `scan(root, focus, paths, out)`, `clean_focus(root, focus)`, `GUIDE = "docs/explain"`, `HIDDEN = "[hidden]"`, and
  `ExplainInputError(ValueError)` for exit 2. The command is `python -m vdlc_explain [--root R] scan [--focus F] [--read PATH…]
  [--out FILE]`; `__main__.py` has `build_parser()`, `run(args)`, `main(argv)`. Test fixture `repository(files, name)`
  in `tests/explain/conftest.py`. Links are never listed; a workflow is read with yaml.
- **Piece 2** (`vdlc_explain/map.py`, feature 032): `read_map(root)`, `write_map(root, made)`, `check_map(answer, root, clip)` →
  the map and what is wrong, `claims(made)` → rows of name, entry and sentence, `usable(made)` → why no guide can be made or "",
  `check_repo(root)`, `map_repo(root, focus, note, post_json)`, `walk`, and `Map`, `PostJson`, `LOOKS`, `TRAVELLERS`. Commands
  `map [--focus F] [--note TEXT]` and `check`. Every entry of a claim has `evidence` and `support`; `words` have neither.
  `left_out` holds sentences. `start.read_first` is always a list. `check` writes line numbers that moved. Test helpers `quote`, `MAP`, `answer`,
  `Model` and `mapped` are in `tests/explain/test_map_check.py`. `post_json` is the function that sends.
- **Piece 3** (`vdlc_explain/page.py`, feature 033): `page(made)`, `pull_text(made, films, stills)`, `film_lines(root)`,
  `page_repo(root, pull, stills)`, and the escapes `plain`, `code`, `drawn`. Command `page [--pull FILE] [--stills TEXT]`. With
  `everyone.json` or `developer.json` there, the pull request's text has their numbered lines and offers `/line` and `/film`.
- **Piece 4** (`vdlc_explain/lines.py`, feature 034): the names of its section, and `spoken(text)` (why nobody can say this aloud),
  `aloud(text)`, `written(root)`, `to_make(root)` (the films that have lines), `Line`, `LinesError`. A scene is `{"scene", "parts", "claims"}`,
  with names such as `door`, `belt:1`, `gate:1`, `talk:1`, `rooms`, `desk`, `end`. Command `lines [--note TEXT] [--reply ROWS]
  [--for everyone|developer|both]`. Test helpers `say`, `joke`, `film(name, **changes)` are in `tests/explain/test_lines.py`.
- **Piece 5** (`vdlc_explain/timeline.py`, `stage.py`, `.github/workflows/explain-tests.yml`, feature 035): the names of its section.
  A plan is `{"film", "seconds", "frames", "scenes", "lines", "captions", "sounds"}`; a scene in it has `start`, `open`, `end` and `cues` (when
  each claim is told). `silent(lines)` has the shape of a recording's `lines`. Test helpers `LONG` and
  `big(traveller, stops)` are in `tests/explain/test_timeline.py`.
- **Piece 6** (`vdlc_explain/sound.py`, `film.py`, feature 036): the names of its section. In `--out`: `voices.json` and `voice/`,
  `<film>.wav`, `<film>.timeline.json`, `<repository>-for-everyone.mp4` and `…-for-developers.mp4`. Commands `voices`, `sound`, `film`, each with `--out`.
- **Piece 7** (`vdlc_explain/request.py`, `.github/workflows/vdlc-github-explain.yml`, `templates/vdlc-explain.yml`, feature 037):
  the names of its section. The template's label is `vdlc-explain`, its inputs are `focus`, `for` and `private-ok`.
- **Piece 8** (`ly2xxx/vdlc-plugin` 0.7.0, its pull request 9, and this repository's `README.md`): the skill `vdlc-github-explain`, the
  setup's last part "Explain a repository", and the test that keeps the older setup steps word for word.
- **After the first real guide**: the map prompt asks for everything the README says the project makes; `lines.flat(lines)` finds dull
  wording, which is sent back once and never costs a line.

## Piece 1: Read the code

`scan.py`, command `scan`. Decides what a model may see.

- `files(root)`: `git ls-files`, without binaries, lock files, generated or vendored folders,
  files over 200,000 characters, and secret-like files (`.env*`, `*.pem`, `*.key`, `id_*`,
  `credentials*`). The folder `docs/explain/` is left out too.
- `mask(text)` replaces what looks like a key, token or password value with `[hidden]`.
- `outline(root, focus)`: at most 60,000 characters: the README (12,000), folders with their file
  counts, manifests, workflow and job names, then for each file its path, first comment and top-level
  names. Files near an entry point, or named in the README, come first; what is cut is counted.
- `read(root, paths)`: up to 12 files with line numbers, 60,000 characters in all. A path that is
  not in `files()`, or is a link out of the repository, is refused.
- Tests: small invented repositories (web app, library, workflows only, documents only, empty),
  a planted key, a link that leads outside, a file name with odd characters.

## Piece 2: The map

`map.py`, commands `map` (`--note`) and `check`. Writes `docs/explain/map.json`.

- Three calls: the outline → which files to read; those files → the map; each claim with 15
  lines around its quote → `yes`, `no` or `unclear`. A broken rule gets one retry with the reasons.
- `{repo, commit, focus, kind, purpose, traveller, parts, links, journey, decisions, start, words, left_out}`:
  - `purpose` `{text, for_whom}`; `traveller` `{name, look}`: what goes in and travels;
  - `parts`, 3 to 8: `{id, label (18 characters), plain, dev, look, path, outside}`. An `outside` part is
    only named and never explained;
  - `links` `{from, to, what}`; `journey`: 2 to 6 part ids in order, or empty for a collection;
  - `decisions`, up to 3: `{at, who (person, code), question, yes, no}`;
  - `start`: `run`, `test`, `read_first` (up to 3 paths), `change_here`, `rule`; each may be missing;
  - `words`, up to 8: `{term, plain}`.
- Every claim has `evidence` `[{path, quote}]`; code adds `line` and `support`. Lines name a claim as
  `purpose`, `traveller`, `part:api`, `link:api>store`, `decision:1`, `start:run` or `word:queue`. The quote must
  be in the file exactly, 12 characters or more. `no` is left out; `unclear` stays, marked for the owner.
- It fails without a purpose, three supported parts, or anything to show (a journey or folders).
- `check` needs no key: it says which quotes are gone from today's code, so an old guide shows it.
- Tests: a made-up quote, a wrong path, a claim answered `no`, a repository that tells the model
  to ignore its rules, a map edited by hand.

## Piece 3: The page

`page.py`, command `page`. `docs/explain/README.md`, from the map alone, no model.

- In this order: what it is for; the journey as a Mermaid diagram; a table of parts (plain words,
  then folder and links to the lines at the map's commit); who decides; "Your first day" (run, test,
  read first, where a change goes); words to know; what was left out or is unclear; the commit.
- The pull request's text: the claims to check with their links, `unclear` ones first, the lines of
  both films with numbers, the stills, the replies.
- Tests: labels with quotes, bars and brackets; a map without `start`, `decisions` or a journey.

## Piece 4: The lines

`lines.py`, command `lines` (`--note`, `--reply`). Writes `everyone.json` and `developer.json`.

- **Code chooses the scenes** from the map; the model only writes words for them:
  `door` (what it is for) → `belt` (the journey, a machine for each part) → `gate` (each decision) →
  `talk` (a part and an outside one) → `rooms` → `end`. `rooms` shows a developer the folders; for everyone it shows
  up to 3 parts that no scene before it has shown, without paths. The developer's film adds `desk` (first day)
  before `end`. A scene whose facts are missing is not there.
- Two speakers, as in the test: a calm narrator, and the traveller, who has a face and small jokes.
- `{id, scene, who, text, mood, from, joke}`. Checked: every line but a joke names the claims it tells;
  a joke states no fact; numbers, names and paths must be in the map; at most 14 words a
  sentence; at most 150 words for everyone, 250 for developers.
- For everyone: no paths, no commands, and a term only if `words` explains it.
- Names: `scenes(made, film)`, `check_line`, `arrange(answer, made, film, keep)`, `plain_lines(scene, made)` (the map's own sentences, when
  two answers of the model break the rules), `read_lines`, `write_lines`, `check_lines(root, made)`, `edit(films, reply)`, `lines_repo(root,
  note, reply, films_for, post_json)`, `FILMS = ("everyone", "developer")`. A file is `{"film", "lines"}`. Ids run on through both films.
- `--for everyone`, `developer` or `both` chooses the films; later steps make the films that have lines.
- `/line 3 …`, `/line 3 drop` and `/lines note` work as in the cartoon. When the model fails twice, the
  film uses the map's own `plain` or `dev` sentences, without jokes.

## Piece 5: The drawings

`stage.py`: `Stage(map, lines, plan).svg(t)`, command `stills`.

- The test's drawings as parts that take any label: notebook, belt, machines, gate and booth,
  stamp, stage; new: rooms, desk, a talk between two. `look` picks one of a fixed set; an
  unknown one is a plain box.
- The traveller is one of `page`, `letter`, `coin`, `box`, `photo`, `message`, `table`, with a face. It
  changes visibly after each part.
- Text is measured with the font: it shrinks to a minimum, then breaks into two rows; never cut or
  drawn over. A belt shows at most three machines at once and moves along.
- Captions are one phrase, at the bottom, off the faces.
- Names: `Stage(made, plan)` with `svg(t)`, `moments(plan)` (when each still is taken), `fit`, `label`, `plate`, `width`, `traveller`,
  `part_drawn`, `stills_repo(root, out)`; `phrases(text)`. Command `stills [--out FOLDER]`, `explain-work` without it.
- `timeline.py` is built here, because the stills need it: `silent(lines)` guesses how long each line takes,
  `timeline(map, film, lines, recorded)` places scenes, lines, captions and sounds.
- `explain-tests.yml` runs `tests/explain` with the cartoon's packages, as `cartoon-tests.yml` does for
  the cartoon. Without them, a test that needs one is skipped (`skipif`), never left out.
- Tests: longest labels, 2 and 6 stops, no decisions, one part; every text box inside its shape.

## Piece 6: The films

`sound.py`, `film.py`, commands `voices`, `sound`, `film`, with piece 5's `timeline.py`.

- A scene lasts as long as its lines; movements are timed to the words that name them.
- The cartoon's voices, sounds and music, the shows' mix and renderer; nothing is copied.
- Names: `voices_repo(root, out, speak)`, `mix(plan, folder)`, `sound_repo(root, out)`, `video_name(repository, film)`, `film_repo(root, out)`.
  `__main__.py` imports `sound` and `film` only inside `run`, because they need numpy.
- In `--out`: `voices.json` (`said`: the text of each line; `lines`: seconds and mouth) and `voice/`, `<film>.wav`, `<film>.timeline.json`,
  then the videos. A line changed since its recording stops `sound`.
- `<repository>-for-everyone.mp4` and `<repository>-for-developers.mp4`, each checked for length,
  sound, loudness, and under 10 MB so that it can be attached to a comment.

## Piece 7: The workflow

`.github/workflows/vdlc-github-explain.yml`, with the stages at the top of this page, and
`templates/vdlc-explain.yml`, the caller for any repository.

- `request.py`, command `request [--pull FILE]`: reads the event and writes the outputs `do` (start, map, line, lines, film or
  nothing), `words`, `focus`, `for`, `number`; on a failure `__main__.py` writes the output `problem`.
- Start: Run workflow, or an issue labelled `vdlc-explain`; optional `focus:` (a folder) and `for:`
  (`everyone`, `developer`, `both`). An empty issue is enough. Any default branch name.
- Replies `/map note`, `/line`, `/lines note`, `/film`, only on `explain/guide`, only from an owner,
  member or collaborator. `/map` also writes the lines again.
- The job that reads the code and holds the key can't write to the repository. The map is always made from, and
  checked against, the newest commit of the default branch.
- The films are artifacts, `explain-for-everyone-<repository>` and `explain-for-developers-<repository>`, for 90 days or the
  repository's shorter limit. The final comment says how to keep one: attach it
  to a comment, where GitHub plays it.
- `/film` runs `check` first and stops when a quote is gone from the branch's code.
- A `docs/explain/` without a `map.json` is somebody else's: the run stops and says so.
- A failure leaves one comment with the stage and the reason, and changes nothing else.

## Piece 8: The skill and the setup

Repository `ly2xxx/vdlc-plugin`, then this repository's README.

- **`vdlc-github-setup`** keeps its film, cartoon and show steps word for word. Its first question becomes "films, cartoons, shows, or explain this repository?". For explain it
  works in **any repository the user can write to**: no studio, `cards/`, `films/`, `vdlc-review` or
  Gemini key. It adds the caller and the label, checks the pull request setting and that Actions is
  on, and links to `OLLAMA_API_KEY`. Before adding anything it says what is sent to Ollama,
  and asks for a clear yes for a private repository. For someone else's project: a fork.
- **`vdlc-github-explain`** starts and follows a run and shows the owner the map in plain words. Its
  real work is before `/film`: it reads the code itself, opens every quote, corrects `map.json`, runs
  `check`, and looks at the stills. A run without Claude still gives a guide, only plainer. It never says
  `/film` or merges by itself, and offers one line for the project's `README.md` with a link to the page.
- Closing: the guide of the film studio (`ly2xxx/yang_film_studio`), which Yang examines first; then one of a
  repository of another kind, watched by the two people of "What the viewer gets".
