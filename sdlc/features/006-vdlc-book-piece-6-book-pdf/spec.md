<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-6@5034c1a -->
## Summary
Add a `book` stage that consumes `book/script.json`, panel pictures under `book/pictures/<panel-id>.jpg`, and `book/checks.json` to produce an A5 portrait `book/book.pdf` and a reviewer/vision `book/book.json` manifest. It skips when both outputs exist unless `--force`, and refuses missing pictures or failed/missing checks unless `--allow-failed`. Add `reportlab>=5.1.3`.

## Behaviour
1. Given a film whose `book/script.json` has N panels, every panel picture exists, and every panel has a `book/checks.json` entry with `passed: true`, when `python -m vdlc book films/<film>` runs, then it exits 0 and writes `films/<film>/book/book.pdf` and `films/<film>/book/book.json`.
2. Given that N-panel book is generated, when the PDF page objects are counted, then the PDF has exactly N+1 pages ordered title page first, then one page per panel in `book/script.json` order, and every page is A5 portrait.
3. Given the generated PDF, when page 1 is inspected, then it contains the script's `title` and `logline` and no panel picture, narration, or dialogue.
4. Given a generated panel page, when inspected, then its panel picture is fitted proportionally at the top, followed by that panel's `narration`, followed by each `dialogue` item in order as `speaker: line` with its `gloss` in italics; an empty dialogue list renders no dialogue lines.
5. Given generated PDF text contains Han characters, when the PDF font resources are inspected, then STSong-Light is registered and used for that text.
6. Given generated `book/book.json`, when parsed, then its top-level keys are exactly `film`, `title`, `logline`, `pages`; `film` equals the film folder name; `title` and `logline` equal `book/script.json`; and `pages` has one object per panel.
7. Given a generated manifest page object, when parsed, then its keys are exactly `page`, `panel`, `scene`, `layer`, `picture`, `narration`, `dialogue`, `shot`, `check`, and the page objects are in the same scene/panel order as `book/script.json`.
8. Given the first manifest page object, when parsed, then `page` is 2; each following panel increments by 1, so `page` is the 1-based PDF page number including the title page.
9. Given a manifest page object, when compared with its script panel, then `panel` equals the panel `id`, `scene` equals its scene id, `narration`/`dialogue`/`shot` equal the script values unchanged, and `dialogue` items keep exactly `speaker`, `line`, `gloss`.
10. Given a manifest page object for a panel whose picture exists, when `picture` is parsed, then it is the repo-relative path `films/<film>/book/pictures/<panel-id>.jpg` using `/` separators, not an absolute path.
11. Given a manifest page object, when `layer` is parsed, then it equals the `layer` field of that page's scene in `book/script.json`.
12. Given a manifest page object, when `check` is parsed, then it equals the exact entry for that panel id in `book/checks.json`, or `null` when no entry exists; a missing entry counts as failed, and success requires `passed` to be exactly `true`.
13. Given at least one panel has no picture file and `--allow-failed` is not passed, when book runs, then it exits 1, creates or replaces neither `book/book.pdf` nor `book/book.json`, and reports the failure.
14. Given at least one panel has no check entry or its check entry does not have `passed: true` and `--allow-failed` is not passed, when book runs, then it exits 1, creates or replaces neither output, and reports the failure.
15. Given at least one missing picture and/or failed/missing check and `--allow-failed` is passed, when book runs, then it exits 0, writes both outputs, and every panel still has a manifest page and a PDF page.
16. Given `--allow-failed` is passed and a panel has no picture file, when outputs are written, then that manifest page's `picture` is the expected repo-relative path `films/<film>/book/pictures/<panel-id>.jpg` and that PDF panel page contains no image, but still contains its narration and dialogue.
17. Given both `book/book.pdf` and `book/book.json` exist and `--force` is not passed, when book runs on an existing film folder, then it exits 0, leaves both files unchanged, and its report contains `exists`.
18. Given exactly one of `book/book.pdf` or `book/book.json` exists and `--force` is not passed, when book runs with valid inputs, then it exits 0 and rebuilds both outputs rather than reporting `exists`.
19. Given both outputs exist and `--force` is passed, when book runs with valid inputs, then it exits 0 and replaces both outputs.
20. Given `book/script.json` is missing, unreadable, or not an object with a `scenes` list and the command is not skipped, when book runs, then it exits 2 and writes no outputs.
21. Given `book/checks.json` is missing, when book runs without `--allow-failed`, then every panel is treated as having `check: null`, so any panel causes exit 1; with `--allow-failed`, book exits 0 and every panel's manifest `check` is `null`.
22. Given `book/script.json` has `scenes: []`, when book runs, then it exits 0, the PDF has exactly one title page, and `book/book.json` has `pages: []`.
23. Given `book/checks.json` exists but is not a JSON object keyed by panel id, when book runs and is not skipped, then it exits 2 and writes no outputs.
24. Given `requirements.txt`, when read, then it contains `reportlab>=5.1.3`.
25. Given `GITHUB_STEP_SUMMARY` is set, when book runs, then its Markdown report is appended to that file.

## Interfaces
**`vdlc/book.py` (new)**
```python
class BookInputError(ValueError)


def book_film(
    film_path: str | Path,
    force: bool = False,
    allow_failed: bool = False,
) -> tuple[Report, bool]:
    ...
```
`book_film` returns `(report, True)` when it writes outputs or skips because both outputs exist; returns `(report, False)` when it refuses due to a missing picture or failed/missing check without `allow_failed`; raises `BookInputError` for bad `book/script.json` and malformed `book/checks.json` as noted in Open questions.

**`vdlc/__main__.py` (change)**
Add the `book` subcommand to `build_parser()`: `book films/<film> [--force] [--allow-failed]`; dispatch to `book_film`; catch `BookInputError` and `FileNotFoundError` → exit 2. `main(argv)` signature is unchanged.

**`requirements.txt` (change)**
Add:
```text
reportlab>=5.1.3
```

**`films/<film>/book/book.json` (output)**
```json
{
  "film": "<film-folder-name>",
  "title": "<script-title>",
  "logline": "<script-logline>",
  "pages": [
    {
      "page": "<1-based PDF page number including the title page>",
      "panel": "<panel id>",
      "scene": "<scene id>",
      "layer": "<reality|daydream|title-card>",
      "picture": "films/<film>/book/pictures/<panel-id>.jpg",
      "narration": "<script panel narration>",
      "dialogue": [
        {"speaker": "<speaker>", "line": "<line>", "gloss": "<gloss>"}
      ],
      "shot": "<script panel shot>",
      "check": null
    }
  ]
}
```
`check` is the unchanged object stored at `book/checks.json[panel-id]`, with its existing fields `scores`, `issues`, `attempts`, `passed`, or `null` when the entry is absent.

**`films/<film>/book/book.pdf` (output)**
A5 portrait PDF: page 1 is the title page containing `title` and `logline`; each following page is one panel, with its picture fitted proportionally at the top, then narration, then dialogue as `speaker: line` with the gloss in italics. STSong-Light is used when text contains Han characters.

## Out of scope
- Changing `book/script.json`, `book/checks.json`, `book/pictures/*`, scene files, cards, `story.canvas`, vault files, or `.gitignore`.
- New page layouts, covers, illustrations, PDF metadata, or content beyond the title page and per-panel pages.
- Model/network calls (Ollama/Gemini), video, audio, ArcFace, R2/S3 upload, Kling/Veo/Flow, private-repo gates, or changing the sdlc workflows.
- Changing existing stage behavior beyond wiring the new `book` command and adding `reportlab`.

## Open questions
- The approved design does not name the book module, function, or input error. Assumption: `vdlc/book.py`, `BookInputError`, and `book_film(...)` match the naming pattern of earlier stages.
- `film` is the film folder name; `page` is the 1-based PDF page number including the title page (`2` for the first panel). `pages` contains panel pages only, not the title page.
- When both outputs exist, the `exists` skip wins before reading `book/script.json` or `book/checks.json`; missing/unreadable `book/script.json` exits 2 only when the command actually builds.
- If only one output exists, the stage rebuilds both outputs rather than preserving the existing one.
- `--allow-failed` permits missing pictures and failed/missing checks. For an allowed missing picture, the manifest keeps the expected repo-relative path `films/<film>/book/pictures/<panel-id>.jpg` and the PDF page omits the image.
- Missing `book/checks.json` means all `check` values are `null`; malformed/unreadable `book/checks.json` is assumed bad input (exit 2).
- A `book/script.json` with `scenes: []` produces a one-page title PDF and `pages: []`.
