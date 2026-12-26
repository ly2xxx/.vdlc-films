# Build log

## Phase 1: Notices in docs and templates

Status: done.

Files: `LICENSING.md`, `README.md`, `templates/vdlc-book.yml`, `templates/vdlc-cartoon.yml`, `templates/vdlc-explain.yml`, `tests/test_usage_ping.py`.

The notice says what each run reports, the README's Licence section links it, and so does the opening comment of each workflow that users copy. Nothing is reported yet.

- `python -m pytest tests/test_usage_ping.py tests/test_readme.py tests/test_workflow.py -v`: 107 passed.

Deviations: none.

## Phase 2: Report step in the three workflows

Status: done.

Files: `.github/workflows/vdlc-github-book.yml`, `.github/workflows/vdlc-github-cartoon.yml`, `.github/workflows/vdlc-github-explain.yml`, `tests/test_usage_ping.py`.

The first step of each workflow's first job sends the repository's name and `vdlc`, and goes on with a warning when that fails. The three scripts are the same.

- `python -m pytest tests/test_usage_ping.py tests/test_workflow.py tests/cartoon/test_cartoon_workflow.py tests/explain/test_explain_workflow.py -v`: 106 passed.

Deviations: none.

## Phase 3: Ping payload and failure proof

Status: done.

Files: `tests/test_usage_ping.py`.

The tests run the step's script with a stand-in `curl`: it sends exactly the two fields, says what it sent, and ends well with a warning when the report fails.

- `python -m pytest tests/test_usage_ping.py -v`: 8 passed.
- The full check (`--full`): the whole suite 1169 passed and 32 skipped, phases 1 to 3 passed.

Deviations: none.
