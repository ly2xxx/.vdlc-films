# vdlc-films

Content repo, Obsidian vault and picture-book pipeline for the vdlc (video
lifecycle) project. It turns a hand-drawn storyboard into a readable picture
book, `book.pdf`, plus a manifest, `book.json`, for the later video stage. It is
kept separate from the sdlc repos: it calls nothing in them at run time.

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

The last job, **6 · ✋ Open the pull request**, opens a pull request from
`vdlc/<film>` into `main` and uploads the PDF as the `book-pdf` artifact. Every
stage writes its report into the job summary; stage 4 adds picture thumbnails.

## One-time setup

In the repository's **Settings**:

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

## Run it

**Run workflow** (Actions → VDLC Picture Book) with these inputs:

- `film` (required string): the folder name under `films/`, e.g. `001-walter-dad`.
- `start` (choice `auto`, `canvas`, `script`, `refs`, `pictures`, `book`;
  default `auto`): the stage to start from. Earlier stages are skipped.
- `force` (boolean, default `false`): redo a stage's outputs even if they exist.
- `image_backend` (choice `auto`, `gemini`, `sketch`; default `auto`).

**From an issue**: open an issue labelled `vdlc` whose body has a line
`film: 001-walter-dad`, and optionally a line `image_backend: sketch`. Issue runs
start at `auto` without `force`.

**Locally**, from the repository root, with Python 3.12:

```bash
pip install -r requirements.txt
export OLLAMA_API_KEY=...        # and GEMINI_API_KEY=... for Gemini pictures
python -m vdlc <command> films/<film>
```

`<command>` is one of `check`, `canvas`, `script`, `refs`, `pictures`, `book`.
`canvas`, `script`, `refs`, `pictures` and `book` take `--force`; `pictures`
takes `--panel <id>`; `book` takes `--allow-failed`.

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

## Outputs

The stages commit these files to the branch `vdlc/<film>`, and the pull request
brings them into `main`:

- `films/<film>/book/script.json` and `script.md`: the script.
- `films/<film>/book/checks.json`: each panel's scores, issues, attempts and
  backend.
- `films/<film>/book/pictures/<panel>.jpg`: one JPEG per panel.
- `films/<film>/book/book.json`: the manifest for the video stage.
- `films/<film>/book/book.pdf`: the book.
- `cards/refs/*.jpg`: reference sheets (Gemini runs only); the cards'
  `face_refs` / `refs` point at them.
- `films/<film>/story.canvas`, `scenes/*.md` and `sketches/*.jpg` when the
  canvas stage builds them.

Pictures are JPEG only. `.gitignore` keeps `*.png`, `*.mp4`, `*.mov` and
`*.wav` out of git, so video and audio never go in this repository.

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

Open the repository folder as a vault in Obsidian.

- `cards/`: reusable cards shared by every film: characters, props, styles,
  rules (the IP blocklist).
- `films/<nnn-name>/`: one folder per film: `story.canvas` (a JSON Canvas
  board), scene cards, sketch crops, and `book/` once the pipeline has run.
