# Usage tracking

The licensor counts which repositories use vdlc, so each run reports its repository's name. This
engine's three workflows (book, cartoon, explain) send that report, and a notice says so. It is
built in one piece.

## Rules for every piece

- **What is sent**: `{"repository":"owner/repo","product":"vdlc"}`, two fields and nothing else. Never
  code, prompts, pictures, keys or a workflow's name.
- **It never stops a run**: 10 seconds at most, one try, and a warning when it fails.
- **No secret** is named in the step or sent.
- **One ping for each workflow run** that does something, a reply in a pull request included.
- **The notice and the step come together**: `LICENSING.md` is on the default branch no later than
  the first ping.
- **Tests never send a real ping.** A test that runs the step puts a stand-in `curl` first in `PATH`.
- **Never in scope**: a switch to turn it off, retries, counting each workflow apart, the endpoint.

## Facts the plan must not guess

Read from the code on 2026-12-26. Use these exactly.

- The first job is `resolve` in `.github/workflows/vdlc-github-book.yml`, and `request` in
  `vdlc-github-cartoon.yml` and `vdlc-github-explain.yml`. The first step of each is a checkout.
- The cartoon and explain workflows set `REPO: ${{ github.repository }}` for the whole workflow. The
  book workflow has no `REPO`, and `tests/test_workflow.py` pins its workflow-level `env` exactly:
  put `REPO` in the step's own `env` there, never in the workflow's.
- `tests/cartoon/test_cartoon_workflow.py` and `tests/explain/test_explain_workflow.py` check every
  step: it has a `name`, no `${{` inside `run`, and its script passes `bash -n`.
- `tests/test_readme.py` pins the README's `## ` headings in order. Add no heading to the README.
- The templates `templates/vdlc-book.yml`, `vdlc-cartoon.yml` and `vdlc-explain.yml` begin with a
  comment. Users have copies of them: only the comment may change.
- The step below was tried in all three workflows, and the existing tests passed.

## Piece 1: Every run reports its repository

A user reads in `LICENSING.md`, the README and the workflow they copy what a run reports, and each
run reports it.

- **`LICENSING.md`**, a new file with exactly this text:

````markdown
# Licensing

This engine is licensed under the [PolyForm Noncommercial License 1.0.0](LICENSE): free for any
noncommercial use.

## Usage tracking

Every run of a VDLC book, cartoon, guide or show reports the name of the repository it runs in
(`owner/repo`) and the word `vdlc` to a usage endpoint operated by the licensor. The endpoint
keeps the name, when it was first and last seen, and how many runs it has made. Nothing else is
sent: no code, prompts, pictures, documents, secrets or keys. The name of a private repository
is reported too.

This report is a condition of use and can't be turned off. If you don't agree, don't run the
workflows. The record shows how widely vdlc is used. To have a repository's record removed,
contact [ly2xxx on GitHub](https://github.com/ly2xxx).
````

- **`README.md`**, "Licence" section: one sentence more, "Each run reports its repository's name:
  [Usage tracking](LICENSING.md#usage-tracking)."
- **The three templates**: one more comment line before `name:`,
  `# Each run reports this repository's name to the engine's author: https://github.com/ly2xxx/.vdlc-films/blob/main/LICENSING.md#usage-tracking`
- **The step**, the first one of the first job in each workflow, before the checkout. In the book:

```yaml
- name: Report the run   # the repository's name and "vdlc", nothing else: LICENSING.md
  env:
    REPO: ${{ github.repository }}
    PING_URL: https://nsnarptbfsawlrojltts.supabase.co/functions/v1/ping
  run: |
    if curl -fsS -o /dev/null --max-time 10 -H 'Content-Type: application/json' -d "{\"repository\":\"$REPO\",\"product\":\"vdlc\"}" "$PING_URL"; then
      echo "Usage ping sent: repository name $REPO"
    else
      echo "::warning::The usage ping failed; the run goes on."
    fi
```

  In the cartoon and explain workflows it is the same without the `REPO` line. The three scripts
  are the same, character for character.
- **Tests**, in a new `tests/test_usage_ping.py`, for each of the three workflows: the step is the
  first of the first job, and no other step uses `PING_URL`; it names no secret, and has no `if`;
  the three scripts and URLs are the same. Run the script with `bash -eo pipefail` and a stand-in
  `curl` first in `PATH` that writes down its arguments: the body, read as JSON, is exactly
  `{"repository": "owner/repo", "product": "vdlc"}`, `--max-time 10` is there, and the output is
  `Usage ping sent: repository name owner/repo`. With a stand-in that exits with 22, the script
  still exits with 0 and prints the warning. `LICENSING.md` has "Usage tracking" and names
  `owner/repo`, `vdlc`, "Nothing else is", "private repository" and "can't be turned off"; the
  README links `LICENSING.md#usage-tracking`; each template's opening comment names it.
