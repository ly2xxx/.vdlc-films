<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-4@a9d5409 -->
## Summary
Add a `refs` command that generates one approved reference sheet for each character and prop used by `book/script.json`, saved under `cards/refs/`. It records each passing sheet in the card’s `face_refs` or `refs` front matter only, skips cards with personal references, and leaves existing tests and all other card text unchanged.

## Behaviour
1. Given a film with `films/<film>/book/script.json`, when `python -m vdlc refs films/<film>` runs, then the selected cards are exactly the unique character ids in all panels’ `characters` lists and the unique prop ids in all panels’ `props` lists.
2. Given a selected character card with an empty `face_refs` list and no `cards/refs/<card-id>.jpg`, when the command runs and the vision check passes, then it writes `cards/refs/<card-id>.jpg` as a JPEG at quality 85 with aspect 3:2.
3. Given a selected prop card with an empty `refs` list and no `cards/refs/<card-id>.jpg`, when the command runs and the vision check passes, then it writes `cards/refs/<card-id>.jpg` as a JPEG at quality 85 with aspect 3:2.
4. Given a selected character card, when its image-generation prompt is built, then the prompt contains the card’s prompt text, the style tokens, a neutral background, and front, three-quarter and side views.
5. Given a selected prop card, when its image-generation prompt is built, then the prompt contains every `Form` value from the prop card’s `| Form |` table and asks that the emblem be visible.
6. Given a generated sheet, when it is checked, then the command sends the sheet image and a vision prompt to `ollama.chat` with model `VDLC_VISION_MODEL`, and the vision prompt asks that the sheet match the card text and have no text artefacts, and for a character card that it show one person.
7. Given a vision check fails and fewer than two redraws have been made, when the command handles the failure, then it calls image generation again with the same card inputs and rechecks, up to two redraws (three generations total).
8. Given a sheet still fails after two redraws, when the command finishes that card, then it reports the card failed, leaves the card’s `face_refs`/`refs` and any earlier sheet unchanged, and the command exits 1.
9. Given a generated sheet passes the vision check, when the card is a character, then only the `face_refs:` line’s YAML value becomes a one-item sequence containing `cards/refs/<card-id>.jpg`, preserving any trailing `# comment`, and every other byte in the card file is unchanged.
10. Given a generated sheet passes the vision check, when the card is a prop, then only the `refs:` line’s YAML value becomes a one-item sequence containing `cards/refs/<card-id>.jpg`, preserving any trailing `# comment`, and every other byte in the card file is unchanged.
11. Given a selected card whose `face_refs` or `refs` list is non-empty, when the command runs with or without `--force`, then it does not generate a sheet, does not write `cards/refs/<card-id>.jpg`, does not change the card, and reports the card skipped.
12. Given `cards/refs/<card-id>.jpg` already exists for a selected card whose ref list is empty, when the command runs without `--force`, then it reports `exists`, does not generate, and leaves the card unchanged.
13. Given `--force` and a selected card whose ref list is empty and `cards/refs/<card-id>.jpg` exists, when the command runs, then it regenerates, replaces the sheet only after the vision check passes, and updates only the ref key.
14. Given `book/script.json` has no panels or no selected character/prop ids, when the command runs, then it writes no sheets, changes no cards, and exits 0.
15. Given `films/<film>/book/script.json` is missing or invalid, or `load_film` cannot find the film folder or `scenes/`, or a selected id has no matching card, when the command runs, then it exits 2 and writes no sheets.
16. Given any image-generation or vision-check prompt contains a term from `cards/rules/ip-blocklist.md`, when the command runs, then it exits 1 naming the term and writes no sheet or front-matter change.
17. Given `GITHUB_STEP_SUMMARY` is set, when the command runs, then it appends its Markdown report to that file.
18. Given the existing test suite, when `python -m pytest -q` runs, then all existing tests pass.

## Interfaces
### `vdlc/gemini.py`
Add:

```python
def generate(
    prompt: str,
    refs: list[tuple[Path, str]],
    aspect: str,
    size: str,
    post_json: Callable[[str, dict[str, str], dict], dict] | None = None,
) -> bytes
```

- `prompt` is the already-linted image-generation prompt.
- `refs` is the list of `(path, kind)` reference images; this stage passes an empty list because cards with non-empty reference lists are skipped. Allowed `kind` values are not specified; see Open questions.
- This stage calls it with `aspect="3:2"` and `size="1K"`.
- When `post_json` is `None`, use `vdlc.ollama.post_json` as the injectable sender.
- It calls `POST https://generativelanguage.googleapis.com/v1beta/interactions` with `x-goog-api-key`, `model`, `input` and `response_format` as in Facts, and returns the decoded bytes of the last image block in `response["steps"][*]["content"]`.
- The refs stage writes the returned bytes with Pillow as JPEG quality 85.

### `vdlc/__main__.py`
- `build_parser()` adds a `refs` subcommand that takes the film path and `--force`, matching the existing `script`/`canvas` command surface.
- `main(argv)` dispatches the `refs` command and returns 0 for passed, 1 for failed, 2 for bad input.

The approved design does not name a separate stage module or stage-function name for `refs` orchestration; see Open questions.

## Out of scope
- Producing final book pictures or pages, or using any image model outside the reference-sheet stage.
- Changing style cards, prompt text, other front-matter keys, or existing personal reference images.
- Rewriting existing cards except for the single `face_refs` or `refs` front-matter value where a sheet is recorded.
- Changing `.gitignore` or allowing PNG outputs.
- Video, audio, local ML models, R2/S3 upload, Kling/Veo/Flow, private-repo gates, SDLC repositories or gateways, or SDLC workflows.
- Adding network access, secrets, or manual steps to tests.

## Open questions
- **Refs stage module/function name.** The approved design names only `vdlc/gemini.py` `generate` and the CLI `refs`; it does not name the orchestration function or module. Assumption: add the dispatch in `vdlc/__main__.py`; the plan may put orchestration in a new module without changing the CLI contract.
- **Vision-check reply schema.** The approved design does not give the JSON keys for the vision check. Assumption: `ollama.chat(..., as_json=True)` returns a JSON object and the plan must define the exact keys; a sheet passes only when the reply explicitly reports matching card text, no text artefacts, and, for characters, one person. Tests will fake that reply.
- **Style tokens when multiple styles exist.** Assumption: for a selected card, use the prompt text of the style card or cards linked by the scenes whose panels use that card, in scene order; if no style card resolves, treat it as bad input and exit 2.
- **`generate` reference `kind` values.** Not specified. Assumption: this stage passes `refs=[]`; no `kind` value is used.
- **Front-matter path form.** Assumption: the list item is the repo-relative POSIX string `cards/refs/<card-id>.jpg`; only the YAML value on that key line changes, preserving any trailing comment and all other bytes.
- **Failed sheet artifact.** Assumption: write the final `cards/refs/<card-id>.jpg` only after the vision check passes; on failure, any previous sheet and the card front matter stay unchanged.
- **Missing or invalid `book/script.json`.** Assumption: bad input, exit 2, no writes.
