<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#piece-1@572a16c -->
# Intent: VDLC explain piece 1 — read the code

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Someone who wants a guide to how their repository works has more code than any model call can hold: real repositories measured 73,000 to 2 million characters of text, where a full outline alone can be 146,000. Handing everything over also risks sending secrets or private material, and handing over a guessed selection risks a guide built on the wrong files. Without a step that decides what a model may see, every later step would either overrun, guess, or leak.

## Outcome
A new package `vdlc_explain/` gains `scan.py`, whose command `scan` is the one place that decides what a model may see of a repository: which files are eligible, which text is hidden, what an outline of the repository looks like, and which few files may be read in full. It reads only tracked files and never runs, installs or imports the repository's code. Nothing existing changes: `vdlc/`, `vdlc_cartoon/`, their workflows, templates, requirements and the shows are untouched, and any import goes one way only.

## Done when
- `vdlc_explain/scan.py` provides `files(root)`, `mask(text)`, `outline(root, focus)` and `read(root, paths)`, and the command `scan` runs as one step returning `tuple[Report, bool]` with exit codes 0, 1 and 2.
- `files(root)` takes its names only from `git ls-files` and leaves out binaries, lock files, generated and vendored folders, files over 200,000 characters, secret-like files (`.env*`, `*.pem`, `*.key`, `id_*`, `credentials*`) and the folder `docs/explain/`.
- `mask(text)` replaces what looks like a key, token or password value with `[hidden]`.
- `outline(root, focus)` stays within 60,000 characters — README at most 12,000 — covering folder file counts, manifests, workflow and job names, and each file's path, first comment and top-level names, with files near an entry point or named in the README first and whatever is cut counted; `read(root, paths)` delivers at most 12 files with line numbers within 60,000 characters and refuses a path that is not in `files()` or is a link out of the repository.
- `tests/explain/` covers small invented repositories (web app, library, workflows only, documents only, empty), a planted key, a link that leads outside, and a file name with odd characters, all with no network, keys, voice model or browser.
- The existing tests still pass.

## Not in scope
- Any change to `vdlc/`, `vdlc_cartoon/`, their workflows, templates and requirements, or the shows; the explain steps stay a new part beside the old ones.
- Running, installing or importing the repository's code — only tracked files are read.
- The later explain pieces: judging whether a quote supports a claim, writing the guide, the owner's approval gate, and the `docs/explain/` folder on the `explain/guide` branch.
- Other languages, a 20-second teaser, several guides in one repository, and watching for changes by itself.

## Open questions
- The idea does not say what the `scan` step produces beyond its report. Assumption: it reports what a model would be allowed to see; it makes no model call.
- How `focus` reaches `outline` from the command line is unstated. Assumption: it is an optional argument, and without it the ordering rules alone decide.
- "Generated or vendored folders" has no list. Assumption: a fixed set of well-known folder names is used and stated in the report.
- Whether masking applies to everything the module emits is unstated. Assumption: all text leaving the module through the outline and the read paths is masked.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/vdlc-explain.md#rules-for-every-piece`
- `docs/vdlc-explain.md#facts-the-plan-must-not-guess`
- `docs/vdlc-explain.md#piece-1`

