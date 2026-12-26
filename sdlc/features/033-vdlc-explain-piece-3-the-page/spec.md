<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#done,docs/vdlc-explain.md#piece-3@2a6de34 -->
## Summary
Adds a `page` command in `vdlc_explain/page.py` that turns a usable explain map into `docs/explain/README.md` and prepares pull-request text without a model call. It is for people receiving an explained repository and for owners who need the pull request to be readable and reviewable.

## Behaviour
1. Given a git repository with `docs/explain/map.json` for which `usable(read_map(root))` returns `""`, when `python -m vdlc_explain [--root R] page` runs, then it writes `docs/explain/README.md` and exits 0.
2. Given the same usable map, when the page command runs with `vdlc.ollama.chat`, `vdlc_cartoon.lines.slow_post` and any `post_json` replaced by functions that raise, then the command still writes `docs/explain/README.md` and exits 0.
3. Given a `Map` object and no repository path, when `readme(made)` is called, then it returns the README Markdown from that object alone.
4. Given a usable map, when `docs/explain/README.md` is written, then its content appears in this order: purpose; a fenced Mermaid journey diagram; a table of parts; decisions; the heading `Your first day`; words to know; left-out or unclear items; the map commit.
5. Given a part with `plain`, `path` and evidence with `line`, when the parts table is rendered, then the row contains `plain` before `path` and before a Markdown link whose target is `https://github.com/{repo}/blob/{commit}/{path}#L{line}`.
6. Given a part evidence with `path` but no `line`, when the parts table is rendered, then the link target is `https://github.com/{repo}/blob/{commit}/{path}`.
7. Given a part label, `plain` text or journey label containing `"`, `|`, `[` or `]`, when README and pull-request text are rendered, then the Markdown table still has the expected number of cells and the Mermaid diagram remains one fenced `mermaid` block; after undoing Markdown/HTML escaping, the visible label text equals the original map text.
8. Given a map with `journey` and `links`, when README is rendered, then the Mermaid block contains a node for every `journey` id that names a part, and an edge for every `links` entry whose `from` and `to` are both in the journey.
9. Given a usable map without `journey` or with an empty `journey`, when the page command runs, then it writes README without raising and the Mermaid block contains no journey nodes.
10. Given a usable map with `decisions`, when README is rendered, then the decisions section contains each decision’s `who`, `question`, `yes` and `no`, with a link built from its evidence.
11. Given a usable map without `decisions` or with an empty `decisions`, when the page command runs, then it writes README without raising and the decisions section contains no decision rows.
12. Given a usable map with `start`, when README is rendered, then `Your first day` contains `start.run.text`, `start.test.text`, every `start.read_first` path, and `start.change_here.text`, with evidence links where evidence is present.
13. Given a usable map without `start` or with an empty `start`, when the page command runs, then it writes README without raising and `Your first day` contains no invented run, test, read-first or change-here text.
14. Given a usable map with `words`, when README is rendered, then each `term` and its `plain` text appear in the words section; given no words or an empty list, then the section contains no invented terms.
15. Given `left_out` sentences and any claim whose entry has `support == "unclear"`, when README is rendered, then the left-out-or-unclear section contains every `left_out` sentence and every unclear claim sentence.
16. Given a usable map with `commit`, when README is written, then the final section contains that commit value.
17. Given no `docs/explain/map.json`, or a map file that cannot be read as a map, when the page command runs, then no README is written, the command exits 2, and its output contains `make the map first`.
18. Given `usable(made)` returns a non-empty reason, when the page command runs, then no README is written, any existing README is left unchanged, the command exits 1, and its output contains that reason.
19. Given a usable map, when `pull_request(made)` is called, then the text contains every claim sentence yielded by `claims(made)` with a Markdown link for every evidence entry, and every claim whose entry has `support == "unclear"` appears before every claim whose support is not `"unclear"`.
20. Given a usable map, when `pull_request(made)` is called, then the film-line, still and reply parts are marked `unclear` unless the map supplies material for them; no line numbers, still paths or reply commands are invented.
21. Given the repository’s existing test suites, when they are run, then they pass without changes.

## Interfaces
`vdlc_explain/page.py` — new module:

```python
def page_repo(root: str | Path = ".") -> tuple[Report, bool]
def readme(made: Map) -> str
def pull_request(made: Map) -> str
```

- `page_repo` is the command step, mirroring `scan`, `map_repo` and `check_repo`: it reads the map with `read_map(root)`, refuses with `usable(made)` when that returns a reason, writes `Path(root) / GUIDE / "README.md"`, and prepares the pull-request text.
- `readme` renders only the given `Map` into the README Markdown.
- `pull_request` renders only the given `Map` into the prepared pull-request text.
- `Map` is the existing `vdlc_explain.map.Map`; `Report` is `vdlc.report.Report`; `GUIDE` is the existing `vdlc_explain.scan.GUIDE` value `"docs/explain"`.

`vdlc_explain/__main__.py` — add the `page` subcommand to the existing `build_parser()`, `run(args)` and `main(argv)` dispatch. The command syntax is:

```text
python -m vdlc_explain [--root R] page
```

No new options are added. `main` keeps the existing 0/1/2 exit-code contract.

`docs/explain/README.md` — generated output path. The pull-request text is not written to a new file by this design.

## Out of scope
- Rebuilding, rechecking or repairing the map, quoting source files, or judging claims with a model.
- Posting or commenting on the pull request, or making any GitHub API call.
- Adding or changing map fields, including fields for film lines, stills or replies.
- Changing `vdlc/`, `vdlc_cartoon/`, workflows, templates, requirements or shows.
- Other languages, a 20-second teaser, several guides in one repository, or watching for changes by itself.

## Open questions
- The approved design gives `vdlc_explain/page.py` and the `page` command but does not name its functions. Assumption: the interfaces above (`page_repo`, `readme`, `pull_request`) are the names to plan against.
- Where the prepared pull-request text lives is not specified. Assumption: `pull_request(made)` returns it for tests and `page_repo` includes it in the command report; no new file is written and nothing is posted.
- The approved design does not give a GitHub URL format. Assumption: links use `https://github.com/{repo}/blob/{commit}/{path}#L{line}`.
- Exact section heading text other than `Your first day` is not specified. Assumption: tests check the required order by section content, not by inventing additional heading names.
- Exact escaping entities for `"`, `|`, `[` and `]` are not specified. Assumption: tests assert valid Markdown table shape, a single valid Mermaid block, and recoverable label text rather than exact escape spellings.
- Whether `usable(made)` treats a missing `start`, `decisions` or `journey` as unusable is not shown. Assumption: `page` adds no validity rules of its own and follows `usable`; absent-field tests either use a map where `usable` returns `""` or assert refusal.
- The map shape shown has no fields for “the lines of both films”, stills or replies. Assumption: those parts are marked `unclear` rather than invented until a map shape supplies them.
- `left_out` is described as holding sentences but no exact type is shown. Assumption: it is iterable string sentences; missing or empty means an empty section.
- The exact `support` value for unclear claims is not shown beyond the word `unclear` in the intent. Assumption: the value is the string `"unclear"`.
