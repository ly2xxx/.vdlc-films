<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#piece-1@091da5b -->
## Summary
Add a repository-root `vdlc/` Python package containing the reusable vault loader, prompt linting, Markdown reporting, configuration, and injected Ollama client, plus the `check` argparse subcommand. `python -m vdlc check films/<film>` validates a film’s scenes, cards, canvas, sketch paths, and card prompt text, reports results in Markdown, appends to `GITHUB_STEP_SUMMARY` when set, and exits 0 when clean or 1 when faults are found. Film `001-walter-dad` checks clean.

## Behaviour
1. Given the repository fixture and `films/001-walter-dad`, when `python -m vdlc check films/001-walter-dad` runs, then it exits 0 and its Markdown report contains no failure row.
2. Given a film directory, when `load_film(path)` is called, then the returned `Film` has `scenes` sorted ascending by scene `order`, `cards` keyed by card `id`, and `canvas` parsed from `story.canvas`.
3. Given a film directory with no `story.canvas`, when `load_film(path)` is called, then `canvas` is `None`, and when `check` runs on that film, then no canvas-file failure is produced for the absent canvas itself.
4. Given a scene front-matter `character`, `prop`, or `style` wiki link whose card id is missing, when `check` runs, then the report contains a failure row naming the scene and the missing link and the command exits 1.
5. Given a scene whose `sketch` path, resolved relative to the scene file, does not exist, when `check` runs, then the report contains a failure row naming the scene and the missing sketch path and the command exits 1.
6. Given a canvas `file` node whose repo-relative `file` path does not exist, when `check` runs, then the report contains a failure row naming the canvas node or path and the command exits 1.
7. Given all scene card links, sketch paths, and canvas `file` paths exist, when `check` runs, then no failure row is added for missing card links, missing sketch files, or missing canvas files.
8. Given `cards/rules/ip-blocklist.md` contains a bullet with comma-separated terms, when `blocklist(root)` is called, then each term is returned as a separate string.
9. Given `cards/rules/ip-blocklist.md` contains no bullet terms, when `blocklist(root)` is called, then it returns an empty list.
10. Given a prompt contains a blocklist term with different letter case, when `lint_prompt(text, terms)` is called, then it raises `BlockedTerm(term)` whose message names the hit term.
11. Given a prompt contains no blocklist term, when `lint_prompt(text, terms)` is called, then it returns without raising.
12. Given any loaded card’s compiled prompt text contains a blocklist term, when `check` runs, then the report contains a failure row naming the card and term and the command exits 1.
13. Given a scene body contains N `[guess:` markers where N is greater than zero, when `check` runs, then the report contains a warning row for that scene with count N and the command exits 0 if there are no failures.
14. Given a scene body contains no `[guess:` markers, when `check` runs, then no guess-warning row is added for that scene.
15. Given `GITHUB_STEP_SUMMARY` is set to a writable temporary file, when the report is emitted, then the Markdown is written to stdout and the same Markdown is appended to that file.
16. Given `GITHUB_STEP_SUMMARY` is unset, when the report is emitted, then the Markdown is written to stdout and emission does not fail.
17. Given a fake `post_json` returns a reply with valid JSON in `response["message"]["content"]`, when `chat(prompt, model=..., post_json=fake)` is called with `as_json=True`, then `chat` returns the parsed JSON value and `fake` is called once.
18. Given a fake `post_json` records its arguments, when `chat` is called, then the fake receives URL `{OLLAMA_HOST}/api/chat`, header `Authorization: Bearer {OLLAMA_API_KEY}`, and a body containing `model`, `messages[0].content`, `messages[0].images`, `stream: false`, and `format: json`.
19. Given a fake `post_json` returns invalid JSON and then valid JSON on the second call, when `chat` is called, then it makes exactly two calls with the same prompt and returns the parsed second reply.
20. Given a fake `post_json` returns invalid JSON on both calls, when `chat` is called, then it raises an error after exactly two calls.
21. Given `VDLC_TEXT_MODEL`, `VDLC_VISION_MODEL`, `VDLC_IMAGE_MODEL`, and `OLLAMA_HOST` are unset, when configuration is read, then their values are `deepseek-v4.1-flash:cloud`, `qwen3-vl:235b-cloud`, `gemini-nano-banana-2.1`, and `https://ollama.com` respectively.
22. Given `OLLAMA_API_KEY` is set in the environment, when `chat` sends a request through a fake `post_json`, then the fake receives `Authorization: Bearer <value>`.
23. Given `python -m vdlc check` is run without a film path, when argparse handles the input, then the command exits 2.
24. Given the `vault` fixture using `tmp_path` copies of `films/001-walter-dad` and `cards/`, when `python -m pytest -q` runs without network access or keys, then all tests pass, including clean film 001, missing card/sketch/canvas-file failures, blocked-term failure, guess warnings, and `chat` with a fake `post_json`.

## Interfaces

**`vdlc/vault.py`**
- `load_film(path: str | Path) -> Film`
- `Film`: dataclass exposing `scenes: list[Scene]`, `cards: dict[str, Card]`, and `canvas: dict | None`.
- `Scene`: dataclass holding the scene front-matter fields from Facts (`type`, `film`, `scene`, `title`, `layer`, `order`, `character`, `prop`, `style`, `sketch`, `status`), body sections (`## Action`, `## Dialogue`, `## Ad slot` or `## Ad slots`), and compiled prompt text as defined in Facts.
- `Card`: dataclass holding the card front-matter fields from Facts (`type`, `id`; character `face_refs`; prop `refs`; style `aspect`), body sections, negative terms, and compiled prompt text as defined in Facts: character prompt text from the first `> ` quote under `## Prompt text (compiled into every shot)`, style prompt text from the first `> ` quote under `## Style tokens (compiled into every shot)`, and prop prompt text from `| Form |` table rows.
- `resolve_link("[[dad-v2]]") -> Card`: resolves a wiki link against the film’s loaded cards.

**`vdlc/lint.py`**
- `blocklist(root: str | Path) -> list[str]`
- `lint_prompt(text: str, terms: list[str]) -> None`
- `BlockedTerm(Exception)`, constructed as `BlockedTerm(term)`, with an exception message naming `term`.

**`vdlc/report.py`**
- `Report`: exposes `title`, `rows`, `add(status, item, note)`, `markdown()`, and `emit()`.
- `emit()` writes Markdown to stdout and appends it to the file named by `GITHUB_STEP_SUMMARY` when that environment variable is set.

**`vdlc/config.py`**
- Environment variables and defaults:
  - `VDLC_TEXT_MODEL`, default `deepseek-v4.1-flash:cloud`
  - `VDLC_VISION_MODEL`, default `qwen3-vl:235b-cloud`
  - `VDLC_IMAGE_MODEL`, default `gemini-nano-banana-2.1`
  - `OLLAMA_API_KEY`
  - `OLLAMA_HOST`, default `https://ollama.com`
  - `GEMINI_API_KEY`

**`vdlc/ollama.py`**
- `chat(prompt, images=(), model, as_json=True, post_json=...)`
- `post_json(url, headers, body) -> dict` is the injectable transport used by `chat`.
- Request: `POST {OLLAMA_HOST}/api/chat`, header `Authorization: Bearer {OLLAMA_API_KEY}`, body `{"model", "messages": [{"role": "user", "content", "images": [<base64>]}], "stream": false, "format": "json"}` when JSON output is requested.
- Reply text is `response["message"]["content"]`; when `as_json=True`, `chat` parses JSON and retries once on invalid JSON.

**`vdlc/__main__.py`**
- argparse entry point with subcommand `check`; invocation is `python -m vdlc check films/<film>`.
- Later subcommands are not wired in this piece.

**`tests/`**
- `tests/conftest.py` provides fixture `vault` using `tmp_path` copies of `films/001-walter-dad` and `cards/`.
- One test file per `vdlc` module at `tests/test_<module>.py`, with no network access or keys.

## Out of scope
- Later commands `canvas`, `script`, `refs`, `pictures`, and `book`; only the argparse structure is left ready for them.
- Any real model call, reference sheet, picture, or book output; the Ollama client is tested only with an injected fake `post_json`.
- Video, audio, local ML models, R2/S3 uploads, Kling/Veo/Flow, private-repo gates, and changes to sdlc workflows or sdlc repositories.
- Editing, reformatting, or repairing the vault; `check` reports faults and does not fix them.
- `check` output files, `--force`, and the existing-output “exists” skip rule; `check` produces no output file in this piece.

## Open questions
- Warnings are assumed never to change the exit code, so a film with `[guess:` warnings but no failures still exits 0.
- `resolve_link("[[dad-v2]]")` is assumed to search the repository’s shared `cards/` tree loaded for the film, not only cards mentioned in that film’s scenes; the approved text does not state whether it is a module function or a `Film` method, so I assume it operates on the loaded film’s cards.
- “Retries once on invalid JSON” is assumed to mean exactly one extra attempt with the same prompt; a second invalid reply is an error that fails the command rather than returning partial data.
- `check` produces no output file, so `--force` and the “exists” skip rule are assumed not to apply to it in this piece.
- The approved design names `Scene`, `Card`, `Report.add(status, item, note)`, and `BlockedTerm(term)` but does not specify dataclass attribute names for body sections or compiled prompt text, nor status value spellings; I assume tests assert through the named loader/report behavior, Markdown text, and exit codes rather than additional public names.
- The approved `chat` signature places required `model` after defaulted `images`; I assume the implementation uses the same parameter names in a valid Python signature, for example `chat(prompt, model, images=(), as_json=True, post_json=...)` or with `model` keyword-only.
- `as_json=False` behavior is not specified; this spec covers only the `as_json=True` JSON parsing and retry behavior.
- Behavior when `cards/rules/ip-blocklist.md` or the shared `cards/` tree is missing is not specified; this spec does not add a new failure mode for that case.
