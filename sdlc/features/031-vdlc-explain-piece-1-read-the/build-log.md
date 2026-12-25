# Build log

## Phase 1: Eligible tracked files

Status: done.

`files(root)` lists the tracked text files that people write, without binaries, lock files, made folders, secrets and `docs/explain/`.

Deviations: links are left out of the list altogether, not only refused when they lead outside. More secret-like names are known (`.npmrc`, `.netrc`, key stores). A file that is not UTF-8 counts as binary. The error is `ExplainInputError`, a `ValueError`. The fixture is `repository`, not `make_repo`.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.

## Phase 2: Masking and bounded reads

Status: done.

`mask(text)` hides keys, tokens and passwords; `read(root, paths)` gives the first 12 files with line numbers in at most 60,000 characters.

Deviations: a value is hidden when it looks like a secret, not after every name with KEY in it, so that `key = get(name)` and `${{ secrets.X }}` stay readable; known key shapes are hidden wherever they stand. A file that is cut says so in the text. Every file starts with `=== path`.

Checked with `sdlc_stage.py verify --phase 2`: exit code 0.
