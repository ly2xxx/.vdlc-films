# Build log: 005-vdlc-book-piece-5-scene-pictures

## Phase 1: CLI, script loading, and JPEG writing

Status: passed. Files changed: vdlc/pictures.py, vdlc/__main__.py, tests/test_pictures.py.

Added `vdlc/pictures.py` with script panel loading, atomic RGB JPEG and `checks.json` writing, and a first `pictures_film` that draws each missing panel (or every panel with `--force`, or the one named by `--panel`). The CLI gains `pictures` with `--force` and `--panel`; `PicturesInputError` exits 2.

Commands:
- `python3 ../.github/actions/sdlc-stage/sdlc_stage.py verify --test-command 'python -m pytest -q' --feature 005-vdlc-book-piece-5-scene-pictures --phase 1` → Result: PASSED (4 passed).

Deviations:
- Tests use small recording fakes (`FakeGenerate`, `FakeChat`) with a `call_count` property instead of `unittest.mock`, so later phases can check prompts and refs per call.
- `_read_panels` also requires each panel's `id` and `shot` to be text, so a malformed script exits 2 rather than failing later.
