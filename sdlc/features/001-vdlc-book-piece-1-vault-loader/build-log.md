# Build log: 001-vdlc-book-piece-1-vault-loader

## Phase 1: Config, lint and report foundations

Status: passed. Files: requirements.txt, vdlc/__init__.py, vdlc/config.py, vdlc/lint.py, vdlc/report.py, tests/test_config.py, tests/test_lint.py, tests/test_report.py.

Added the package marker, `load_config()` with the documented model/host/key defaults, the IP blocklist parser and case-insensitive `lint_prompt`, and the Markdown `Report` that prints and appends to `GITHUB_STEP_SUMMARY`.

- `sdlc_stage.py verify --feature 001-vdlc-book-piece-1-vault-loader --phase 1` → passed (`python -m pytest tests/test_config.py tests/test_lint.py tests/test_report.py -v`: 8 passed).

Deviations: none.

## Phase 2: Vault loader and shared fixture

Status: passed. Files: vdlc/vault.py, tests/conftest.py, tests/test_vault.py.

Added `load_film()` with `Scene`, `Card` and `Film` dataclasses, front-matter and section parsing, compiled prompt text per card type, and `Film.resolve_link` plus the module wrapper. The `vault` fixture copies film 001 and `cards/` into `tmp_path` and changes into it.

- `sdlc_stage.py verify --feature 001-vdlc-book-piece-1-vault-loader --phase 2` → passed (`python -m pytest tests/test_vault.py -v`: 7 passed).

Deviations: none.

## Phase 3: `check` subcommand and failure/warning report

Status: passed. Files: vdlc/__main__.py, tests/test_main.py.

Added the argparse entry point with the `check` subcommand. `check_film` reports missing card links, missing sketches, canvas file nodes pointing at missing files and blocked terms in card prompt text as failures, and `[guess:` counts per scene as warnings. Film 001 checks clean (exit 0, six guess warnings).

- `sdlc_stage.py verify --feature 001-vdlc-book-piece-1-vault-loader --phase 3` → phase Verify passed (`python -m pytest tests/test_main.py -v`: 10 passed). Its scope line flagged only local `__pycache__` files, which were removed and are not committed.
- `python -m vdlc check films/001-walter-dad` → exit 0.

Deviations: none.

## Phase 4: Ollama client and final feature gate

Status: passed. Files: vdlc/ollama.py, tests/test_ollama.py.

Added `chat()`, which posts to `{OLLAMA_HOST}/api/chat` with the bearer key, asks for JSON, parses the reply and retries exactly once on invalid JSON, plus the default urllib `post_json` transport (never called by tests).

- `sdlc_stage.py verify --feature 001-vdlc-book-piece-1-vault-loader --phase 4 --full` → passed: whole suite `python -m pytest -q` 28 passed, and the Verify blocks of phases 1–4 all passed.

Deviations: none.
