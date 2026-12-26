<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#done,docs/vdlc-explain.md#piece-7@412677a -->
## Summary
Adds `.github/workflows/vdlc-github-explain.yml` and `templates/vdlc-explain.yml`, plus `vdlc_explain/request.py` and the `request` command in `vdlc_explain/__main__.py`, so owners can start, revise and film an explain guide from GitHub. The workflow runs the existing explain stages, keeps code reading and key access separate from repository writing, refuses private repositories without `private-ok: true`, and publishes films only as artifacts. No existing `vdlc/`, `vdlc_cartoon/`, workflow, template, requirement or show step changes.

## Behaviour
1. Given a `workflow_dispatch` event and fields `FIELD_FOCUS` and `FIELD_FOR` (possibly empty), when `read_request` is called, then it returns `do` = `start`, `words` = `""`, `focus` = the `FIELD_FOCUS` value, `for` = the `FIELD_FOR` value, and `number` = `""`.
2. Given a `workflow_dispatch` event whose `FIELD_FOR` is not one of `""`, `everyone`, `developer` or `both`, when `read_request` is called, then it raises `ExplainInputError`.
3. Given an issue event whose issue has label `vdlc-explain` and an empty body, when `read_request` is called, then it returns `do` = `start`, `words` = `""`, `focus` = `""`, `for` = `""`, and `number` = the issue number as a string.
4. Given an issue event whose issue has label `vdlc-explain` and body lines `focus: src/lib` and `for: developer`, when `read_request` is called, then `focus` = `src/lib` and `for` = `developer`.
5. Given an issue event without the `vdlc-explain` label, when `read_request` is called, then it returns `do` = `nothing` with empty `words`, `focus`, `for` and `number`.
6. Given a comment event on a pull request whose head branch is exactly `explain/guide`, whose head repository full name equals the event repository full name, and whose author association is `OWNER`, `MEMBER` or `COLLABORATOR`, when the body is `/map add tests`, then `read_request` returns `do` = `map`, `words` = `add tests`, and `number` = the issue number as a string.
7. Given the same authorized comment context, when the body is `/line`, then `read_request` returns `do` = `line` and `words` = `""`.
8. Given the same authorized comment context, when the body is `/lines add detail`, then `read_request` returns `do` = `lines` and `words` = `add detail`.
9. Given the same authorized comment context, when the body is `/film`, then `read_request` returns `do` = `film` and `words` = `""`.
10. Given the same authorized comment context, when the body is `/map` with no note or `/lines` with no note, then `read_request` raises `ExplainInputError`.
11. Given a comment event on a pull request whose head branch is not exactly `explain/guide`, when the body is a valid reply, then `read_request` returns `do` = `nothing`.
12. Given a comment event on `explain/guide` whose author association is not `OWNER`, `MEMBER` or `COLLABORATOR`, when the body is a valid reply, then `read_request` returns `do` = `nothing`.
13. Given a comment event on `explain/guide` from a head repository whose full name differs from the event repository full name, when the body is a valid reply, then `read_request` returns `do` = `nothing`.
14. Given a comment event on `explain/guide` with an unrecognised body, when `read_request` is called, then `do` = `nothing`.
15. Given an event with `repository.private` true and fields without `private-ok` equal to `true`, when `read_request` is called, then it raises `ExplainInputError` with a reason that names private repositories.
16. Given an event with `repository.private` true and fields `private-ok` equal to `true`, when `read_request` is called, then it does not raise for privacy.
17. Given `GITHUB_EVENT_PATH` pointing to a valid event and `GITHUB_OUTPUT` pointing to a file, when `request_run` is called, then it writes every key of its returned dict (`do`, `words`, `focus`, `for`, `number`) to the output file in the `output` format and returns a `Report` whose success flag is true.
18. Given `read_request` raises `ExplainInputError`, when `__main__.py` runs the `request` command, then it writes a single output named `problem` containing the exception message and exits with code 2.
19. Given the workflow file `.github/workflows/vdlc-github-explain.yml`, when parsed as YAML, then it has a `workflow_dispatch` trigger with string inputs `focus` and `for`, an `issues` trigger for the `vdlc-explain` label, and an `issue_comment` trigger.
20. Given the workflow file, when read as text, then it does not hard-code a default branch name and refers to `github.event.repository.default_branch` or the equivalent event field.
21. Given the workflow file, when parsed, then any job that holds `OLLAMA_API_KEY` or runs `python -m vdlc_explain scan` or `python -m vdlc_explain map` has `permissions: contents: read` and no `contents: write` permission.
22. Given the workflow file, when parsed, then the job that runs `python -m vdlc_explain map` checks out the default branch of the event repository and not `explain/guide`.
23. Given the workflow file, when parsed, then it contains a step that runs `python -m vdlc_explain map` followed by `python -m vdlc_explain lines` when the request output `do` is `map`.
24. Given the workflow file, when parsed, then it contains a step that runs `python -m vdlc_explain check` before any step that runs `python -m vdlc_explain film`, and the film step runs only when the check step succeeds.
25. Given a repository with `docs/explain/` but no `docs/explain/map.json`, when `python -m vdlc_explain check` runs in it, then it exits with code 2 and its report includes a message that `map.json` is missing.
26. Given the workflow file, when parsed, then the artifact upload step for film files has `retention-days: 90`.
27. Given the workflow file, when read as text, then it contains a comment body that tells the reader to attach a film to a comment so GitHub plays it.
28. Given the workflow file, when parsed, then a failing stage posts exactly one comment containing the stage name and the failure reason, and every step that pushes to the repository targets the branch `explain/guide`.
29. Given `templates/vdlc-explain.yml`, when parsed as YAML, then it calls `.github/workflows/vdlc-github-explain.yml` and passes a boolean input `private-ok` defaulting to false.
30. Given the pre-change repository files `vdlc/`, `vdlc_cartoon/`, their workflows, templates and requirements, when the change is applied, then those files are byte-identical to the copy from before the change.

## Interfaces

**`vdlc_explain/request.py`** — new module.

- `HEARD: tuple[str, ...] = ("OWNER", "MEMBER", "COLLABORATOR")`
- `STEPS: tuple[str, ...] = ("start", "map", "line", "lines", "film")`
- `REPLIES: dict[str, str] = {"/map": "map", "/line": "line", "/lines": "lines", "/film": "film"}`
- `def read_reply(text: str) -> tuple[str, str] | None`
- `def read_request(event: dict[str, Any], fields: dict[str, str], pull: dict[str, Any] | None = None) -> dict[str, str]`
- `def request_run(pull_file: str | None = None) -> tuple[Report, bool]`
- `def output(values: dict[str, str]) -> None`

`read_request` returns a dict with exactly the keys `do`, `words`, `focus`, `for`, `number`, all strings. It raises `ExplainInputError` (from `vdlc_explain.scan`) for an invalid `for` value, a missing note after `/map` or `/lines`, a private repository without `private-ok: true`, and any other malformed request. `read_reply` raises `ExplainInputError` for `/map` and `/lines` without a note. `request_run` reads `GITHUB_EVENT_PATH`, optional `--pull` file, and fields from `FIELD_FOCUS`, `FIELD_FOR`, `FIELD_PRIVATE_OK`; it writes outputs via `output` and returns a `Report` named `"VDLC explain"`.

**`vdlc_explain/__main__.py`** — existing file, change.

- `build_parser()` gains a `request` subcommand with optional `--pull FILE`.
- `run(args)` handles `args.command == "request"` by calling `request_run(args.pull)`; on `ExplainInputError` it writes `problem` via `request.output` and returns 2; otherwise it returns 0 or 1 from the report.
- `main(argv)` keeps its existing signature.

**`.github/workflows/vdlc-github-explain.yml`** — new file. Trigger interface: `workflow_dispatch` inputs `focus` (string, default `""`) and `for` (string, default `""`); `issues` for label `vdlc-explain`; `issue_comment` for created comments. The workflow reads the request outputs `do`, `words`, `focus`, `for`, `number`, `problem`.

**`templates/vdlc-explain.yml`** — new file. Caller interface: invokes `.github/workflows/vdlc-github-explain.yml`; accepts input `private-ok` (boolean, default false) and forwards optional `focus` and `for`.

## Out of scope
- Changing existing `vdlc/`, `vdlc_cartoon/`, their workflows, templates, requirements, the shows, or the setup's existing book, cartoon and show steps.
- Writing or changing the explain scan, map, page, lines, sound or film stages; this piece only exposes them through the workflow and request handling.
- Other languages, a 20-second teaser, several guides in one repository, or watching for changes by itself.
- Committing or automatically posting films, or adding a new guide format.

## Open questions
- The design names `request.py` without a folder. Assumed `vdlc_explain/request.py` because the command is `python -m vdlc_explain request`.
- The design says “the stages at the top of this page” without repeating them. Assumed the workflow calls the existing explain stages in the order listed in `docs/vdlc-explain.md`.
- The design says “the final comment” without naming the thread. Assumed it is posted to the issue or pull request that started the run.
- Assumed `/map` and `/lines` require a non-empty note, and `/line` carries its text as `words`, following the intent's `/map note` and `/lines note` forms.
- Assumed the private check is performed in `read_request` using a `private-ok` field, so it can be tested without network access.
- Assumed every `workflow_dispatch` run starts with `do` = `start`; the intent lists only optional `focus` and `for`, not a step input.
