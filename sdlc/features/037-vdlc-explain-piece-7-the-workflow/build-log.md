# Build log

## Phase 1: Request parsing

Status: done.

`read_request` tells what an event asks for: Run workflow's fields, an issue with the label, or a reply on the guide's own pull request by an owner, member or collaborator. `refuse` stops for a private repository whose owner has not allowed it, and for a docs/explain that is somebody else's.

Deviations: `for` is "both" when nothing is said. An issue is not asked for its label again, because the caller starts only on the label that was just added. A "/map" without words draws the map again from the newest code; "/lines" needs words. What stands below a rule (---) in a reply is a signature and is not read.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.

## Phase 2: Request command

Status: done.

`python -m vdlc_explain request [--pull FILE]` writes the answer as outputs. Every command now also writes the reason of a failure as the output problem.

Deviations: on a refusal the issue's or pull request's number is written too, so that the reason can be posted there, but only when the reply was from somebody who is heard. Outputs use the heredoc form with a random end, because a reply has several lines.

Checked with `sdlc_stage.py verify --phase 2`: exit code 0.
