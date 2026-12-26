<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/usage-tracking.md#rules-for-every-piece,docs/usage-tracking.md#facts-the-plan-must-not-guess,docs/usage-tracking.md#piece-1@47d95fb -->
## Summary
This change adds a usage ping as the first step of the first job in the book, cartoon, and explain workflows, sending only the repository name and product `vdlc`. It adds matching usage-tracking notices to `LICENSING.md`, the README Licence section, and the three templates. It also adds `tests/test_usage_ping.py` to prove the payload, failure behavior, and documentation without real network calls.

## Behaviour
1. Given the repository root, when `LICENSING.md` is read, then it exists and its content equals the approved Licensing and Usage tracking text shown in **Interfaces**.
2. Given `README.md`, when the existing Licence section is read, then it contains exactly `Each run reports its repository's name: [Usage tracking](LICENSING.md#usage-tracking).`
3. Given `README.md`, when its level-2 headings are read, then this change adds no heading and keeps the existing heading order.
4. Given any of `templates/vdlc-book.yml`, `templates/vdlc-cartoon.yml`, or `templates/vdlc-explain.yml`, when the comment immediately before `name:` is read, then it contains the exact added line `# Each run reports this repository's name to the engine's author: https://github.com/ly2xxx/.vdlc-films/blob/main/LICENSING.md#usage-tracking`.
5. Given `.github/workflows/vdlc-github-book.yml`, when the first job `resolve` is inspected, then its first step is named `Report the run` and comes before the checkout step.
6. Given `.github/workflows/vdlc-github-cartoon.yml` or `.github/workflows/vdlc-github-explain.yml`, when the first job `request` is inspected, then its first step is named `Report the run` and comes before the checkout step.
7. Given the book report step, when its `env` is read, then it contains exactly `REPO: ${{ github.repository }}` and `PING_URL: https://nsnarptbfsawlrojltts.supabase.co/functions/v1/ping`, with no other environment entry.
8. Given the cartoon or explain report step, when its own `env` is read, then it contains exactly `PING_URL: https://nsnarptbfsawlrojltts.supabase.co/functions/v1/ping` and no `REPO` entry, relying on the existing workflow-level `REPO`.
9. Given any of the three report steps, when its YAML is read, then it has no `if` key, contains no `secrets.` reference, and has exactly one `curl` command in its `run` script.
10. Given any of the three report steps, when its `run` script is read, then it includes `--max-time 10` and contains no retry loop or second `curl` attempt.
11. Given the three report steps, when their `run` scripts are compared, then all three are character-for-character identical and use the approved script.
12. Given all steps in each of the three workflows, when `PING_URL` is searched, then only the `Report the run` step uses it.
13. Given the approved report script, when it is run with `bash -eo pipefail` and a stand-in `curl` first in `PATH` that records its arguments and exits 0, then the recorded request body parses as JSON to exactly `{"repository":"owner/repo","product":"vdlc"}`.
14. Given the same successful stand-in run, when the script finishes, then its exit status is 0 and stdout is exactly `Usage ping sent: repository name owner/repo`.
15. Given the approved report script, when it is run with a stand-in `curl` first in `PATH` that exits 22, then the script exits 0 and stdout contains `::warning::The usage ping failed; the run goes on.`
16. Given a workflow run that reaches its first job, when the job starts, then the report step runs once before the checkout, including runs started by a pull-request reply for cartoon and explain.
17. Given `tests/test_usage_ping.py`, when the test suite runs, then every execution of the report script puts a stand-in `curl` first in `PATH` and never contacts the real endpoint.
18. Given `tests/test_usage_ping.py`, when it runs, then it asserts criteria 1–15 for the three named workflows, `LICENSING.md`, `README.md`, and the three templates.
19. Given the existing test suite, when it is run without network access, secrets, or manual steps, then it passes.

## Interfaces
Python API: no exported functions, classes, parameters, or return types are added or changed. `tests/test_usage_ping.py` is a new pytest module; its individual test-function names are not prescribed by the approved design.

**`LICENSING.md` (new file)**

Exact content:

```markdown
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
```

**`.github/workflows/vdlc-github-book.yml`**

In job `resolve`, insert as the first step, before checkout:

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

**`.github/workflows/vdlc-github-cartoon.yml` and `.github/workflows/vdlc-github-explain.yml`**

In each first job `request`, insert as the first step, before checkout:

```yaml
- name: Report the run   # the repository's name and "vdlc", nothing else: LICENSING.md
  env:
    PING_URL: https://nsnarptbfsawlrojltts.supabase.co/functions/v1/ping
  run: |
    if curl -fsS -o /dev/null --max-time 10 -H 'Content-Type: application/json' -d "{\"repository\":\"$REPO\",\"product\":\"vdlc\"}" "$PING_URL"; then
      echo "Usage ping sent: repository name $REPO"
    else
      echo "::warning::The usage ping failed; the run goes on."
    fi
```

The `run` scripts in all three workflows must be identical character for character. The URL must be identical in all three. The cartoon and explain steps use their existing workflow-level `REPO: ${{ github.repository }}`.

**`README.md`**

Append exactly this sentence to the existing Licence section:

`Each run reports its repository's name: [Usage tracking](LICENSING.md#usage-tracking).`

Do not add or change any README heading.

**`templates/vdlc-book.yml`, `templates/vdlc-cartoon.yml`, `templates/vdlc-explain.yml`**

In each file, add exactly this comment line immediately before `name:`:

`# Each run reports this repository's name to the engine's author: https://github.com/ly2xxx/.vdlc-films/blob/main/LICENSING.md#usage-tracking`

**`tests/test_usage_ping.py` (new file)**

No exported API. The module must contain automated tests covering the workflow, documentation, template, success, and failure checks in **Behaviour**, executing the report script only with a stand-in `curl` first in `PATH`.

## Out of scope
Any data beyond the repository name and product `vdlc`; code, prompts, pictures, documents, secrets, keys, or workflow names are never sent.
A switch to turn tracking off.
Retries.
Counting each workflow separately.
Changing the usage endpoint.
Real network calls in tests.
Workflows or templates beyond `vdlc-github-book.yml`, `vdlc-github-cartoon.yml`, `vdlc-github-explain.yml`, `templates/vdlc-book.yml`, `templates/vdlc-cartoon.yml`, and `templates/vdlc-explain.yml`.
A fourth workflow change for the licensing text’s mention of “show”.
Changes to template files outside their opening comment.
Changes to README headings.
Changes to existing workflow triggers, permissions, job ordering, or other steps beyond inserting the report step as the first step of the first job.

## Open questions
Does the word “show” in the approved licensing text require a fourth workflow change here? Assumption: no; piece 1 changes only the three named workflows and templates, while the licensing text keeps the approved wording.

The approved design does not name individual test functions in `tests/test_usage_ping.py`. Assumption: any pytest test names are acceptable provided the module automates the checks in **Behaviour**.
