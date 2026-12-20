<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-5@1e5e859 -->
## Summary
Add a new `pictures` command in `vdlc/pictures.py` that draws every panel in `book/script.json` to `book/pictures/<panel-id>.jpg`, checks each picture with the vision model, redraws failures, writes `book/checks.json`, and reports pass/fail per panel. It reuses existing JPEGs unless forced or a specific panel is targeted, respects an image-call cap, and treats model or generation errors as failed attempts instead of crashing.

## Behaviour
1. Given a film with `book/script.json` panels and at least one successful image-generation attempt per panel, when `python -m vdlc pictures films/<film>` completes, then the latest generated attempt for each panel is saved at `films/<film>/book/pictures/<panel-id>.jpg`.
2. Given an existing panel JPEG and neither `--force` nor `--panel <id>` names that panel, when that panel is scored, then no image-generation call is made for it; if it passes, the existing JPEG is left unchanged.
3. Given `--force` or `--panel <id>` names a panel, when the command runs, then that panel is generated fresh even if its JPEG exists; `--panel` takes exactly one id, and an id not present in `book/script.json` exits 2.
4. Given a panel whose picture is being drawn, when its image prompt is built, then the prompt contains the panel `shot`, each linked character card `prompt_text`, the matching `| Form |` row of each linked prop card, the style card's style tokens and `aspect`, the scene layer value as layer palette, and the linked cards' `negative_terms`.
5. Given a panel in a scene, when the image model is called, then its reference images are the character/prop sheet paths from the panel cards' `face_refs`/`refs` plus the previous panel's picture in the same scene when that picture exists, and the first panel in a scene gets no previous picture.
6. Given a character or prop card used by any panel has no `face_refs`/`refs` path that exists under `film.root`, when the command validates input, then it exits 2 with a report failure and makes no model call.
7. Given a scene has no resolvable style card, or the script references an unknown character/prop card, when the command validates input, then it exits 2 with a report failure and makes no model call.
8. Given generated image bytes are saved, when `book/pictures/<panel-id>.jpg` is written, then the file is RGB JPEG quality 85, keeps the generated aspect from the style card, is written atomically, and is not fitted to 1536×1024.
9. Given a panel picture, when the vision model scores it, then the call receives the picture and the panel's character/prop reference sheet images, and the reply must be JSON containing `face`, `prop`, `style`, `story` as numbers 0–10 and `issues` as a list; the panel passes only when all four scores are at least 7.
10. Given a panel fails its scores, when the next attempt is made, then the previous `issues` are appended to the image prompt and a new picture is generated, for at most two redraws after the first evaluation.
11. Given a panel still fails after three evaluations, when the run finishes, then `book/checks.json` has a key for that panel id with `passed: false`, the report row is failed, and the command exits 1.
12. Given a panel passes, when the run finishes, then `book/checks.json` has a key for that panel id with value `{scores, issues, attempts, passed: true}`, and `attempts` is 1 for a first evaluation, 2 after one redraw, or 3 after two redraws.
13. Given `vdlc.gemini.generate` or `vdlc.ollama.chat` raises an exception, or a vision reply is missing the required scores, when an attempt is handled, then the attempt is failed with `scores` `{}` and the error or validation text in `issues`, and the report and `checks.json` are still emitted.
14. Given any prompt to either model contains a blocklist term, when linting runs before the model call, then no model call is made, the report names the blocked term, and the command exits 1.
15. Given the next image-generation call would make the number of `vdlc.gemini.generate` calls exceed `VDLC_MAX_IMAGES` (default 40; vision calls do not count), when that call is needed, then no further image-generation call occurs, the report and `checks.json` are emitted, and the command exits 1 if any panel is not passed.
16. Given a run completes, when the report is emitted, then it has one Markdown row per script panel, is appended to `GITHUB_STEP_SUMMARY` when set, and `book/checks.json` exists.
17. Given every panel passed, when the run finishes, then the command exits 0.
18. Given `book/script.json` is missing or unreadable, when the command runs, then it exits 2 with a report failure and makes no model call.
19. Given `book/script.json` has no panels, when the command runs, then it writes `book/checks.json` as `{}`, emits a report with no panel rows, makes no model call, and exits 0.
20. Given the existing test suite, when `python -m pytest -q` runs, then the pre-existing tests still pass.

## Interfaces
- `vdlc/pictures.py` — new module. The approved documents name only this module, the `pictures` CLI command, and its outputs; no public function, class, exception, or helper signature is given. It must import `generate` and `chat` at module scope so tests can patch `vdlc.pictures.generate` and `vdlc.pictures.chat`.
- `vdlc/__main__.py` — add the CLI subcommand `pictures` to `build_parser()` and dispatch it in `main(argv)`; `build_parser()` and `main(argv)` signatures stay unchanged. The command is `python -m vdlc pictures films/<film>`, with flags `--force` and `--panel <id>`, and exits `0` passed, `1` failed, `2` bad input.
- Environment: `VDLC_MAX_IMAGES` (default `40`) is read by the pictures stage; only `vdlc.gemini.generate` calls count toward it. `vdlc/config.py` and `load_config() -> Config` are unchanged; `VDLC_VISION_MODEL` continues to come from `Config.vision_model`.
- Outputs:
  - `films/<film>/book/pictures/<panel-id>.jpg`
  - `films/<film>/book/checks.json` with shape `{panel-id: {scores, issues, attempts, passed}}`, where `scores` contains `face`, `prop`, `style`, `story` when a valid vision reply was obtained, and is `{}` otherwise.
- Existing interfaces reused unchanged:
  - `vdlc.refs.scene_style(film: Film, scene_id: str) -> Card`
  - `vdlc.refs.save_sheet_jpeg(raw: bytes, target: Path) -> None` only as the saving style; its 1536×1024 fit is not applied.
  - `vdlc.gemini.generate(prompt: str, refs: list[tuple[Path, str]], aspect: str, size: str, post_json: Callable[[str, dict[str, str], dict], dict] | None = None) -> bytes`
  - `vdlc.ollama.chat(prompt: str, model: str, images: Iterable[str] = (), as_json: bool = True, post_json: Callable[[str, dict[str, str], dict], dict] = post_json) -> Any`
  - `vdlc.lint.lint_prompt(text, terms)` and `vdlc.lint.blocklist(root)`
  - `vdlc.report.Report(title)` with `.add`, `.markdown`, `.emit`
  - `vdlc.vault.load_film(path) -> Film`
- Test injection: the new pictures entry point must accept image and vision `post_json` callables typed like `vdlc.refs.refs_film`'s `image_post_json` and `vision_post_json`, so tests run without network access; the exact new callable name is an open question.

## Out of scope
- Assembling the final book or changing the script, scenes, cards, canvas, or existing reference sheets.
- Redrawing or validating reference sheets themselves.
- Applying the reference-sheet 1536×1024 fit to panel pictures.
- Generating a reference sheet during the pictures stage when a card has no usable sheet path.
- Changing `.gitignore` or allowing PNG outputs.
- Adding new model names or environment variables beyond `VDLC_MAX_IMAGES`.
- Video, audio, local ML models, R2/S3 upload, Kling/Veo/Flow, private-repo gates, or changing the SDLC workflows.

## Open questions
- `vdlc/pictures.py` is named, but no public callable, class, exception, or helper signatures are given. Assumption: the CLI and outputs above are the contract; the new callable follows the existing `*_film` injection pattern and internal names are unspecified.
- Existing pictures: assumption an existing JPEG is scored; if it passes it is reused unchanged, and if it fails it enters the normal redraw loop. `--force` and `--panel <id>` force a fresh initial generation instead of using the existing JPEG.
- `attempts`: assumption it counts picture evaluations for that panel in this run: 1 for a reused existing picture that passes or a first generated picture, 2 after one redraw, 3 after two redraws. `VDLC_MAX_IMAGES` counts only `gemini.generate` calls.
- `--panel <id>`: assumption it accepts exactly one panel id, bypasses the exists check only for that id, and an id not present in `book/script.json` is bad input (exit 2).
- Previous picture: assumption it is the prior panel in `book/script.json` order within the same scene; the first panel of a scene has none.
- Saving: assumption keep the generated aspect from `scene_style(...).aspect`, convert to RGB, save JPEG quality 85 atomically, and do not apply `save_sheet_jpeg`'s 1536×1024 fit.
- Image size: assumption pass `"1K"` to `vdlc.gemini.generate`, matching the existing `refs` call.
- Layer palette: the facts show scene `layer` values and style cards but no separate palette field. Assumption: the scene's `layer` value is included as the layer-palette selection in the image prompt.
- Negative terms: assumption gather `Card.negative_terms` from the panel's linked character, prop, and style cards.
- Prop form prompt: assumption use the prop card's `| Form |` row whose first cell matches the panel prop `form`, including its where and description cells.
- No valid vision JSON or scores: assumption record `scores: {}` and the error or validation message in `issues`; the attempt is failed.
- Missing sheet: assumption “no usable path” means no `face_refs`/`refs` path that exists under `film.root`; do not generate a sheet at this stage.
- Invalid `VDLC_MAX_IMAGES`: assumption a non-integer or negative value is bad input (exit 2).
