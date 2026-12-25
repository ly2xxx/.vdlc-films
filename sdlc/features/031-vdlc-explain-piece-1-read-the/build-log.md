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

## Phase 3: Bounded outline

Status: done.

`outline(root, focus)` gives the README, the folders with their numbers of files, the manifests, the workflows and the files with first comment and names, in at most 60,000 characters.

Deviations: workflows are read with yaml, which the requirements already have. A focus is a folder and refuses anything else; its files come first. Of files with the same name three are shown, of one folder's documents and data ten: the rest is counted.

Checked with `sdlc_stage.py verify --phase 3`: exit code 0.

## Phase 4: `scan` step and command exit codes

Status: done.

`python -m vdlc_explain [--root R] scan [--focus F] [--read PATH...] [--out FILE]` prints the report and exits 0, 1 or 2.

Deviations: the root is an option with the default `.`, like the cartoon's command. A repository without a readable file is a failure (exit 1). The report is printed with `Report.emit()`.

Checked with `sdlc_stage.py verify --phase 4 --full`: exit code 0.
