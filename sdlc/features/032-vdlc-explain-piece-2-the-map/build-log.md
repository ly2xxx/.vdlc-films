# Build log

## Phase 1: Map document validation and stale-quote check

Status: done.

`check_map(answer, root)` accepts only what the map may hold: known fields, words within their limits, exact quotes from files that may be read. `python -m vdlc_explain check` needs no key: it fails when a quote is gone from today's code.

Deviations: the names are `check_map`, `check_repo`, `read_map`, `write_map`, `claims`, `locate`, `walk`, `usable`. A missing or unreadable map.json is an input error (exit 2), like the other missing inputs. When every quote is still there but on another line, check writes the new line numbers; otherwise it writes nothing. A word needs no quote, but the repository must use it.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.
