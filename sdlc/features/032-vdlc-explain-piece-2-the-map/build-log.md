# Build log

## Phase 1: Map document validation and stale-quote check

Status: done.

`check_map(answer, root)` accepts only what the map may hold: known fields, words within their limits, exact quotes from files that may be read. `python -m vdlc_explain check` needs no key: it fails when a quote is gone from today's code.

Deviations: the names are `check_map`, `check_repo`, `read_map`, `write_map`, `claims`, `locate`, `walk`, `usable`. A missing or unreadable map.json is an input error (exit 2), like the other missing inputs. When every quote is still there but on another line, check writes the new line numbers; otherwise it writes nothing. A word needs no quote, but the repository must use it.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.

## Phase 2: Three-call map pipeline and `map` command

Status: done.

`python -m vdlc_explain map [--focus F] [--note TEXT]` makes three calls: which files to read, the map, and whether each quote shows its claim. A broken rule gets one retry with the reasons.

Deviations: `chat`'s `post_json` is the function that sends, not a schema, so tests pass a `Model` there. The function is `map_repo`. `left_out` holds sentences for the owner, not claim names. A map whose traveller is refused still stands. A folder path of an outside part is not explained. The map's repository name comes from GITHUB_REPOSITORY or the remote.

Checked with `sdlc_stage.py verify --phase 2`: exit code 0.

## Phase 3: Privacy, secrets, untrusted repository text and no execution

Status: done.

Tests that text in a repository gives no orders, a secret file is not read even when the model asks for it, a key never reaches the model, the code is never run, and check asks no model.

Deviations: map.py needed no change, because `scan.py` (piece 1) already skips secret files and hides values. A private repository is refused by the workflow (piece 7), before anything is read, as the design says; this command has no flag for it.

Checked with `sdlc_stage.py verify --phase 3 --full`: exit code 0.
