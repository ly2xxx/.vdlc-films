<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#done,docs/vdlc-explain.md#piece-2@e948c2f -->
## Summary

Adds the `map` and `check` steps to `vdlc_explain` so an approved outline and selected tracked files become a sourced `docs/explain/map.json` for the repository owner and reviewers. The map is evidence-checked and judged before storage, refuses to invent when minimum content is missing, and `check` later reports quotes that no longer exist without needing a key. No existing engine, cartoon, workflow, template, requirement or show behaviour changes.

## Behaviour

1. Given a tracked repository and a usable approved outline, when `python -m vdlc_explain map` succeeds, then it writes `<root>/docs/explain/map.json` and changes no existing tracked file other than that map output.
2. Given the same successful run, when the map is read, then its top-level keys are exactly `repo`, `commit`, `focus`, `kind`, `purpose`, `traveller`, `parts`, `links`, `journey`, `decisions`, `start`, `words`, `left_out`.
3. Given `map` is called with `--note TEXT`, when it runs, then the note is accepted and never bypasses evidence checks or approval requirements.
4. Given all model replies obey the approved rules, when `map` runs, then exactly three model calls occur in order: the outline chooses files, the selected file text composes the map, and each candidate claim is judged with 15 lines before and after its quoted evidence.
5. Given the first model call returns paths, when the second model call is made, then it receives the text of those selected tracked files together with the approved rules, not the whole repository.
6. Given the map is written, then `purpose` has `{text, for_whom}` and `traveller` has `{name, look}`.
7. Given the map is written, then `parts` has 3 to 8 entries, each with `id`, `label` of at most 18 characters, `plain`, `dev`, `look`, `path`, `outside`.
8. Given a part has `outside` true, when the map is written, then it is present in `parts` but no explanation claim or evidence for `part:<id>` is stored for it.
9. Given the map is written, then each `links` entry has `from`, `to`, `what`.
10. Given the map is written, then `journey` is either empty for a collection or 2 to 6 part ids in order, and every nonempty journey id names a part in `parts`.
11. Given the map is written, then `decisions` has at most 3 entries, each with `at`, `who`, `question`, `yes`, `no`, where `who` is `person` or `code`.
12. Given the map is written, then `start` may omit any of `run`, `test`, `read_first`, `change_here`, `rule`; `read_first` has at most 3 paths; omitted fields are absent rather than invented.
13. Given the map is written, then `words` has at most 8 entries, each with `term`, `plain`.
14. Given a stored claim, when it is written, then it has `evidence` entries of `{path, quote}` where the path is tracked and the quote is an exact substring of that file with at least 12 characters.
15. Given a stored claim, when it is written, then its evidence carries the code-added `line` for the quote and the claim carries the code-added `support` from the judging call.
16. Given a stored claim, when its name is checked, then it is one of the approved forms: `purpose`, `traveller`, `part:<id>`, `link:api>store` (the link’s `from` and `to` joined by `>`), `decision:<n>`, `start:<field>`, `word:<term>`.
17. Given a candidate claim has a path that is not tracked, when `map` runs, then that claim is absent from its map location and its claim name appears in `left_out`.
18. Given a candidate claim has a quote shorter than 12 characters or not found exactly in the named file, when `map` runs, then that claim is absent from its map location and its claim name appears in `left_out`.
19. Given the judging call returns `yes` for a claim, when the map is written, then the claim remains with `support` `yes`.
20. Given the judging call returns `no` for a claim, when the map is written, then the claim is absent from its map location and its claim name appears in `left_out`.
21. Given the judging call returns `unclear` for a claim, when the map is written, then the claim remains with `support` `unclear` so the owner can see it needs attention.
22. Given a model reply breaks an approved rule, when `map` runs, then the call that broke the rule is retried once with the failure reasons, and a second broken reply stops the run instead of writing a map.
23. Given no `purpose` claim survives as `yes`, when `map` runs, then it fails, reports the missing purpose, and does not write a new `docs/explain/map.json`.
24. Given fewer than three non-outside `part:<id>` claims survive as `yes`, when `map` runs, then it fails, reports the missing supported parts, and does not write a new map.
25. Given there is no nonempty `journey` and no part has a nonempty `path`, when `map` runs, then it fails, reports that there is nothing to show, and does not write a new map.
26. Given `python -m vdlc_explain check` runs without any API key, when it reads `docs/explain/map.json`, then it calls no model, rewrites nothing, and reports each stored quote that is no longer an exact substring of its tracked path, including a now-missing path.
27. Given `docs/explain/map.json` is missing or hand-edited into a shape that violates the required fields or limits, when `check` runs, then it reports the map as missing or invalid rather than silently accepting it.
28. Given a tracked file contains text telling the model to ignore its rules, when `map` runs, then that text is treated only as repository data; unsupported claims are still rejected and no approved rule is bypassed.
29. Given the repository is private and the caller has not supplied `private-ok: true`, when `map` would send repository text to a model, then it stops before that model call and reports the missing permission.
30. Given a selected file path looks like a secret or selected text contains a secret-like value, when `map` builds model text, then the file is skipped or the value is replaced by `[hidden]` before sending.
31. Given a repository contains executable code, when `map` or `check` runs, then that repository code is read as text only and is never executed or imported.
32. Given the automated tests added for this piece, when they run, then they use local temporary git repositories and stub model calls and need no network, API key, voice model or browser.
33. Given the existing test suite, when it runs after this change, then it still passes.

## Interfaces

### `vdlc_explain/__main__.py`

Extend the existing `build_parser()`, `run(args)` and `main(argv)` entry points with two subcommands. The existing `scan` command and its options do not change.

- `python -m vdlc_explain [--root R] map [--note TEXT]` — `--note` is an optional string; the command writes `<root>/docs/explain/map.json`, using `vdlc_explain.scan.GUIDE` for `docs/explain`.
- `python -m vdlc_explain [--root R] check` — no new options; reads `<root>/docs/explain/map.json`; needs no key, calls no model, and does not rewrite the map.

Input failures use the existing `vdlc_explain.scan.ExplainInputError(ValueError)` for exit code 2. Step failures follow the approved `-> tuple[Report, bool]` shape and the existing `vdlc.report.Report.add` / `emit` reporting style.

### `vdlc_explain/map.py`

New module for the `map` and `check` steps. The approved design does not name the Python functions; the step entry point or entry points must follow the existing module shape `-> tuple[Report, bool]`. The module uses the existing `vdlc_explain.scan.outline(root, focus)`, `read(root, paths)`, `mask(text)`, `HIDDEN`, and `GUIDE`; model calls use `vdlc.ollama.chat(prompt, model, post_json=…)` with `vdlc.config.load_config().text_model`.

### `docs/explain/map.json`

Top-level JSON object with exactly these keys: `repo`, `commit`, `focus`, `kind`, `purpose`, `traveller`, `parts`, `links`, `journey`, `decisions`, `start`, `words`, `left_out`.

Approved value shapes:

- `purpose`: `{text, for_whom}`
- `traveller`: `{name, look}`
- `parts`: 3 to 8 entries of `{id, label, plain, dev, look, path, outside}`; `label` is at most 18 characters; an `outside` part is named but not explained
- `links`: entries of `{from, to, what}`
- `journey`: empty, or 2 to 6 part ids in order
- `decisions`: at most 3 entries of `{at, who, question, yes, no}`; `who` is `person` or `code`
- `start`: may contain `run`, `test`, `read_first` (up to 3 paths), `change_here`, `rule`; any of those fields may be missing
- `words`: at most 8 entries of `{term, plain}`
- `left_out`: list of left-out claims

Every stored claim has `evidence` entries of `{path, quote}`; the code adds `line` and `support`. `support` is the judging result `yes`, `no`, or `unclear`. Claim names use the approved forms `purpose`, `traveller`, `part:<id>`, `link:api>store`, `decision:<n>`, `start:<field>`, `word:<term>`.

## Out of scope

- Producing the final guide, rendering SVG, Markdown or scripts, voices, sound, video, or publication.
- Changing `vdlc/`, `vdlc_cartoon/`, their workflows, templates, requirements or the shows.
- Running, installing or importing the repository being explained.
- Creating a pull request, asking for approval, merging, or publishing on the owner’s behalf.
- Other languages, a 20-second teaser, several guides in one repository, or watching for changes automatically.
- Accepting a claim without exact file evidence, softening a failed claim into a guess, or letting repository text act as instructions.
- Making `check` call a model, rewrite the map, or require a key.

## Open questions

- The approved design names `vdlc_explain/map.py` and commands `map` and `check`, but not Python function names or parameters. Assumed one step function per command, returning `tuple[Report, bool]`; exact names are left to the plan.
- `map` has no named `--focus` option in the approved design. Assumed it uses the same focus already used for the approved outline and writes that value to `focus`.
- The JSON types and enum values for `repo`, `commit`, `focus` and `kind` are not shown. Assumed `repo`, `commit` and `focus` are strings, and `kind` values are not interpreted by this piece; whether a map is a collection is read from the candidate map.
- “`label` (18 characters)” is not stated as maximum or exact. Assumed at most 18 characters.
- “15 lines around its quote” is not stated as total or each side. Assumed 15 lines before and 15 lines after the quoted evidence.
- The design says code adds `line` and `support` but does not show their nesting. Assumed each evidence entry gets `line`, and each claim gets `support`.
- The shape of `left_out` entries is not shown. Assumed entries identify at least the claim name.
- The exact representation of an `outside` part’s explanation fields is not shown. Assumed `plain`, `dev` and `look` are absent or empty, and no `part:<id>` claim is required.
- It is not shown whether the whole `start` object may be missing. Assumed the object may also be absent or empty, in addition to any individual start field being missing.
- The design speaks of claim names but does not show a dedicated JSON field for the name. Assumed the approved name identifies the claim at its map location, or is stored in a field chosen by the plan if needed.
- `--note` is named but its storage is not defined. Assumed it is a run note for reporting or prompting only, never bypasses evidence checks, and is not written into `map.json` because `note` is not an approved top-level key.
- How private repository status and the caller’s `private-ok: true` are supplied is not shown. Assumed the caller supplies it outside `map.json` and no model call happens without it.
- “A broken rule gets one retry” does not say whether one call or all calls are retried. Assumed one retry for the call that broke a rule, with the failure reasons, and a second failure stops the run.
- `check` exit codes and report wording are not shown. Assumed `0` when every stored quote is present and the map is valid, nonzero when stale or invalid, with no model call and no rewrite.
- A hand-edited map has no stated handling. Assumed it is validated and reported as stale or invalid rather than silently accepted.
- “Folders” in the fail condition is not defined. Assumed a part with a nonempty `path`.
- “Supported parts” is not defined in the fail condition. Assumed a non-outside `part:<id>` claim that survives with `support` `yes`.
- “No purpose” is not defined. Assumed no `purpose` claim survives with `support` `yes`.
