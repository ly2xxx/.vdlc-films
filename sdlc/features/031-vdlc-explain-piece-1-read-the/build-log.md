# Build log

## Phase 1: Eligible tracked files

Status: done.

`files(root)` lists the tracked text files that people write, without binaries, lock files, made folders, secrets and `docs/explain/`.

Deviations: links are left out of the list altogether, not only refused when they lead outside. More secret-like names are known (`.npmrc`, `.netrc`, key stores). A file that is not UTF-8 counts as binary. The error is `ExplainInputError`, a `ValueError`. The fixture is `repository`, not `make_repo`.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.
