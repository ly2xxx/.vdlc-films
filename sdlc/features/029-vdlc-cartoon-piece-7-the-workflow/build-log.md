# Build log

## Phase 1: Request command

Status: done.

`vdlc_cartoon/request.py` and the command `request`: what a person asked for, from Run workflow's fields, an issue's `film:` line or a reply on the cartoon's pull request.

Deviations: the reply is in the event that GitHub hands over; `--pull` is the pull request as GitHub's API gives it, because a comment's event does not say which branch or repository the pull request comes from, and the fork and branch guards need that. The film of a reply is read from the branch `cartoon/<film>`, not left unknown. `/line` rows go on as they were written, for `lines.edits`; `/lines` with words is a note. A mistake in the request is a reason for the person, not silently `nothing`.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.
