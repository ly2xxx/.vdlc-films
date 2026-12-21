# Build log: 014-vdlc-qc-piece-3-quality-control

## Phase 1: Quality-control documentation and header

Status: done. Files changed: `README.md`, `.github/workflows/vdlc-github-book.yml` (header comment only), `tests/test_readme.py`.

README gains `## Quality control` between `## Sketch draft` and `## Outputs` (the wait, `VDLC_QC_MINUTES` 0–300 default 60, the `qc.md` format, timeout and skip), a `VDLC_QC_MINUTES` row in the setup table, and "What it does" now names `6 · ⏸ Quality control` and `7 · ✋ Open the pull request`. The workflow header lists `VDLC_QC_MINUTES` among the optional variables.

Commands:
- `python -m pytest tests/test_readme.py -v`: 14 passed.
- `sdlc_stage.py verify --test-command "python -m pytest -q" --feature 014-vdlc-qc-piece-3-quality-control --phase 1`: exit 0.

Deviations:
- `test_workflow_header_lists_qc_minutes` splits the workflow at `"\njobs:"`, not `"jobs:"`: the header comment's caller example already contains `#   jobs:`, so the plan's split stopped before the optional-variables line and the test failed against correct code.
- The README section adds two sentences beyond the plan's text: who writes the report (the `vdlc-github-book` skill, what it may change), and that a failed rebuild fails the job with no pull request (spec behaviour 9).
