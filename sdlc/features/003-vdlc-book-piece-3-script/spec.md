<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-3@f2b7e59 -->
## Summary
Adds a `script` command to `python -m vdlc` that reads an existing film vault and writes `book/script.json` and `book/script.md` as a validated panel-by-panel story. Reviewers get readable Markdown, and later stages get a stable JSON contract that preserves authored dialogue and links character/prop card ids.

## Behaviour
1. Given a film with scene files, cards, and an existing film-level logline, and no `book/script.json` or `book/script.md`, when `python -m vdlc script films/<film>` runs with fake text-model replies, then both files are written under `films/<film>/book/` and the command exits 0.
2. Given generated `script.json`, when it is parsed, then it has top-level `film`, `title`, `logline`, and `scenes`; `scenes` are ordered by scene `order`; each scene has `scene`, `title`, `layer`, and `panels`.
3. Given generated `script.json`, when its panels are read, then each panel has `id`, `narration`, `dialogue`, `shot`, `characters`, and `props`; each dialogue item has `speaker`, `line`, and `gloss`; each prop item has `id` and `form`.
4. Given generated `script.json`, when panel ids are checked, then every id matches `<scene>-p<n>` for its scene and is unique within the film.
5. Given valid fake model replies, when `script` runs, then every scene has between 1 and 4 panels and the whole film has at most 20 panels.
6. Given a fake reply that produces 0 panels for a scene, 5 panels for a scene, or more than 20 panels in total, when `script` runs, then it exits 1 and the report names the violated panel limit.
7. Given a fake reply with an invalid panel id or a duplicate panel id, when `script` runs, then it exits 1 and the report names the invalid id.
8. Given a fake reply with a character card id or prop card id that is not present in the film’s loaded cards, when `script` runs, then it exits 1 and the report names the unknown card id.
9. Given a fake reply whose `shot` contains an `ip-blocklist` term, when `script` runs, then it exits 1 and the report names the blocked term.
10. Given the assembled text-model prompt for a scene contains an `ip-blocklist` term, when `script` runs, then it exits 1, names the term, and sends no request for that scene.
11. Given fake `post_json` and valid replies, when `script` runs, then exactly one `POST {OLLAMA_HOST}/api/chat` is made per scene with `model` equal to `VDLC_TEXT_MODEL`, `stream: false`, `format: "json"`, and prompt content containing the logline, the scene file text, its cards’ prompt text, and, for scenes after the first, the previous scene’s panels.
12. Given a fake reply for the first scene, when its request body is inspected, then it contains no previous scene’s panels.
13. Given a scene file with dialogue lines, when `script.json` is written, then each output dialogue `line` equals the corresponding scene-file line, Chinese lines remain in Chinese, `gloss` is a separate non-empty English gloss, and a fake reply that changes an authored line fails with exit 1.
14. Given a fake reply with a narration of 41 words, when `script` runs, then it exits 1 and the report names the narration word limit; a narration of 40 words or fewer is accepted.
15. Given valid `script.json` content, when `script.md` is written, then it contains exactly one Markdown heading for each scene and presents every panel’s narration, dialogue, and shot from `script.json`.
16. Given both `book/script.json` and `book/script.md` already exist and `--force` is absent, when `script` runs, then it reports `exists`, exits 0, and makes no text-model calls.
17. Given `--force` is passed and both outputs exist, when `script` runs, then both outputs are overwritten.
18. Given the film folder or its `scenes/` directory is missing, when `script` runs, then it exits 2.
19. Given the existing automated test suite, when `python -m pytest -q` runs, then all existing tests still pass and the new script tests run without network access, secrets, or manual steps.

## Interfaces
**`vdlc/__main__.py`**
- `build_parser()`: add the `script` subcommand; existing signature and return type unchanged.
- `main(argv)`: dispatch `script` to the script stage, keep existing `FileNotFoundError` handling as exit 2, and map a failed script-stage result to exit 1.

**New script stage module**
- The approved documents name the command but not the module or entry function. This spec assumes `vdlc/script.py` with:
```python
def script_film(
    film_path: str | Path,
    force: bool = False,
    post_json: Callable[[str, dict[str, str], dict], dict] | None = None,
) -> tuple[Report, bool]
```
- It uses the existing `vault.load_film(film_path) -> Film`, `config.load_config() -> Config`, `ollama.chat(prompt, model, images=(), as_json=True, post_json=...)`, `lint.blocklist(root)`, `lint.lint_prompt(text, terms)`, and `report.Report`.

**`films/<film>/book/script.json`**
- Exact JSON shape:
```json
{
  "film": "string",
  "title": "string",
  "logline": "string",
  "scenes": [
    {
      "scene": "string",
      "title": "string",
      "layer": "reality|daydream|title-card",
      "panels": [
        {
          "id": "<scene>-p<n>",
          "narration": "string",
          "dialogue": [
            {"speaker": "string", "line": "string", "gloss": "string"}
          ],
          "shot": "string",
          "characters": ["card-id"],
          "props": [{"id": "card-id", "form": "string"}]
        }
      ]
    }
  ]
}
```

**`films/<film>/book/script.md`**
- Readable Markdown derived from `script.json`, with one heading per scene and panel-by-panel narration, dialogue, and shot text.

## Out of scope
- Generating pictures, rendering the book PDF, or producing final image prompts.
- Writing character, prop, or style words into `shot`; those are added later from cards.
- Editing scene files, card files, `story.canvas`, or other human-authored vault content.
- Changing model configuration, network clients, image generation, video, audio, or other never-in-scope items.
- Adding a separate language classifier or changing the existing blocklist terms.

## Open questions
1. **Module and entry function name.** Not named in the approved documents; this spec assumes `vdlc/script.py` and `script_film(...)`, mirroring `canvas_film(...)`.
2. **Per-scene model reply shape.** Not specified; this spec assumes each reply is `{"panels": [...]}` where every panel matches the `script.json` panel shape.
3. **Film title and logline source.** The shown `Film` API does not expose a title or logline accessor; this spec assumes the existing film-level title and logline in `story.canvas` are used, without adding a new human-authored field.
4. **Panel number start.** `<n>` has no stated start; this spec assumes consecutive 1-based integers per scene.
5. **English narration detection.** No offline language detector is specified; this spec assumes the prompt requires English narration and automation enforces the 40-word limit, without adding a language classifier.
6. **Markdown layout.** Beyond one heading per scene, the approved intent leaves the `script.md` layout unspecified; this spec assumes scene headings and panel blocks derived from `script.json`.
7. **One existing output only.** The global “exists” rule does not say what happens when only `script.json` or only `script.md` exists; this spec assumes either existing target makes the stage skip unless `--force` is passed, and `--force` overwrites both.
8. **Empty scenes or missing logline.** Not specified; this spec assumes a missing film folder or `scenes/` exits 2 via `load_film`, while a film with zero usable scenes or no film-level logline fails validation with exit 1.
