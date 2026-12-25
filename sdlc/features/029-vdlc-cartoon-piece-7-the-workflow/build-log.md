# Build log

## Phase 1: Request command

Status: done.

`vdlc_cartoon/request.py` and the command `request`: what a person asked for, from Run workflow's fields, an issue's `film:` line or a reply on the cartoon's pull request.

Deviations: the reply is in the event that GitHub hands over; `--pull` is the pull request as GitHub's API gives it, because a comment's event does not say which branch or repository the pull request comes from, and the fork and branch guards need that. The film of a reply is read from the branch `cartoon/<film>`, not left unknown. `/line` rows go on as they were written, for `lines.edits`; `/lines` with words is a note. A mistake in the request is a reason for the person, not silently `nothing`.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.

## Phase 2: Page and multiple line edits

Status: done.

`vdlc_cartoon/page.py` and the command `page` write the pull request's text; `lines.edits` applies several `/line` rows of one reply by the numbers the author sees.

Deviations: there is no `replies.md`: "the replies" of the design are the four commands the author can use, and the comments themselves stay on the pull request. `--address`, `--video` and `--run` take a value: where the stills are, the video's link and the run. A still is a `.jpg`, as piece 6 writes it.

Checked with `sdlc_stage.py verify --phase 2`: exit code 0.

## Phase 3: Reusable workflow, save action and actionlint allowance

Status: done.

`.github/workflows/vdlc-github-cartoon.yml` runs the ten jobs of the design, `cartoon-save` commits only the cartoon's folder, and `.github/actionlint.yaml` allows the two `job` fields that actionlint 1.7.7 doesn't know.

Deviations: the acting is planned before the stills, which show it; `/line` starts at job 2 and `/acting` at job 3, as the design says, not at job 1; nothing is committed after a film, so a video always belongs to the commit it was made from; the pull request's title and text come from the command `page`; every job has only the permissions it needs, instead of all of them for the whole workflow; a job that fails hands its own reason to **Say what went wrong**. The actionlint file ignores the two messages by their text, because `config-variables`, which the plan names, is for `vars`.

Checked with `sdlc_stage.py verify --phase 3`: exit code 0.

## Phase 4: Studio caller template and final integration checks

Status: done.

`templates/vdlc-cartoon.yml`: a studio starts a cartoon with Run workflow, the label `vdlc-cartoon` or a reply on the pull request.

Deviations: only the event of adding the label starts a run, because GitHub sends that event for an issue that is opened with the label too, and both would start it twice; the one secret is passed by its name instead of all of them; one run at a time for each pull request, issue or film; `step` offers `lines`, `acting` and `film`.

Checked with `sdlc_stage.py verify --phase 4 --full`: exit code 0.
