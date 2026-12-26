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

## Phase 3: Workflow and caller template

Status: done.

The workflow in eight steps, seen as jobs on GitHub: read the request, draw the map, write the words, draw the stills, open the pull request; after /film: voices, sound, film, links. The caller for any repository is templates/vdlc-explain.yml.

Deviations: the workflow is called with workflow_call only; Run workflow, the label and the replies are the caller's, as for the book and the cartoon. Map, words, stills and saving are jobs of their own, not one: the one that saves is the only one that may write, and it has neither the key nor the code to explain. /film runs check in the first job of the film, before a voice is recorded. No test compares the old files with the tag (a checkout on GitHub has none); the scope check does. The script that saves the guide is tested for real, on a repository made for the test.

Checked with `sdlc_stage.py verify --phase 3 --full`: exit code 0.
