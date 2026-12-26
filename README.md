# .vdlc-films: picture books and cartoons from a storyboard, and a guide to any code base

A page of a notebook becomes a picture book, and the book becomes a cartoon with voices. This
repository is the **engine**: the code that GitHub Actions runs. The same drawings and voices also explain code: any
repository can get a page and two short films on how it works. You use it through the
**`vdlc-github` plugin**, whose skills let you ask Claude for a book, a cartoon or a daily show in
plain words. The films themselves live in your **studio**, a repository such as
[`ly2xxx/yang_film_studio`](https://github.com/ly2xxx/yang_film_studio).

New here? Read the next three sections. The rest is the engine's reference.

## The skills

| You want | Skill | It gives you |
| :-- | :-- | :-- |
| A studio that is ready | `vdlc-github-setup` | The missing workflows and labels, and links to what is left for you |
| A picture book from your storyboard | `vdlc-github-book` | A PDF, with a script and a drawing for every panel |
| A cartoon of that book | `vdlc-github-cartoon` | A film of about two minutes, with voices, sounds and captions |
| A comedy show about today's news | `vdlc-github-show` | A stand-up episode of two to three minutes, every day |
| Somebody to understand your code | `vdlc-github-explain` | A page and two short films on how a repository works |

**`vdlc-github-setup`** makes a studio ready for books, cartoons, shows or all of them, or any repository ready to be explained.

- **When to use:** first, and again whenever something seems to be missing. It adds only what is not there yet.
- **What to say:** "set up vdlc", "set up cartoons", "add a daily show", "set this repository up to be explained".
- **What it gives back:** the workflows, the labels, and a list of what is ready and what is not.
- **What only a person decides:** the secrets, the reviewers and the Actions settings. Claude never sees a key; it
  gives you the link where you enter it.

**`vdlc-github-book`** turns photos of a storyboard into a picture book.

- **When to use:** you have a story as sketches or notes.
- **What to say:** "make the book of 002-field-snail".
- **What it gives back:** a pull request with the PDF, the script, a drawing for every panel and a silent animatic.
  While the run waits, Claude reads every page, mends small text faults and draws the people and the panels.
  Those drawings are later the actors of the cartoon.
- **What only a person decides:** each ✋ gate, the open questions, the merge.

**`vdlc-github-cartoon`** turns a finished book into a film with a narrator and characters who talk and move.

- **When to use:** the book is merged and has a drawing for every panel.
- **What to say:** "make a cartoon of the Field Snail", "change line 3", "film it".
- **What it gives back:** first a pull request with a few added lines around the book's own words, then the video.
  Before filming, Claude looks at the pictures and plans who looks where and what moves. Without Claude the film
  is still made, only plainer.
- **What only a person decides:** which added lines stay, when to film (`/film`), the merge. Nothing is recorded
  before you have read the lines.

**`vdlc-github-show`** looks after the daily shows, such as Bounce Back (sports) and Safe Mode (technology).

- **When to use:** you want an extra episode, another story, or to know why an episode failed. The shows run by
  themselves every day and need neither a book nor a cartoon.
- **What to say:** "make today's episode", "pick story 2".
- **What it gives back:** a pull request with the script and a script book, and the video.
- **What only a person decides:** which story, the merge, and what is made public.

**`vdlc-github-explain`** explains a code base, for people who don't code and for a developer on the first day.

- **When to use:** in any repository, a studio or not, when somebody asks "how does this work?". It needs no book, no
  cartoon and no show.
- **What to say:** "explain this repository", "change line 3 of the guide", "is the guide still up to date".
- **What it gives back:** a pull request with a page, a diagram and links into the code, then two films of one to two
  minutes. Every statement has a quote from the code behind it. Before filming, Claude reads the code itself and
  corrects the map. Without Claude the guide is still made, only plainer.
- **What only a person decides:** whether the map and the lines are true, when to film (`/film`), the merge, and for a
  private repository whether parts of its code may go to Ollama Cloud.

Install the plugin in Claude Code:

```text
/plugin marketplace add ly2xxx/vdlc-plugin
/plugin install vdlc-github@vdlc
```

## How they connect

```mermaid
flowchart TB
    setup["<b>vdlc-github-setup</b><br/>makes the studio ready for any of these"]

    subgraph rowbook["Picture book"]
        direction LR
        book["<b>vdlc-github-book</b><br/>skill"] --> wbook["vdlc-book.yml<br/>in your studio"]
        wbook --> ebook["vdlc-github-book.yml<br/>engine, .vdlc-films"]
        ebook --> rbook(["the book<br/>pull request ✋"])
    end

    subgraph rowcartoon["Cartoon"]
        direction LR
        cartoon["<b>vdlc-github-cartoon</b><br/>skill"] --> wcartoon["vdlc-cartoon.yml<br/>in your studio"]
        wcartoon --> ecartoon["vdlc-github-cartoon.yml<br/>engine, .vdlc-films"]
        ecartoon --> rcartoon(["the cartoon<br/>pull request ✋"])
    end

    subgraph rowshow["Daily show"]
        direction LR
        show["<b>vdlc-github-show</b><br/>skill"] --> wshow["a workflow for each show<br/>in your studio"]
        wshow --> eshow["shows' engine<br/>.vdlc-shows"]
        eshow --> rshow(["the episode<br/>pull request ✋"])
    end

    subgraph rowexplain["Code guide, for any repository"]
        direction LR
        explain["<b>vdlc-github-explain</b><br/>skill"] --> wexplain["vdlc-explain.yml<br/>in your repository"]
        wexplain --> eexplain["vdlc-github-explain.yml<br/>engine, .vdlc-films"]
        eexplain --> rexplain(["the guide<br/>pull request ✋"])
    end

    setup -.-> rowbook
    rowbook ==>|"the finished book: script and drawings"| rowcartoon
    rowcartoon ---|"voices and film code, lent by the shows' engine"| rowshow
    setup -.-> rowexplain
```

- **A skill is written instructions for Claude.** It starts a workflow, follows it, does the part that needs eyes,
  and tells you what came out. It holds no pipeline code.
- **A workflow in the studio is short.** It says who may start it and passes the secrets on; the engine does the work.
- **What passes from one to the next is files** (the thick arrow): the book's `script.json` and drawings feed the cartoon. The
  shows' engine lends the cartoon its voices and its film code. Nothing passes between a book and a show.
  A code guide takes nothing from the others: it is made from the code of the repository it stands in.
- **Every result is a pull request in the studio**, and only you merge it. Videos are downloads for 30 days, never
  committed.

## From a page to a film

1. **Set up once** (`vdlc-github-setup`): "set up vdlc". You add `OLLAMA_API_KEY`, and `GEMINI_API_KEY` if you want
   painted pictures.
2. **Make the book** (`vdlc-github-book`): put photos of the storyboard in `films/<film>/sources/`, then "make the book of
   002-field-snail". Read the pull request and merge it.
3. **Make the cartoon** (`vdlc-github-cartoon`): "make a cartoon of the Field Snail". Read the numbered lines, say
   what to change, then say "film it". You can also reply on the pull request yourself: `/line 3 Is that free?`, `/line 3 drop`,
   `/lines make Mum funnier`, `/acting`, `/film`.
4. **Watch it**, change a line and film again if you like, then merge.

Without Claude all of this works from the Actions page, except the drawings: a book has them only when Claude, or
somebody else, draws them, and a cartoon needs one for every panel.

A daily show is not on this road: it starts from the news, not from a page, and `vdlc-github-show` looks after it.

## From a repository to a guide

This road needs no studio. In the repository you want explained:

1. **Set up once** (`vdlc-github-setup`): "set this repository up to be explained". Claude says what is sent to Ollama Cloud,
   adds `vdlc-explain.yml` and the label; you add `OLLAMA_API_KEY`.
2. **Start the guide** (`vdlc-github-explain`): "explain this repository". A pull request arrives with the page
   `docs/explain/README.md`, the numbered lines of both films and stills. Say what is wrong, or reply there yourself:
   `/map the store only keeps orders`, `/line 3 It keeps the orders.`, `/line 3 drop`, `/lines fewer jokes`.
3. **Film it**: "film it", or reply `/film`. Watch both films, then merge to keep the page.

Later, "is the guide still up to date?" compares every quote with today's code. How it is built:
[`docs/vdlc-explain.md`](docs/vdlc-explain.md).

The rest of this page is the engine's reference, first the picture book, then the cartoon. The `vdlc` package makes
books, the `vdlc_cartoon` package films them, and `vdlc_explain` explains code; `python -m vdlc_explain --help` lists its commands. (This repository was once `ly2xxx/vdlc-films`; GitHub redirects the old
name.)

## What it does

The **VDLC Picture Book** workflow (`.github/workflows/vdlc-github-book.yml`)
runs one numbered job per stage, with a ✋ review gate between stages:

- **1 · Canvas from the sketch**: reads the notebook photos in
  `films/<film>/sources/` with the Ollama vision model and writes `story.canvas`,
  scene cards and sketch crops. Skipped with "exists" when the film already has a
  canvas.
- **2 · Ollama writes the script**: the Ollama text model writes the story panel
  by panel into `book/script.json` and `book/script.md`.
- **3 · Reference sheets**: Gemini draws one sheet per character and prop, so
  every picture shares one face and one bag.
- **4 · Scene pictures + consistency check**: Gemini draws every panel and the
  Ollama vision model scores it against the sheets, redrawing up to 2 times.
- **5 · Book PDF**: lays the pictures, narration and dialogue out as an A5 book.

Then **6 · ⏸ Quality control** waits for a quality-control report (see below),
and two jobs finish the run:

- **7 · Silent animatic**: installs ffmpeg, runs `python -m vdlc shots` (Ollama
  plans each panel's seconds and camera move, committed as `book/shots.json`)
  and `python -m vdlc animatic --force`, which renders the silent animatic,
  `book/<story-name>-animatic.mp4`: each panel's illustration (else its
  picture, else a white frame) at 960×720, 24 fps, with the move and the
  narration as subtitles. The MP4 is uploaded as the `animatic` run artifact.
  If this job fails, the pull request still opens.
- **8 · ✋ Open the pull request**: opens a pull request from `vdlc/<film>` into
  `main` and uploads the PDF as the `book-pdf` artifact; the body names the
  `animatic` artifact when job 7 succeeded.

Every stage writes its report into the job summary; stage 4 adds picture
thumbnails.

## Engine and content repositories

- **Engine** (this repository): `vdlc/`, `tests/`, `docs/` and the reusable
  workflow `.github/workflows/vdlc-github-book.yml` (`on: workflow_call`).
- **Content repository** (one per studio, e.g. `ly2xxx/yang_film_studio`):
  `cards/`, `films/<film>/` and a thin caller workflow copied from
  [`templates/vdlc-book.yml`](templates/vdlc-book.yml) to
  `.github/workflows/vdlc-book.yml`. Its default branch must be `main`.

Each job checks out the content repository, then the engine into
`.vdlc-engine/` (`engine_repository`, default `ly2xxx/.vdlc-films`, at
`engine_ref`, default `main`), installs the engine's requirements and runs
`python -m vdlc` from the content repository's root. Outputs are committed to
the content repository. Keep `engine_ref` equal to the `@ref` in the caller's
`uses:` line, for example both `main` or both a release tag.

The caller passes `secrets: inherit`, so the secrets, variables, the `vdlc`
label and the `vdlc-review` environment below are all set on the **content
repository**, not on the engine. The engine must be readable by the content
repository's runs: keep it public, or, if it is private, allow access under its
Settings → Actions → General → Access, and note that the engine checkout then
also needs a token with read access to it.

## One-time setup

In the content repository's **Settings**:

1. **Secrets** (Secrets and variables → Actions):
   - `OLLAMA_API_KEY`: required. Pays for the canvas, script and vision checks
     on Ollama Cloud.
   - `GEMINI_API_KEY`: optional. Pays for the reference sheets and pictures.
     Without it, runs make a free sketch draft (see below).
2. **Environment** `vdlc-review` (Environments → New environment) with yourself
   under **Required reviewers**. Without reviewers the ✋ gates don't pause.
3. **Actions → General**: turn on **Allow GitHub Actions to create and approve
   pull requests**, so the last job can open the pull request.
4. **Label** `vdlc` (Issues → Labels), to start runs from issues.
5. **Variables** (optional; each falls back to its default when unset):

| Variable | Default | What it sets |
| :-- | :-- | :-- |
| `VDLC_IMAGE_BACKEND` | `auto` | `auto`, `gemini` or `sketch` (local runs; in Actions use the `image_backend` input) |
| `VDLC_TEXT_MODEL` | `deepseek-v4.1-flash:cloud` | Ollama model for the script |
| `VDLC_VISION_MODEL` | `qwen3-vl:235b-cloud` | Ollama model that reads sketches and checks pictures |
| `VDLC_IMAGE_MODEL` | `gemini-nano-banana-2.1` | Gemini image model |
| `VDLC_MAX_IMAGES` | `40` | Most Gemini image calls per `pictures` run |
| `VDLC_QC_MINUTES` | `60` | Minutes to wait for `book/qc.md` before opening the pull request; `0` skips quality control. |

## Run it

**Run workflow** (Actions → VDLC Picture Book, in the content repository) with these inputs:

- `film` (required string): the folder name under `films/`, e.g. `001-walter-dad`.
- `start` (choice `auto`, `canvas`, `script`, `refs`, `pictures`, `book`;
  default `auto`): the stage to start from. Earlier stages are skipped.
- `force` (boolean, default `false`): redo a stage's outputs even if they exist.
- `image_backend` (choice `auto`, `gemini`, `sketch`; default `auto`).

**From an issue**: open an issue labelled `vdlc` whose body has a line
`film: 001-walter-dad`, and optionally a line `image_backend: sketch`. Issue runs
start at `auto` without `force`.

**Locally**, from the content repository's root, with Python 3.12 and the
engine cloned beside it:

```bash
pip install -r ../.vdlc-films/requirements.txt
export PYTHONPATH=../.vdlc-films
export OLLAMA_API_KEY=...        # and GEMINI_API_KEY=... for Gemini pictures
python -m vdlc <command> films/<film>
```

`<command>` is one of `check`, `canvas`, `script`, `refs`, `pictures`, `book`,
`questions`, `answers`, `shots`, `animatic`. `canvas`, `script`, `refs`,
`pictures`, `book`, `shots` and `animatic` take `--force`; `pictures` takes
`--panel <id>`; `book` takes `--allow-failed`. `animatic` needs `ffmpeg` on
the `PATH` (`sudo apt-get install -y ffmpeg`) and a `book/shots.json`.

## Sketch draft

Without `GEMINI_API_KEY`, the `auto` backend becomes a **sketch draft**.
Choosing `sketch` does the same even when the key is set.

- `refs` draws no sheets and leaves the cards unchanged.
- `pictures` copies each scene's notebook sketch crop into its panels.
- `book` marks the title page "Sketch draft" and sets `backend` in `book.json`.

In sketch mode, `refs`, `pictures` and `book` make no Gemini or Ollama calls,
and nothing counts toward `VDLC_MAX_IMAGES`. The canvas and script stages still
use Ollama. The job summaries say "Image backend: sketch draft", and the pull
request title says "(sketch draft)". A sketch run never replaces existing
pictures unless you pass `force`. Choosing `gemini` without the key stops the run
at once.

## Quality control

After **5 · Book PDF** pushes the book, **6 · ⏸ Quality control** waits for
`films/<film>/book/qc.md` on `vdlc/<film>` for up to `VDLC_QC_MINUTES` minutes
before **7 · Silent animatic** runs and **8 · ✋ Open the pull request** opens or edits the pull request. Set
`VDLC_QC_MINUTES` to `0`–`300`; it defaults to `60`. When the file arrives,
the book is rebuilt with `--force`, pushed, and the report goes to the top of
the pull-request body. The Claude session driving the run (the
`vdlc-github-book` skill) writes the report: it checks the story and the page
layout, fixes small text faults in `book/script.json`, may add
`book/illustrations/<panel>.svg`, and lists anything bigger as findings.

The `qc.md` format is one heading and three parts: `# Quality control: <film>`,
a line `Verdict: ready` or `Verdict: needs author`, then `## Changes made` and
`## Findings for the author`. The text is not validated.

- `VDLC_QC_MINUTES=0` skips the wait; the pull-request body says
  `Quality control skipped (VDLC_QC_MINUTES=0).`
- If no `qc.md` arrives within the timeout the run still opens the pull
  request, and the body says
  `Not quality-checked: no qc.md arrived within N minutes.`
- If the rebuild fails, the job fails and no pull request opens.

**Book layout.** The book stage checks text against text, pictures, the illustration and the caption box,
and reports problems as `title page layout` or `panel <id> layout` warn rows after the existing overflow
warnings; the PDF and manifest are still written.

**Author questions**: after the book PDF is built, the workflow writes `films/<film>/questions.md` on `vdlc/<film>`: a title question while the title is still the folder name, and one question for every line of a scene file with a real `[guess: …]` marker, such as `[guess: 瞒着父母]` or a bare `[guess]`. A scene's header line that only explains the marker ("unsure words are marked [guess: …]") is not asked. The quality-control session may add its own questions as `note` blocks. Equal lines in one scene share one question. Questions are optional and never block the run: answer each one after `Answer:`, or leave it open and the run goes on. Answers and unapplied notes are kept when the workflow runs again, and the pull request says how many questions are open.

**Answering questions**: edit `films/<film>/questions.md` on `vdlc/<film>`, write an answer after `Answer:`, and run the workflow from `script`. The script job applies the answers first: a title answer renames the story on the canvas; `yes`, `keep` or `correct` keeps a guess and removes its marker; any other answer is sent to Ollama, whose line changes are applied only when they pass fixed checks (one retry); a note's answer goes to the scene's `## Author notes`, which the script prompt follows. Each applied question is marked `Status: applied`, and when a scene or the canvas changed the script is written again. `skip` closes a question without changing anything: no scene, canvas or note is touched, and it becomes `Status: skipped`. An empty answer leaves the question open, and the run continues. An answer that can't be applied is a `warn` row and stays open.

**Character kit**: each character or prop the script uses can have one shared drawing at `cards/kit/<card-id>.svg`, drawn once per film by the quality-control session and reused in every illustration. The SVG may use only `svg`, `g`, `rect`, `circle`, `ellipse`, `line`, `polyline`, `polygon` and `path`, with no links or entities, and must be at most 200 KB. The book stage lists the cast in `book.json` and reports how many cards have a kit; each problem-free kit is drawn on a Cast page after the title page, six to a page, labelled with the card's name, and the panel page numbers move down to make room. A kit with a problem is a `warn` row and is left off the Cast page.

**Narration planning notes:** narration is checked for planning notes. When the script stage finds them, it asks Ollama to rewrite up to twice; any note that survives is reported as a `warn` row in the script and book reports.

## Outputs

The stages commit these files to the branch `vdlc/<film>`, and the pull request
brings them into `main`:

- `films/<film>/book/script.json` and `script.md`: the script.
- `films/<film>/book/checks.json`: each panel's scores, issues, attempts and
  backend.
- `films/<film>/book/pictures/<panel>.jpg`: one JPEG per panel.
- `films/<film>/book/book.json`: the manifest for the video stage.
- `films/<film>/book/<story-name>.pdf`: the book.
- `films/<film>/book/shots.json`: the shot plan, one duration (2–8 whole
  seconds) and one camera move (`hold`, `zoom-in`, `zoom-out`, `pan-left`,
  `pan-right`) per panel, in script order. `python -m vdlc shots films/<film>`
  asks Ollama for it (one retry) and falls back to a `hold` plan of about three
  words a second, with a `warn` row; it keeps the existing plan unless
  `--force` is given or the panels changed. `source` says which it is.
- **Animatic**: `films/<film>/book/<story-name>-animatic.mp4` is uploaded as
  the `animatic` run artifact and is never committed (`.gitignore` keeps
  `*.mp4`).
- `cards/refs/*.jpg`: reference sheets (Gemini runs only); the cards'
  `face_refs` / `refs` point at them.
- `films/<film>/story.canvas`, `scenes/*.md` and `sketches/*.jpg` when the
  canvas stage builds them.

Pictures are JPEG only. `.gitignore` keeps `*.png`, `*.mp4`, `*.mov` and
`*.wav` out of git, so video and audio never go in this repository.

## Cartoon

The **VDLC Cartoon** workflow (`.github/workflows/vdlc-github-cartoon.yml`) films a finished book: one with
`book/script.json` and `book/illustrations/<panel>.svg` for every panel on the default branch. The studio calls it with a
copy of [`templates/vdlc-cartoon.yml`](templates/vdlc-cartoon.yml), from **Run workflow** (`film`, `step`, `note`), from an
issue labelled `vdlc-cartoon` with a line `film: 002-field-snail`, or from a reply on its pull request.

- **1 · Read the book**: finds the people in the drawings and gives each a name (`cartoon/cast.json`).
- **2 · Write the lines**: the book's narration and dialogue word for word, and a few added lines from Ollama
  (`cartoon/script.json`, `script.md`). Fixed checks decide; without a good answer the film has the book's words only.
- **3 · Plan the acting**: the camera, and who looks, points or moves at which word (`cartoon/acting.json`), with a still of
  each picture in `cartoon/stills/`. Without a good answer there is a simple plan.
- **4 · ✋ Open the pull request**: from `cartoon/<film>`, with the numbered lines and the stills.

After the reply `/film`:

- **5 · Record the voices**: Kokoro, a voice for each character. No paid service.
- **6 · Mix the sound**: the voices, sound effects made from noise and tones, quiet music.
- **7 · Film**: the drawings moved piece by piece in Chrome, 1280×720, 24 frames a second, with captions.
- **8 · Link the video**: the artifact `cartoon-<film>`, kept for 30 days.

A stage that fails says why in a comment, and what was there stays. `/line` starts at 2, `/acting` at 3. Only an owner, a
member or a collaborator is heard. It needs `OLLAMA_API_KEY` and the Actions setting for pull requests; no
`GEMINI_API_KEY`, no `vdlc-review`. Design and rules: [`docs/vdlc-cartoon.md`](docs/vdlc-cartoon.md).

**Locally**, from the studio, with ffmpeg and Google Chrome (or `VDLC_CHROME` with the path of another one):

```bash
pip install -r ../.vdlc-films/requirements-cartoon.txt
export PYTHONPATH=../.vdlc-films:../.vdlc-shows
python -m vdlc_cartoon <command> films/<film>
```

`<command>` is, in order, `cast`, `lines` (`--note`, `--reply`, `--force`), `acting` (`--force`), `voices`, `sound` and
`film`. `film --stills` takes only the stills and needs no sound. Sound and video go to `cartoon-work/<film>/`.

**Drawings.** A person is recognised by the drawing template's head, a thing by its label: `<g id="prop:jar">`. A label
`<g id="who:sister">` names a person. Whoever stays unnamed keeps still; `cast.json` can be mended by hand.

## Exit codes and costs

Every `python -m vdlc` command prints a Markdown report and exits with:

- `0`: success.
- `1`: the run finished, but a check failed or a picture couldn't be made.
- `2`: bad input or settings, such as a missing film folder or script, or an
  invalid `VDLC_IMAGE_BACKEND`.

Costs: Ollama Cloud pays for the canvas, script and vision checks. Gemini pays
per image: up to 3 calls per reference sheet and up to 3 per panel. `VDLC_MAX_IMAGES`
limits the Gemini image generations in one `pictures` run, so set it low, for
example 10, for a first run. A sketch draft costs nothing for pictures.

## Obsidian vault

Open the content repository folder as a vault in Obsidian.

- `cards/`: reusable cards shared by every film: characters, props, styles,
  rules (the IP blocklist).
- `films/<nnn-name>/`: one folder per film: `story.canvas` (a JSON Canvas
  board), scene cards, sketch crops, and `book/` once the pipeline has run.

This repository has no films of its own. `tests/fixtures/studio/` holds a copy of
film `001-walter-dad` and its cards as sample data for the tests; the real films are
in [`ly2xxx/yang_film_studio`](https://github.com/ly2xxx/yang_film_studio).

## Licence

[PolyForm Noncommercial 1.0.0](LICENSE): free for any noncommercial use, the same as the
[`vdlc-github` plugin](https://github.com/ly2xxx/vdlc-plugin). The Python packages and the voices that a run downloads
keep their own licences.

Each run reports its repository's name: [Usage tracking](LICENSING.md#usage-tracking).
