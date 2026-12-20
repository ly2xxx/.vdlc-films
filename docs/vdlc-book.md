# VDLC picture book

A stepped GitHub Actions workflow, `vdlc-github-book.yml`, that turns a film folder
into a readable picture book: a photo of a hand-drawn storyboard becomes a
`story.canvas` (only when the film has none), the canvas becomes a script, the
script becomes scene pictures with the same face, bag and style in every picture,
and the pictures and words become `book.pdf` plus `book.json`, the input of the
later vision-LLM video stage. Ollama Cloud does all routine work (reading
sketches, writing, prompting, checking pictures); a paid image model only draws.
It is built in 7 pieces, one SDLC feature each, in order. Each piece builds on the
code the earlier ones merged: extend those files, never redesign them.

## Rules for every piece

- **Code**: one Python package `vdlc/` at the repository root, run as
  `python -m vdlc <command> films/<film>`. Commands: `check`, `canvas`, `script`,
  `refs`, `pictures`, `book`. Each prints a Markdown report and appends it to the
  file named by `GITHUB_STEP_SUMMARY` when that is set; exit code 0 = passed,
  1 = failed, 2 = bad input. Dependencies go in `requirements.txt` (pinned
  `>=` the versions in Facts). Python 3.12.
- **Models**: every model name comes from an environment variable with a default
  in `vdlc/config.py`: `VDLC_TEXT_MODEL` (default `deepseek-v4.1-flash:cloud`),
  `VDLC_VISION_MODEL` (`qwen3-vl:235b-cloud`), `VDLC_IMAGE_MODEL`
  (`gemini-nano-banana-2.1`). Keys: `OLLAMA_API_KEY`, `OLLAMA_HOST` (default
  `https://ollama.com`), `GEMINI_API_KEY`. Never call any sdlc repository or
  gateway. Only `vdlc/gemini.py` calls the image model; everything else uses
  `vdlc/ollama.py`.
- **Prompts**: every prompt sent to a model passes `lint_prompt()` first (the
  `cards/rules/ip-blocklist.md` terms, case-insensitive); a hit fails the
  command with exit 1 and names the term.
- **Files**: stages read and write only inside the repository. Film outputs go
  under `films/<film>/book/`; reference sheets under `cards/refs/`. Pictures are
  JPEG, quality 85 (`.gitignore` blocks `*.png`; never change that). A stage whose
  output already exists skips with "exists" unless `--force` is passed.
- **Tests**: pytest, in `tests/`, one file per module (`tests/test_<module>.py`).
  No network, no keys: model calls go through an injectable `post_json(url,
  headers, body) -> dict` and tests pass a fake. Use `tmp_path` copies of
  `films/001-walter-dad` and `cards/` as fixtures (`tests/conftest.py`,
  fixture `vault`).
- **Vault format**: existing cards, scene files and `story.canvas` must keep
  opening in Obsidian. Never rewrite a file a person wrote, except to add keys
  to front matter where a piece says so.
- **Never in scope**: video, audio, ArcFace or other local ML models, R2/S3
  upload, Kling/Veo/Flow, private-repo gates, changing the sdlc workflows.

## Facts the plan must not guess

Read from the code and docs on 2026-12-20. Use these exactly.

- Card front matter (`cards/**/*.md`, YAML between `---` lines): `type`
  (`character`|`prop`|`style`|`rules`), `id`; characters have
  `face_refs: []`, props `refs: []`, style `aspect: "9:16"`. The prompt text a
  card compiles into every shot is the first `> ` quote line under the heading
  `## Prompt text (compiled into every shot)` (character) or
  `## Style tokens (compiled into every shot)` (style); negative terms under
  `## Negative terms`. The prop card has no such heading: use its `| Form |`
  table rows (form, where, description).
- `cards/rules/ip-blocklist.md`: terms are `- ` bullets; one bullet can hold
  several terms separated by `, `.
- Scene files `films/<film>/scenes/*.md` front matter: `type: scene`, `film`,
  `scene` (string, e.g. `"2A"`), `title`, `layer`
  (`reality`|`daydream`|`title-card`), `order` (int), `character`,
  `prop`, `style` (wiki links `"[[id]]"`), `sketch` (path relative to the
  scene file), `status`. Body sections: `## Action`, `## Dialogue`,
  `## Ad slot` or `## Ad slots`.
- `films/<film>/story.canvas` is JSON Canvas: `{"nodes": [...], "edges": [...]}`;
  node types used: `text`, `file` (`file` = repo-relative path), `group`
  (`label`). Scene groups are 440×760 at `x = 520 * i`, `y = 0`; card nodes at
  `y = 1000`. Ids: `g-<scene>`, `sk-<scene>`, `sc-<scene>`, `card-<name>`.
- Ollama: `POST {OLLAMA_HOST}/api/chat`, header `Authorization: Bearer
  {OLLAMA_API_KEY}`, body `{"model", "messages": [{"role": "user", "content",
  "images": [<base64>]}], "stream": false, "format": "json"}`; the reply text is
  `response["message"]["content"]` (docs.ollama.com/api).
- Gemini image (ai.google.dev image-generation docs, Nov 2026): `POST
  https://generativelanguage.googleapis.com/v1beta/interactions`, header
  `x-goog-api-key`, body `{"model", "input": [{"type": "text", "text"},
  {"type": "image", "mime_type": "image/jpeg", "data": <base64>}, ...],
  "response_format": {"type": "image", "aspect_ratio": "9:16", "image_size":
  "1K"}}`. The image is the last block with `"type": "image"` inside
  `response["steps"][*]["content"]`; its base64 is `data`. Up to 4 character
  and 10 object reference images per call.
- Libraries: reportlab 5.1.3 (CJK text: `pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))`,
  no font file needed), PyYAML 6.0.5, Pillow 13.0.0 (checked by installing them).
- The SDLC test command is `python -m pytest -q`; `requirements.txt` is
  installed automatically before tests.

## Done

- Piece 1 (PR 8): package `vdlc/` with `config.load_config() -> Config`
  (`text_model`, `vision_model`, `image_model`, `ollama_host`,
  `ollama_api_key`, `gemini_api_key`); `lint.blocklist(root)`,
  `lint.lint_prompt(text, terms)`, `lint.BlockedTerm(term)` (`.term`);
  `report.Report(title)` with `.add(status, item, note)` (status `ok`|`warn`|`fail`),
  `.markdown()`, `.emit()`; `vault.load_film(path) -> Film` (`path`, `root`,
  `scenes`, `cards`, `canvas`, `.resolve_link(link)`), `Scene` (front matter
  fields plus `action`, `dialogue`, `ad_slots`, `prompt_text`, `body`, `path`),
  `Card` (`type`, `id`, `face_refs`, `refs`, `aspect`, `negative_terms`,
  `prompt_text`, `sections`, `path`); `ollama.chat(prompt, model, images=(),
  as_json=True, post_json=...)` and `ollama.post_json`;
  `__main__.build_parser()`, `main(argv)`, `check_film(film_path, root=None)
  -> (Report, bool)`. Tests: `tests/conftest.py` fixture `vault` (chdir into a
  `tmp_path` repo root), `tests/test_{config,lint,report,vault,main,ollama}.py`.
- Piece 2 (PR 15): `load_film` raises `FileNotFoundError` for a missing film
  folder or `scenes/` (`main` exits 2); `Card.negative_terms` also reads the
  `> ` quote; autouse fixture clears `GITHUB_STEP_SUMMARY`. `vdlc/canvas.py`:
  `CanvasInputError`, `SceneSpec`, `SceneRecord`, `slugify`, `scene_key`,
  `scene_basename(scene, title)` (scene files are
  `scenes/<scene_key>-<slug(title)>.md`), `request_page`, `parse_reply`,
  `crop_bbox`, `write_crop`, `write_scene`, `ensure_cards`, `build_canvas`,
  `canvas_film(film_path, force=False, post_json=None) -> (Report, bool)`.
  `main` catches `FileNotFoundError` and `CanvasInputError` → exit 2.
  Patch `vdlc.canvas.post_json` in tests. Pillow is in `requirements.txt`.
- Piece 3 (PR 23): `vdlc/script.py`: `ScriptValidationError`,
  `dialogue_lines(section)`, `extract_title_logline(canvas) -> (title, logline)`
  (film 001: `"001 walter-dad"`), `scene_cards(scene, film)`, `scene_prompt`,
  `validate_static_prompts`, `validate_panels`, `script_film(film_path,
  force=False, post_json=None)`; CLI `script`. `book/script.json` panel keys
  are exactly `id, narration, dialogue, shot, characters, props`; dialogue
  items `speaker, line, gloss`; props `id, form`. Patch `vdlc.script.post_json`
  in tests. Card front matter lines can carry a trailing `# comment`
  (`face_refs: []   # TODO ...` in `dad-v2`): edit the one line, keep the rest.
- Piece 4 (PR 30): `vdlc/gemini.py`: `GEMINI_URL`, `generate(prompt, refs,
  aspect, size, post_json=None) -> bytes` (`refs` = list of `(path, kind)`; last
  image block wins; `ValueError("no image")` when none). `vdlc/refs.py`:
  `RefsInputError`, `read_script(film)`, `selected_ids(script)`,
  `scene_style(film, scene_id) -> Card`, `style_prompts_for_card`, `prop_forms(card)`,
  `ref_values(card)`, `save_sheet_jpeg(raw, target)` (fit 1536x1024, JPEG q85),
  `refs_film(film_path, force=False, image_post_json=None, vision_post_json=None)`;
  CLI `refs`, `RefsInputError` → exit 2. Sheets live at `cards/refs/<id>.jpg`
  and the card's `face_refs`/`refs` holds `["cards/refs/<id>.jpg"]`, a path from
  the repo root (`film.root`). Tests patch `vdlc.refs.generate` and
  `vdlc.refs.chat`.
- Piece 5 (PR 37): `vdlc/pictures.py`: `PicturesInputError`, `PANEL_KEYS`,
  `SCORE_KEYS`, `VISION_PROMPT`, `PanelContext`,
  `pictures_film(film_path, force=False, panel=None, image_post_json=None,
  vision_post_json=None)`; CLI `pictures [--force] [--panel ID]`,
  `PicturesInputError` → exit 2. Pictures are `book/pictures/<panel-id>.jpg`;
  `book/checks.json` is `{panel-id: {scores: {face, prop, style, story},
  issues: [str], attempts: int, passed: bool}}` (sorted keys, indent 2). Tests
  patch `vdlc.pictures.generate` and `vdlc.pictures.chat`.
- Piece 6 (PR 42): `vdlc/book.py`: `BookInputError`, `book_film(film_path,
  force=False, allow_failed=False)`; CLI `book [--force] [--allow-failed]`,
  `BookInputError` → exit 2. Writes `book/book.pdf` (A5) and `book/book.json`
  only when every panel has a picture and a passed check (or
  `--allow-failed`). `reportlab>=5.1.3` is in `requirements.txt`.
- Piece 7 (PR 48): `.github/workflows/vdlc-github-book.yml` ("VDLC Picture
  Book"): `resolve` → five stage jobs and four `vdlc-review` gates, work on
  `vdlc/<film>`, PR into `main`, `book-pdf` artifact. Every job lists `resolve`
  in `needs`; a gate runs only when its stage passed or `start` skipped it and
  the previous gate passed. Tests: `tests/test_workflow.py` (simulates the job
  chain).
- Known gaps (not to fix unless a piece says so): a generated scene links only
  the first character and prop of its page; `canvas --force` runs `check` on the
  existing `story.canvas`, not the generated one; in `refs`, an exception
  from `generate` or `chat` (HTTP error, no image) stops the run with no summary.

## Piece 1: Vault loader and check

`python -m vdlc check films/001-walter-dad` reads the film and its cards and
reports what is there and what is broken.

- `vdlc/vault.py`: `load_film(path) -> Film` with `scenes` (sorted by `order`),
  `cards` by id, `canvas` (dict or `None`); `Scene`, `Card` dataclasses holding
  front matter, body sections and the compiled prompt text (Facts).
  `resolve_link("[[dad-v2]]") -> Card`.
- `vdlc/lint.py`: `blocklist(root) -> list[str]`, `lint_prompt(text, terms)`
  raising `BlockedTerm(term)`.
- `vdlc/report.py`: `Report` with `title`, `rows`, `add(status, item, note)`,
  `markdown()`, `emit()` (stdout + `GITHUB_STEP_SUMMARY`).
- `vdlc/config.py` (Rules), `vdlc/ollama.py`: `chat(prompt, images=(), model,
  as_json=True, post_json=...)`, which parses JSON replies and retries once on
  invalid JSON.
- `check` fails on: a scene link to a missing card, a missing sketch file, a
  canvas `file` node pointing to a missing file, a blocklisted term in any card
  prompt text. It warns on `[guess:` markers (count per scene).
- `vdlc/__main__.py` with argparse subcommands; later pieces add theirs.
- Tests: film 001 checks clean; a broken link, a missing file and a blocked term
  each fail with a named row; `chat` with a fake `post_json`.

## Piece 2: Canvas from a sketch photo

`python -m vdlc canvas films/<film>` builds `story.canvas`, scene files and
sketch crops from `films/<film>/sources/*.jpg` when the film has no canvas.

- Skips with "exists" when `story.canvas` exists (unless `--force`, which writes
  `story.generated.canvas` instead and never overwrites).
- Sends each source photo to `VDLC_VISION_MODEL` asking for JSON:
  `{title, logline, scenes: [{scene, title, layer, action: [..], dialogue: [..],
  transcription, guesses: [..], bbox: [x0, y0, x1, y1]}], characters: [{id, name,
  look}], props: [{id, forms}]}` (`bbox` normalised 0–1 on that photo).
- Writes `scenes/<scene-lowercase>-<slug>.md` in the Facts format, with
  unreadable text marked `[guess: …]`; crops `sketches/<same>.jpg` with Pillow
  (bbox clamped; no crop when bbox is missing or smaller than 5 %).
- Creates `cards/characters/<id>.md` / `cards/props/<id>.md` only when no card
  with that id exists; reuses `styles/2p5d-ink` and the blocklist.
- Lays out the canvas exactly as Facts says, edges scene→scene and scene→cards,
  then runs `check` and fails if it fails.
- Also fix piece 1's gaps: `load_film` raises `FileNotFoundError` when the
  film folder or its `scenes/` is missing and `main` turns that into exit 2
  with a message; an autouse fixture in `tests/conftest.py` clears
  `GITHUB_STEP_SUMMARY`; `Card.negative_terms` also reads the first `> `
  quote under `## Negative terms`, split on `, `.
- Tests: a fake vision reply for a two-scene page produces valid canvas JSON
  with the right ids and positions, scene files that `load_film` reads, and
  crops of the right size; existing canvas → skip.

## Piece 3: Script

`python -m vdlc script films/<film>` writes `book/script.json` and
`book/script.md`: the story told panel by panel.

- One `VDLC_TEXT_MODEL` call per scene, given the logline (the `title` text
  node of `story.canvas`), the scene's `scene`, `title`, `layer` and
  `Scene.prompt_text` (its Action, Dialogue and Ad sections), its cards' prompt
  text and the previous scene's panels. Never the whole scene file: its
  `## Transcribed from the notebook` quote may name blocklisted people (film
  001's 2A does), which would fail the prompt lint. 1–4 panels per scene, at
  most 20 in all.
- `script.json`: `{film, title, logline, scenes: [{scene, title, layer, panels:
  [{id: "<scene>-p<n>", narration, dialogue: [{speaker, line, gloss}], shot,
  characters: [card ids], props: [{id, form}]}]}]}`. `shot` describes only
  framing, action and setting; character, prop and style words are added later
  from the cards, never written by the model.
- Dialogue keeps the scene file's lines: the `- ` bullets of its
  `## Dialogue` section, bullet marker removed (`Scene.dialogue` is that
  section as one string). Across a scene's panels, in order, the `line`
  values equal those bullets exactly; a line appears in one panel only, and a
  scene with no bullets has no dialogue. Chinese stays Chinese; `gloss` is
  English. Narration is English, at most 40 words.
- Validates the shape, ids, card ids and limits; lints every `shot`; writes
  `script.md` (readable, one heading per scene).
- Tests: fake replies → valid files; a reply with an unknown card id, 5 panels
  or a blocked term fails.

## Piece 4: Reference sheets

`python -m vdlc refs films/<film>` draws one sheet per character and prop the
script uses, so every later picture shares one face and one bag.

- `vdlc/gemini.py`: `generate(prompt, refs=[(path, kind)], aspect, size,
  post_json=...) -> bytes` (Facts), saving JPEG via Pillow.
- Character sheet: front, three-quarter and side views, neutral background, in
  the style tokens. Prop sheet: each form from the prop table, emblem visible.
  Saved as `cards/refs/<card-id>.jpg` (aspect `3:2`), then the card's
  `face_refs` / `refs` front matter gets that path (only that key changes).
- Skips cards whose refs list is non-empty (a person's own photos win).
- `VDLC_VISION_MODEL` checks each sheet (one person, matches the card text, no
  text artefacts), up to 2 redraws.
- Tests: fake Gemini reply → JPEG written, front matter updated, other card text
  byte-identical; non-empty refs → skipped.

## Piece 5: Scene pictures and consistency check

`python -m vdlc pictures films/<film>` draws every panel and proves it matches
the reference sheets.

- Prompt per panel: `shot` + each character's and prop form's prompt text +
  style tokens + layer palette + negative terms; refs = the sheets of the
  panel's characters and props, plus the previous panel's picture in the same
  scene. Aspect from the style card.
- Saves `book/pictures/<panel-id>.jpg`; keeps existing pictures unless `--force`
  or `--panel <id>`.
- `VDLC_VISION_MODEL` scores each picture against its sheets: JSON `{face,
  prop, style, story: 0–10, issues: [..]}`; passes when every score ≥ 7.
  A failing picture is redrawn with the issues appended, up to 2 times.
- Stops before exceeding `VDLC_MAX_IMAGES` (default 40) calls per run.
- An exception from `generate` or `chat` (HTTP error, `ValueError`, bad JSON)
  counts as a failed attempt with the error as its issue, never a crash, so
  the report is always emitted. Reuse `refs.save_sheet_jpeg`-style saving and
  `refs.scene_style`; read sheet paths from the cards' `face_refs` / `refs`
  (paths from `film.root`); a panel card with no sheet is bad input, exit 2.
- Writes `book/checks.json` (`{panel-id: {scores, issues, attempts, passed}}`)
  and a report row per panel; exits 1 if any panel failed.
- Tests: fakes for both models: pass first time; fail then pass; fail 3 times
  → exit 1; the image cap stops the run.

## Piece 6: Book PDF and manifest

`python -m vdlc book films/<film>` lays the pictures and script out as a book.

- `book/book.pdf` with reportlab: A5 portrait; a title page (title, logline);
  then one page per panel: the picture fitted to the top, then narration, then
  dialogue lines (`speaker: line`, gloss in italics). STSong-Light for Chinese.
- `book/book.json` for the vision stage: `{film, title, logline, pages: [{page,
  panel, scene, layer, picture, narration, dialogue, shot, check}]}` with
  repo-relative picture paths.
- Fails when a panel has no picture or a failed check (unless `--allow-failed`).
- Add `reportlab>=5.1.3` to `requirements.txt`. The layer of a page is its
  scene's `layer` in `book/script.json`; `check` is that panel's entry in
  `book/checks.json` (or `null` when absent, which counts as failed).
- Tests: a two-panel fake book → PDF with 3 pages (pypdf not needed: count
  `/Type /Page` objects), manifest shape; missing picture → exit 1.

## Piece 7: The stepped workflow

`.github/workflows/vdlc-github-book.yml` ("VDLC Picture Book") runs the
stages as numbered jobs, like the SDLC pipeline.

- Triggers: Run workflow (`film`, `start`: auto|canvas|script|refs|pictures|book,
  `force`) and issues labelled `vdlc` (body line `film: <folder>`).
- Jobs: `resolve` → `1 · Canvas from the sketch` → `✋ Review canvas` →
  `2 · Ollama writes the script` → `✋ Review script` →
  `3 · Reference sheets` → `✋ Review sheets` →
  `4 · Scene pictures + consistency check` → `5 · Book PDF` →
  `6 · ✋ Open the pull request`. ✋ jobs use environment `vdlc-review`.
- Work happens on branch `vdlc/<film>`; each stage commits its outputs and pushes
  so the next job and the summary see them. Summaries show picture thumbnails
  from `raw.githubusercontent.com` on that branch. The last job opens a pull
  request into `main` and uploads `book.pdf` as an artifact.
- `concurrency: vdlc-<film>`; secrets `OLLAMA_API_KEY`, `GEMINI_API_KEY`;
  variables for the models and `VDLC_MAX_IMAGES`.
- Each stage job runs `pip install -r requirements.txt`, then its
  `python -m vdlc <command> films/<film>` (the command appends its own report
  to the job summary), then commits `films/<film>/` and `cards/refs/` and pushes
  `vdlc/<film>`. `start` skips the earlier stage jobs (`if:`), not the gates
  after them. Permissions: `contents: write`, `pull-requests: write`.
- PyYAML reads the workflow's `on:` key as `True`; tests read
  `data.get("on", data.get(True))`.
- Tests: `tests/test_workflow.py` loads the YAML and checks job names, `needs`
  order, environments, triggers and that every stage calls `python -m vdlc`.
