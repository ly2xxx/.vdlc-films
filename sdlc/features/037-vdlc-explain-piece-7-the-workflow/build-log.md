# Build log

## Phase 1: Request parsing

Status: done.

`read_request` tells what an event asks for: Run workflow's fields, an issue with the label, or a reply on the guide's own pull request by an owner, member or collaborator. `refuse` stops for a private repository whose owner has not allowed it, and for a docs/explain that is somebody else's.

Deviations: `for` is "both" when nothing is said. An issue is not asked for its label again, because the caller starts only on the label that was just added. A "/map" without words draws the map again from the newest code; "/lines" needs words. What stands below a rule (---) in a reply is a signature and is not read.

Checked with `sdlc_stage.py verify --phase 1`: exit code 0.
