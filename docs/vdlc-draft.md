# VDLC sketch draft, README and plugin

Three improvements Yang agreed on Dec 20, 2026, after the picture-book epic
(`docs/vdlc-book.md`). With no `GEMINI_API_KEY`, the picture book is built as a
free **sketch draft** from the film's notebook sketch crops, with no paid image
calls. The repository gets a README that tells a new person how to set it up and
run it. A Claude plugin, `vdlc-github`, starts and watches runs from Claude.
Pieces 1 and 2 are SDLC features in this repository, in order. Piece 3 lives in
a new repository, `ly2xxx/vdlc-github`, and is built outside the pipeline. Each
piece builds on the code the earlier ones merged: extend those files, never
redesign them.

## Rules for every piece

- **Extend, don't redesign**: every rule in `docs/vdlc-book.md#rules-for-every-piece`
  still holds (package `vdlc/`, report and exit codes 0/1/2, prompt lint, files
  only inside the repo, JPEG quality 85, "exists" unless `--force`).
- **Backends**: an image backend is `gemini` or `sketch`. The setting is
  `VDLC_IMAGE_BACKEND`: `auto` (default), `gemini` or `sketch`. `auto` means
  `gemini` when `GEMINI_API_KEY` is set and not empty, otherwise `sketch`.
  `gemini` with no key is bad input (exit 2, message names `GEMINI_API_KEY`).
  Any other value is bad input (exit 2).
- **Sketch backend makes no model calls** in `refs`, `pictures` and `book`:
  no Gemini call, no Ollama call, and it does not count toward
  `VDLC_MAX_IMAGES`. It never draws, edits or describes pictures with any model,
  Claude included. The `canvas` and `script` stages are unchanged and still use
  Ollama.
- **Nothing a person wrote changes** in sketch mode: card files and scene files
  stay byte-identical; sketch crops are read, never written.
- **Tests**: pytest in `tests/`, one file per module, no network, no keys; use
  the `vault` fixture in `tests/conftest.py`. Set or clear `GEMINI_API_KEY` and
  `VDLC_IMAGE_BACKEND` with `monkeypatch`. Every existing test keeps passing:
  tests that expect Gemini calls set `GEMINI_API_KEY` (or the backend) first.
- **Never in scope**: Claude-drawn SVG pictures, an `ANTHROPIC_API_KEY`, video,
  moving the workflow into a reusable workflow, any call to an sdlc repository.

## Facts the plan must not guess

Read from the code on 2026-12-20. Use these exactly.

- `vdlc/config.py`: frozen dataclass `Config(text_model, vision_model,
  image_model, ollama_host, ollama_api_key, gemini_api_key)`; `load_config()`
  reads the environment and never raises.
- `vdlc/__main__.py` `main(argv)` turns `FileNotFoundError`,
  `CanvasInputError`, `RefsInputError`, `PicturesInputError`, `BookInputError`
  into a one-row `Report("VDLC")` with status `fail`, item `input`, and exit 2.
- `vdlc/refs.py` `refs_film(film_path, force=False, image_post_json=None,
  vision_post_json=None) -> (Report, bool)`: reads `book/script.json` with
  `read_script(film)`, picks cards with `build_plan(film, script, force, terms)
  -> (plans, skipped, exists)`, then calls `generate` and `chat` per plan.
- `vdlc/pictures.py` `pictures_film(film_path, force=False, panel=None,
  image_post_json=None, vision_post_json=None)`. `_read_panels(film) ->
  [(scene_id, panel)]`. `_build_contexts` raises `PicturesInputError` when a
  card has no sheet (`_usable_sheet_paths`), so sketch mode must not call it.
  `_write_checks(film, checks)` writes `book/checks.json` (sorted keys,
  indent 2). An entry is `{scores, issues, attempts, passed}`.
- A panel's scene: `script.json` scene key `scene` equals `Scene.scene` in
  `film.scenes` (e.g. `"2A"`). `Scene.sketch` is a path relative to the scene
  file (`../sketches/s2a-commute.jpg`), so the file is
  `scene.path.parent / scene.sketch`. Film 001's six crops are landscape JPEGs,
  1000 px wide, 197–957 px high.
- `vdlc/book.py`: `_check_ok(check)` is true when `check["passed"] is True`;
  `_write_pdf(title, logline, manifest, film_path)` draws the title page at
  `height - 120` (title, 24 pt) and the logline at `height - 150` (12 pt), and
  fits each picture into `text_width` x 300 pt, whatever its shape.
- `.github/workflows/vdlc-github-book.yml`: top-level `env` sets
  `OLLAMA_API_KEY`, `GEMINI_API_KEY` from secrets and `VDLC_TEXT_MODEL`,
  `VDLC_VISION_MODEL`, `VDLC_IMAGE_MODEL`, `VDLC_MAX_IMAGES` from `vars` with
  defaults. `resolve` has outputs `film`, `start`, `force`, set in step
  `resolve`. The last job runs `gh pr create ... --title "VDLC Picture Book:
  $FILM"`. `tests/test_workflow.py` pins job names, `needs`, environments and
  the gate conditions: keep them.
- `README.md` today has 9 lines and says "No video, audio or full-size images
  go in git", which is wrong: the workflow commits `book/pictures/*.jpg`,
  `cards/refs/*.jpg` and `book/book.pdf`. `.gitignore` blocks `*.png`, `*.mp4`,
  `*.mov`, `*.wav`.

## Done

- Piece 1 (PR 61): `vdlc/config.py`: `ConfigError`, `Config.image_backend`,
  `resolve_backend(cfg)`; `main` maps `ConfigError` to exit 2. `refs_film`,
  `pictures_film` and `book_film` call `resolve_backend` first (bad setting →
  exit 2). `vdlc/pictures.py`: `_read_checks`, `_sketch_note`, `_scene_for`,
  `_sketch_source(film, scene_id) -> Path | None`, `_save_sketch_jpeg(source,
  target)`, `_sketch_entry()`, `_existing_entry()`, `_failed_sketch_entry(scene_id)`,
  `_pictures_sketch(film, cfg, panels, force, panel)`; kept pictures report status
  `exists`. Gemini entries carry `"backend": "gemini"`. `vdlc/book.py`:
  `_check_backend(check)`, `_manifest_backend(script, checks)`; `book.json` has
  top-level `backend`. `tests/conftest.py` autouse fixture `_default_gemini_key`
  sets `GEMINI_API_KEY=test-key` for every test. 230 tests.
- Piece 2 (PR 68): workflow input `image_backend` (auto|gemini|sketch) and an
  optional issue line `image_backend: <value>`; `resolve` output `backend` and a
  summary line "Image backend: sketch draft (no GEMINI_API_KEY)" / "Image
  backend: Gemini"; jobs `refs`, `pictures`, `book` get `VDLC_IMAGE_BACKEND`;
  sketch PR title "VDLC Picture Book (sketch draft): $FILM". README rewritten
  (`tests/test_readme.py`). Unreadable sketch fails only its panel; `existing`
  counts as `gemini` in `book.json`. 256 tests.
- Piece 3 (ly2xxx/vdlc-plugin PR 1; the repo is named `vdlc-plugin`, the plugin
  `vdlc-github`): marketplace `vdlc`, skills `vdlc-github-book` and
  `vdlc-github-setup`, `tests/test_manifest.py` and CI. Install with
  `/plugin marketplace add ly2xxx/vdlc-plugin`, `/plugin install vdlc-github@vdlc`.
- Fixed in piece 2: piece 1's review gaps: a non-empty
  but unreadable sketch makes `_save_sketch_jpeg` raise `PIL.UnidentifiedImageError`
  (a crash, not a failed panel); `_manifest_backend` counts `existing` as
  neither gemini nor sketch, so a book of only kept pictures says "mixed".

## Piece 1: Sketch-draft backend

With no `GEMINI_API_KEY`, `refs`, `pictures` and `book` still produce a
readable `book.pdf`, built from the scene sketch crops, at no image cost.

- `vdlc/config.py`: `Config` gains `image_backend: str` from
  `VDLC_IMAGE_BACKEND` (default `"auto"`, lower-cased, stripped). New
  `ConfigError(ValueError)` and `resolve_backend(cfg) -> "gemini" | "sketch"`
  (rules above; raises `ConfigError`). `main` adds `ConfigError` to the
  exit-2 list.
- `refs` in sketch mode: one `warn` row `backend` "sketch draft: no
  GEMINI_API_KEY, no reference sheets" (or "sketch draft: VDLC_IMAGE_BACKEND=sketch"
  when set on purpose), then one `ok` row per selected card, note
  "sketch draft: no sheet". No `generate`/`chat` call, cards unchanged,
  returns clean. Still needs `book/script.json` (missing → exit 2 as today).
- `pictures` in sketch mode, per panel in script order: source = its scene's
  sketch file. Save it to `book/pictures/<panel-id>.jpg` as RGB JPEG q85,
  keeping its shape, scaled down so the longer side is at most 1536 px (never
  up). Panels of one scene share that scene's crop. An existing picture is kept
  unless `--force` or `--panel` names it (same rule as today). Entry:
  `{"scores": {}, "issues": [], "attempts": 0, "passed": true, "backend": "sketch"}`;
  a kept picture keeps its previous `checks.json` entry when there is one,
  otherwise gets `"backend": "existing"`, passed true. A scene with no sketch, or
  a missing file: that panel fails (`passed` false, issue "no sketch for scene
  <id>") and the command exits 1. Report: the `backend` warn row, then
  `ok panel <id>` "sketch draft from <repo-relative crop path>".
- `pictures` in gemini mode: unchanged, except every entry also has
  `"backend": "gemini"`.
- `book`: `book.json` gains top-level `"backend"`: `"gemini"` when every page's
  check has backend `gemini`, `"sketch"` when every one is `sketch`, otherwise
  `"mixed"` (missing key counts as `gemini`, for books built before this piece).
  When it is not `gemini`, the title page also says "Sketch draft: pictures
  are the notebook sketches" (11 pt, at `height - 180`), and the report adds a
  `warn` row `backend` with the value.
- Tests: `tests/test_config.py` (auto with and without key, explicit values,
  bad value, gemini without key); `tests/test_refs.py` (sketch: no fake called,
  cards byte-identical); `tests/test_pictures.py` (sketch: one JPEG per panel,
  size ≤ 1536, entries, missing sketch → exit 1, existing kept, no fake called);
  `tests/test_book.py` (backend value for all-sketch, mixed and old entries;
  draft line on the title page); `tests/test_main.py` (bad backend → exit 2).

## Piece 2: Workflow backend and README

A run without the Gemini secret finishes as a sketch draft, says so in every
summary and the pull request, and the README explains setup and use.

- Workflow input `image_backend` (choice `auto`, `gemini`, `sketch`; default
  `auto`). Issue runs read an optional body line `image_backend: <value>`,
  else `auto`. `resolve` resolves it like `resolve_backend`
  (reading `GEMINI_API_KEY` from env), fails with a message for `gemini` with no
  key, adds output `backend` (`gemini`|`sketch`), and adds one summary line:
  "Image backend: sketch draft (no GEMINI_API_KEY)" / "Image backend: Gemini".
- The `refs`, `pictures` and `book` jobs set `VDLC_IMAGE_BACKEND:
  ${{ needs.resolve.outputs.backend }}` in their job `env`. Job names, `needs`,
  gates and conditions do not change.
- The last job's pull request title is "VDLC Picture Book (sketch draft):
  $FILM" when the backend is `sketch`, and its body says the pictures are the
  notebook sketches.
- `README.md`, rewritten with these `##` headings in this order: "What it does"
  (stage list matching the job names, one line each), "One-time setup" (secrets
  `OLLAMA_API_KEY` required and `GEMINI_API_KEY` optional, the `vdlc-review`
  environment with required reviewers, "Allow GitHub Actions to create and
  approve pull requests", the `vdlc` label, every `VDLC_*` variable with its
  default), "Run it" (Run workflow with its inputs, an issue labelled `vdlc`
  with a `film:` line, and the local `python -m vdlc <command> films/<film>`
  commands), "Sketch draft" (what happens with no Gemini key), "Outputs" (each
  file under `films/<film>/book/` and `cards/refs/`, which are committed, and
  that `*.png`, video and audio are not), "Exit codes and costs" (0/1/2,
  `VDLC_MAX_IMAGES`), "Obsidian vault" (open the repo folder; `cards/`,
  `films/`). Drop the wrong "no full-size images" sentence.
- Fix piece 1's gaps: in `_pictures_sketch`, an exception from
  `_save_sketch_jpeg` (`OSError`, which includes `PIL.UnidentifiedImageError`)
  fails that panel with issue "unreadable sketch for scene <id>", `passed`
  false, `backend` `sketch`, and the run goes on to the next panel (exit 1).
  In `_manifest_backend`, `existing` counts as `gemini`. Tests in
  `tests/test_pictures.py` (a non-image `.jpg` sketch) and `tests/test_book.py`
  (all-`existing` → `gemini`; `existing` + `sketch` → `mixed`).
- Tests in `tests/test_workflow.py`: the input and its options; `resolve` has
  output `backend`; the three jobs pass it; the PR title text; a new
  `tests/test_readme.py`: the headings in order, and every secret and
  `VDLC_*` name in the workflow's `env` appears in README.md.

## Piece 3: vdlc-github plugin (outside the pipeline)

A Claude plugin in a new repository, `ly2xxx/vdlc-github`, laid out like
`ly2xxx/sdlc-github`, built by Claude directly and reviewed as one pull request.

- `.claude-plugin/marketplace.json` (marketplace name `vdlc`, so it does not
  clash with the `ly2xxx` marketplace), `plugins/vdlc-github/.claude-plugin/plugin.json`,
  README, LICENSE matching sdlc-github's.
- Skill `vdlc-github-book`: start a run on a films repo (an issue labelled
  `vdlc` with `film:` and optional `image_backend:` lines, or a workflow
  dispatch), follow its jobs, tell the user when a ✋ gate waits (with the run
  link), report the summary rows, thumbnails and the `book-pdf` artifact, and
  say plainly when the run is a sketch draft.
- Skill `vdlc-github-setup`: check a films repo for the workflow, the `vdlc`
  label and the `requirements.txt`; list the steps only the user can do
  (secrets, `vdlc-review` environment, the Actions PR setting) with links.
- CI: a workflow that checks the JSON manifests parse and each `SKILL.md` has
  `name` and `description` front matter.
- Nothing in it calls an sdlc repository.
