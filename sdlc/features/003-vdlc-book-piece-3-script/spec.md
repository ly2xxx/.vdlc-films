<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-3@61e6bb8 -->
## Summary

Add a `script` subcommand that turns a film’s ordered scenes into `book/script.json` and `book/script.md` for human review and later stages. The stage calls `VDLC_TEXT_MODEL` once per scene, uses only the scene’s `## Action` and `## Dialogue` sections plus the logline, linked card prompt text, and previous scene panels, and validates panels, ids, card ids, limits, dialogue, narration, and prompt lint before writing.

## Behaviour

1. Given a loadable film and a fake `post_json` reply for every scene, when `python -m vdlc script films/<film>` runs, then it writes `films/<film>/book/script.json` and `films/<film>/book/script.md`, prints a Markdown report, and exits 0.
2. Given both `book/script.json` and `book/script.md` already exist and `--force` is not passed, when the command runs, then it makes no model call, leaves both files unchanged, reports the stage with note `exists`, and exits 0.
3. Given both output files exist and `--force` is passed, when the command runs, then it regenerates and overwrites both files and exits 0.
4. Given `films/<film>` or its `scenes/` directory does not exist, when the command runs, then `load_film` raises `FileNotFoundError`, the command exits 2, and it writes no output files.
5. Given a successful run, when `book/script.json` is loaded, then its top-level keys are exactly `film`, `title`, `logline`, and `scenes`, and `scenes` is an array.
6. Given the film folder is `films/001-walter-dad`, when `book/script.json` is loaded, then its `film` value is `001-walter-dad`.
7. Given `story.canvas` contains the assumed `title` node with a heading and a following non-empty logline paragraph, when outputs are written, then `script.json` and `script.md` contain the extracted film `title` and `logline`.
8. Given `story.canvas` has no `title` node or no non-empty paragraph after its heading, when the command runs, then it reports a failure, writes neither output file, and exits 1.
9. Given scene front matter has `order` values, when `book/script.json` is loaded, then `scenes` is sorted by ascending `order` and each scene object has exactly `scene`, `title`, `layer`, and `panels` copied from that scene file.
10. Given a valid fake reply for a scene whose `scene` value is `2A`, when `book/script.json` is loaded, then each panel object has exactly `id`, `narration`, `dialogue`, `shot`, `characters`, and `props`, and its `id` is `2A-p1`, `2A-p2`, and so on in panel order.
11. Given a fake reply with a panel id that is not `<scene>-p<n>`, when the command runs, then it reports a failure naming the id, writes neither output file, and exits 1.
12. Given a fake reply for any scene with fewer than 1 or more than 4 panels, when the command runs, then it reports a failure, writes neither output file, and exits 1.
13. Given fake replies whose accepted panels total 21 across the film, when the command runs, then it reports a failure, writes neither output file, and exits 1.
14. Given a panel `characters` entry that is not a known `character` card id in `film.cards`, or a panel `props[*].id` that is not a known `prop` card id in `film.cards`, when the command runs, then it reports a failure naming the id, writes neither output file, and exits 1.
15. Given a scene front matter `character`, `prop`, or `style` wiki link does not resolve to a card in `film.cards`, when the command runs, then it reports a failure naming the unresolved link, writes neither output file, and exits 1.
16. Given a fake reply whose `shot` contains a blocklist term case-insensitively, when the command runs, then it reports a failure naming the term, writes neither output file, and exits 1.
17. Given scene Action, Dialogue, or linked card prompt text that would enter a scene prompt and contains a blocklist term, when the command runs, then it fails prompt lint before any model call, names the term, writes neither output file, and exits 1.
18. Given a fake reply whose panel `narration` has more than 40 whitespace-separated words, when the command runs, then it reports a failure, writes neither output file, and exits 1.
19. Given a fake reply whose panel `narration` contains a Han character, when the command runs, then it reports a failure, writes neither output file, and exits 1.
20. Given a scene’s `## Dialogue` bullets are L1..Ln, when a valid fake reply places them across the scene’s panels in order, then the concatenation of `dialogue[*].line` in panel order equals L1..Ln exactly once each, and each `gloss` is non-empty and contains no Han character.
21. Given a fake reply that drops, duplicates, reorders, rewrites, or adds a dialogue line relative to the scene’s `## Dialogue` bullets, when the command runs, then it reports a failure, writes neither output file, and exits 1.
22. Given a scene has no `## Dialogue` section or an empty one, when a valid fake reply contains no dialogue for that scene, then `book/script.json` has empty `dialogue` arrays and the command exits 0.
23. Given a scene has `## Action` bullets A and `## Dialogue` bullets D and other body sections containing text X, when a fake `post_json` captures the scene prompt, then the prompt contains A and D and does not contain X.
24. Given a scene with linked character, prop, and style cards, when a fake `post_json` captures the scene prompt, then the prompt contains the logline and the prompt text of those linked cards, using the `| Form |` table rows for the prop card.
25. Given two scenes in order, when a fake `post_json` captures the second scene’s prompt, then that prompt contains the first scene’s panel ids, narration, and shot text.
26. Given N scenes, when the command runs with a fake `post_json`, then it makes exactly one request per scene using `load_config().text_model` and a body with `format: "json"`.
27. Given a fake `post_json` captures a scene prompt, when the prompt is inspected, then it instructs the model that each panel `shot` contains only framing, action, and setting and no character, prop, or style words.
28. Given a successful run, when `book/script.json` is read as UTF-8 text, then Chinese dialogue characters appear literally as Chinese and not only as JSON `\u` escapes.
29. Given a successful run with N scenes, when `book/script.md` is read, then it contains the film title, the logline, exactly N `##` scene headings in `script.json` order, and each panel id from `script.json` appears in a non-heading panel block under its scene heading.
30. Given a film with an empty `scenes/` directory and an assumed existing title/logline, when the command runs, then it writes `book/script.json` with `scenes: []`, writes `book/script.md` with no scene headings, makes no model call, and exits 0.
31. Given only one of `book/script.json` or `book/script.md` exists and `--force` is not passed, when the command runs, then it regenerates both files and exits 0.
32. Given the repository before this change, when `python -m pytest -q` runs after the change, then all pre-existing tests and the new script tests pass.

## Interfaces

- New file `vdlc/script.py`:
```python
def script_film(
    film_path: str | Path,
    force: bool = False,
    post_json: Callable[[str, dict[str, str], dict], dict] | None = None,
) -> tuple[Report, bool]
```
  - Uses `load_film(film_path)`, `load_config().text_model`, `vdlc.ollama.chat(..., as_json=True, post_json=...)`, `blocklist`, `lint_prompt`, and `Report`.
  - Imports `post_json` from `vdlc.ollama` at module scope so tests patch `vdlc.script.post_json`.
  - Writes only `films/<film>/book/script.json` and `films/<film>/book/script.md`; creates the `book/` directory.
  - Returns `(report, ok)`; `ok` is `False` for validation failure.
- Changed file `vdlc/__main__.py`: `build_parser()` and `main(argv)` keep their existing signatures. `build_parser()` adds a `script` subcommand with the same `film` positional used by `canvas` and a `--force` flag. `main(argv)` dispatches `script` to `script_film`, maps `FileNotFoundError` to exit 2, validation failure to exit 1, and success to exit 0.
- `films/<film>/book/script.json` shape:
```json
{
  "film": "<film path name>",
  "title": "<film title>",
  "logline": "<film logline>",
  "scenes": [
    {
      "scene": "<scene>",
      "title": "<scene title>",
      "layer": "<reality|daydream|title-card>",
      "panels": [
        {
          "id": "<scene>-p<n>",
          "narration": "<English, at most 40 words>",
          "dialogue": [
            {"speaker": "<speaker>", "line": "<line>", "gloss": "<English gloss>"}
          ],
          "shot": "<framing, action and setting only>",
          "characters": ["<character card id>"],
          "props": [{"id": "<prop card id>", "form": "<form>"}]
        }
      ]
    }
  ]
}
```
- Per-scene `VDLC_TEXT_MODEL` reply shape: JSON object `{"panels": [...]}` whose panel objects use the same `id`, `narration`, `dialogue`, `shot`, `characters`, and `props` fields as `script.json`; scene metadata is copied from the scene file, not the reply.
- `films/<film>/book/script.md`: derived from `script.json`; contains `# {title}`, the logline, exactly one `## {scene} · {title}` heading per scene in `script.json` order, and non-heading panel blocks containing each panel id, narration, shot, and dialogue.

## Out of scope

- Generating pictures, rendering the book PDF, or producing final image prompts.
- Writing character, prop, or style words into `shot`; those are added later from cards.
- Inventing, rewriting, dropping, reordering, or otherwise changing dialogue instead of using the scene file’s `## Dialogue` bullets.
- Editing scene files, card files, `story.canvas`, or any other human-authored vault content.
- Changing model configuration, network clients, image generation, video, audio, or other never-in-scope items.
- Changing the public interfaces or existing behaviour of `vdlc/config.py`, `vdlc/ollama.py`, `vdlc/lint.py`, `vdlc/report.py`, `vdlc/vault.py`, or `vdlc/canvas.py`, except adding the `script` command dispatch.
- Adding new dependencies.

## Open questions

- The approved docs do not name the new module or public entry point. Assumed `vdlc/script.py` and `script_film(...)`, mirroring `vdlc/canvas.py` and `canvas_film(...)`.
- The source of the film-level `title` and `logline` is not specified. Assumed the `story.canvas` node with `id: "title"`: `title` is the heading text after `# ` up to ` · story board`, and `logline` is the first non-empty paragraph after that heading. Missing title node or logline paragraph is treated as a validation failure.
- The model reply shape is not specified. Assumed a per-scene JSON object `{"panels": [...]}` using the output panel fields including `id`; scene fields are copied from the scene file.
- Dialogue bullet syntax and speaker source are not specified. Assumed each non-empty `- ` bullet under `## Dialogue` is one `line`; the model supplies `speaker` and `gloss`; validation requires `line` values to match the bullets exactly once in order.
- How to prove “English” is not defined. Assumed validation rejects Han characters in narration and gloss; narration is also limited to 40 whitespace-separated words.
- How to detect character/prop/style words in `shot` is not defined beyond prompt lint. Assumed the prompt instructs the model not to write them, and automated validation only rejects blocklist terms in `shot`.
- The Markdown layout beyond one heading per scene is unspecified. Assumed the layout in Interfaces: film heading, logline, one `##` scene heading per scene, and non-heading panel blocks.
- Behaviour for zero scenes, or when only one of the two output files exists, is not specified. Assumed zero scenes writes an empty `scenes` array with no model calls, and a half-present output pair is regenerated as a pair when `--force` is not passed.
