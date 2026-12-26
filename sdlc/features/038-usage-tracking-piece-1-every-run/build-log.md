# Build log

## Phase 1: Notices in docs and templates

Status: done.

Files: `LICENSING.md`, `README.md`, `templates/vdlc-book.yml`, `templates/vdlc-cartoon.yml`, `templates/vdlc-explain.yml`, `tests/test_usage_ping.py`.

The notice says what each run reports, the README's Licence section links it, and so does the opening comment of each workflow that users copy. Nothing is reported yet.

- `python -m pytest tests/test_usage_ping.py tests/test_readme.py tests/test_workflow.py -v`: 107 passed.

Deviations: none.
