<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#done,docs/vdlc-explain.md#piece-3@4330d98 -->
## Approach
Add `vdlc_explain/page.py` with pure `readme(made)` and `pull_request(made)` renderers that read only the existing `Map` through duck-typed field access and HTML-entity escaping, then wire `page_repo(root)` into the existing `python -m vdlc_explain page` CLI so it refuses missing or unusable maps, writes `docs/explain/README.md`, and includes the prepared pull-request text in the report without importing or calling a model.

## Coverage
| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| The `page` command writes `docs/explain/README.md` from a usable map without a model call. | 1, 2, 3, 17, 18 | Phase 3 |
| The README follows the required order, including a Mermaid journey, a parts table with plain words then folder and line links at the map’s commit, decisions, first-day guidance for run, test, read first and where a change goes, words to know, and left-out or unclear items. | 4–16 | Phase 1 |
| The pull request text lists claims with their links, `unclear` claims first, the numbered lines of both films, the stills, and the replies. | 19, 20 | Phase 2 |
| Tests cover labels with quotes, bars and brackets, and a map without `start`, `decisions` or a journey. | 7, 9, 11, 13 | Phase 1, Phase 2 |
| The existing tests still pass. | 21 | Phase 1, Phase 2, Phase 3 |

## Phase 1: README rendering
<!-- phase: 1 -->
<!-- targets: vdlc_explain/page.py, tests/explain/test_page_readme.py -->
<!-- frozen: vdlc_explain/map.py, vdlc_explain/scan.py, vdlc_explain/__main__.py, tests/explain/conftest.py, tests/explain/test_map_check.py, tests/test_readme.py -->

**Goal:** `readme(made)` renders the README sections in the required order from a map object alone, with escaped table cells, escaped Mermaid labels, and exact evidence links.

**Changes:**
- Create `vdlc_explain/page.py` with these imports:
  ```python
  from collections.abc import Mapping
  from html import escape as html_escape
  from typing import Any

  from vdlc_explain.map import Map, claims
  ```
- Add helper `def _field(made: Any, name: str, default: Any = None) -> Any:` returning `made.get(name, default)` when `isinstance(made, Mapping)`, else `getattr(made, name, default)`.
- Add helper `def _items(value: Any) -> list[Any]:` returning `[]` for `None`, `[value]` for a `Mapping`, `list(value)` for `list`/`tuple`, and `[value]` otherwise.
- Add helper `def _md(text: Any) -> str:`:
  ```python
  return (html_escape(str(text), quote=True)
          .replace("|", "&#124;")
          .replace("[", "&#91;")
          .replace("]", "&#93;")
          .replace("\n", "<br>"))
  ```
- Add helpers:
  ```python
  def _part_id(part: Any) -> str:
      return str(_field(part, "id", "") or _field(part, "name", "") or _field(part, "label", "") or _field(part, "path", ""))

  def _part_label(part: Any) -> str:
      return str(_field(part, "label", "") or _field(part, "name", "") or _field(part, "plain", "") or _part_id(part))

  def _evidence(entry: Any) -> list[Any]:
      value = _field(entry, "evidence", None)
      if isinstance(value, Mapping):
          return [value]
      if isinstance(value, (list, tuple)):
          return list(value)
      return []

  def _repo(made: Any) -> str:
      return str(_field(made, "repo", "") or _field(made, "repository", "") or "")

  def _commit(made: Any) -> str:
      return str(_field(made, "commit", "") or "")

  def _link(made: Any, evidence: Any) -> str:
      path = str(_field(evidence, "path", "") or "")
      if not path:
          return ""
      url = f"https://github.com/{_repo(made)}/blob/{_commit(made)}/{path}"
      line = _field(evidence, "line", None)
      if line not in (None, ""):
          url += f"#L{line}"
      return f"[{_md(path)}]({url})"

  def _links(made: Any, entry: Any) -> str:
      return " ".join(link for link in (_link(made, item) for item in _evidence(entry)) if link)
  ```
- Add helpers `_journey`, `_links_field`, `_parts`, `_start`, `_words`, `_left_out`:
  ```python
  def _journey(made: Any) -> list[tuple[str, str]]:
      out: list[tuple[str, str]] = []
      for item in _items(_field(made, "journey", None)):
          if isinstance(item, str):
              out.append((item, item))
          else:
              ident = str(_field(item, "id", "") or _field(item, "part", "") or _field(item, "name", "") or "")
              label = str(_field(item, "label", "") or _field(item, "plain", "") or ident)
              if ident:
                  out.append((ident, label))
      return out

  def _links_field(made: Any) -> list[Any]:
      return _items(_field(made, "links", None))

  def _parts(made: Any) -> list[Any]:
      return _items(_field(made, "parts", None))

  def _start(made: Any) -> Any:
      return _field(made, "start", None)

  def _words(made: Any) -> list[Any]:
      return _items(_field(made, "words", None))

  def _left_out(made: Any) -> list[str]:
      return [str(item) for item in _items(_field(made, "left_out", None))]
  ```
- Add `def readme(made: Map) -> str:` that builds a list of lines and returns `"\n".join(lines)`. It must emit, in this order:
  1. `# What it is for`, blank line, `_md(_field(made, "purpose", ""))`.
  2. `## The journey`, blank line, one fenced block opened with ` ```mermaid ` and `flowchart TB`.
  3. In the Mermaid block, a node `n{i}["{_md(label)}"]` for every journey entry whose id matches a part id. Assign `n0`, `n1`, … in first-seen journey order, de-duplicated. Then add `n{from} --> n{to}` for each `links` entry where both `from` and `to` are in that node map.
  4. Close the fence with ` ``` `.
  5. `## Parts`, blank line, table header `| Part | Plain words | Where |` and separator `| :-- | :-- | :-- |`. For each part, render `| {_md(_part_label(part))} | {_md(_field(part, "plain", ""))} | {where} |` where `where` is `` `{_md(path)}` `` and then `_links(made, part)` when present. The row order must be label, plain, path, link.
  6. `## Who decides`, blank line, table header `| Who | Question | Yes | No | Where |` and separator `| :-- | :-- | :-- | :-- | :-- |`. For each `decisions` entry, render `who`, `question`, `yes`, `no`, and `_links(made, decision)`.
  7. `## Your first day`, blank line. If `start` is present, add bullets only for supplied material:
     - `- Run: {_md(start.run.text)} {links}` when `start.run` exists and has text or links.
     - `- Test: {_md(start.test.text)} {links}` when `start.test` exists and has text or links.
     - `- Read first: ...` listing each `read_first` entry. A string entry renders as `` `{_md(path)}` ``. A mapping/object entry renders as `` `{_md(path)}` `` plus `_links(made, item)`. Join with `", "`.
     - `- Where a change goes: {_md(start.change_here.text)} {links}` when `start.change_here` exists and has text or links.
  8. `## Words to know`, blank line, table header `| Term | Plain words |` and separator `| :-- | :-- |`. For each `words` entry, render `term` and `plain`.
  9. `## Left out or unclear`, blank line. Add one `- {_md(sentence)}` bullet for every `left_out` sentence, then one bullet for every `claims(made)` row whose entry has `_field(entry, "support", "") == "unclear"`. De-duplicate identical sentences.
  10. `## Commit`, blank line, `` `{_md(_field(made, "commit", ""))}` ``, final blank line.
- Do not add `page_repo`, `pull_request`, `Report`, `Path`, `GUIDE`, or CLI imports in this phase.

**Definition of done:**
- [ ] `tests/explain/test_page_readme.py`, `test_readme_puts_sections_in_order_and_writes_one_mermaid_block`: proves spec 4. Build a `SimpleNamespace` map with non-empty purpose, one part, one journey node, no claims via `monkeypatch.setattr(page, "claims", lambda made: [])`; call `page.readme`; assert `.index` order purpose < ` ```mermaid ` < `| Part |` < `| Who |` < `## Your first day` < `| Term |` < `## Left out or unclear` < `## Commit`, and assert `text.count("```mermaid") == 1` and `text.count("```") == 2`. No teardown needed; pytest restores the monkeypatch.
- [ ] `test_part_row_has_plain_before_folder_and_line_link`: proves spec 5. Find the parts row; assert `len(row.split("|")) == 5`; after `html.unescape(row)`, assert plain text index < `web/server.js` index < `https://github.com/owner/name/blob/abc123/web/server.js#L1` index.
- [ ] `test_evidence_without_line_links_to_the_file`: proves spec 6. Use an evidence object with `path="web/server.js"` and `line=None`; assert the rendered link ends with `/web/server.js)` and contains no `#L`.
- [ ] `test_labels_with_quotes_bars_and_brackets_stay_visible`: proves spec 7. Use part label/plain and journey label `Web "orders" | [page]`; assert the parts row still splits into 5 cells, `html.unescape(row)` contains the original label, extract the Mermaid node label with `re.search(r'n\d+\["(.*?)"\]', block)`, and assert `html.unescape(match.group(1)) == 'Web "orders" | [page]'`.
- [ ] `test_journey_has_a_node_per_part_and_edges_for_links`: proves spec 8. Use two parts, two journey entries, and one link from the first to the second; assert the Mermaid block contains `n0[`, `n1[`, and `n0 --> n1`.
- [ ] `test_missing_journey_still_writes_and_has_no_nodes`: proves spec 9. Use `journey=None` or `[]`; assert `page.readme` returns text, the Mermaid block exists, and `re.search(r'\bn\d+\[', block)` is falsy and `"-->"` is absent.
- [ ] `test_decisions_show_all_fields_and_evidence`: proves spec 10. Use one decision with unique `who`, `question`, `yes`, `no`, and evidence; assert all four strings appear and the evidence URL appears.
- [ ] `test_missing_decisions_still_writes_and_has_no_rows`: proves spec 11. Use `decisions=[]`; assert the unique decision question is absent.
- [ ] `test_start_shows_run_test_read_first_and_change`: proves spec 12. Use `start.run.text`, `start.test.text`, `start.read_first=["README.md"]`, `start.change_here.text`, each with evidence where required; assert every text and path appears and the evidence links appear.
- [ ] `test_missing_start_invents_nothing`: proves spec 13. Use `start=None`; assert `"Run:"`, `"Test:"`, `"Read first:"`, and `"Where a change goes:"` are absent.
- [ ] `test_words_and_left_out_and_unclear_claims`: proves specs 14 and 15. Use one word `{term: "Order", plain: "A lunch order."}`, `left_out=["Not checked."]`, and monkeypatch `page.claims` to return one row with `entry.support == "unclear"` and sentence `"Unclear claim."`; assert all three appear.
- [ ] `test_commit_is_last`: proves spec 16. Assert `text.rstrip().endswith("`abc123`")`.
- [ ] No server, thread, temp file, or monkeypatch teardown beyond pytest’s automatic `monkeypatch` and `tmp_path` cleanup is required in this phase.

**Verify:**
```bash
python -m pytest tests/explain/test_page_readme.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Pull-request text
<!-- phase: 2 -->
<!-- targets: vdlc_explain/page.py, tests/explain/test_page_pull_request.py -->
<!-- frozen: vdlc_explain/map.py, vdlc_explain/scan.py, vdlc_explain/__main__.py, tests/explain/conftest.py, tests/explain/test_map_check.py, tests/test_readme.py -->

**Goal:** `pull_request(made)` lists every `claims(made)` sentence with evidence links, puts `unclear` claims first, and marks film-line, still and reply parts `unclear` without inventing content.

**Changes:**
- Extend `vdlc_explain/page.py` with:
  ```python
  def pull_request(made: Map) -> str:
      rows = list(claims(made))
      unclear = [row for row in rows if str(_field(row[1], "support", "")) == "unclear"]
      clear = [row for row in rows if str(_field(row[1], "support", "")) != "unclear"]
      lines = ["## Claims to check", ""]
      for _name, entry, sentence in unclear + clear:
          prefix = "**unclear** " if str(_field(entry, "support", "")) == "unclear" else ""
          links = _links(made, entry)
          lines.append(f"- {prefix}{_md(sentence)} {links}".rstrip())
      lines += [
          "",
          "## Film lines",
          "",
          "unclear: the map supplies no film lines.",
          "",
          "## Stills",
          "",
          "unclear: the map supplies no stills.",
          "",
          "## Replies",
          "",
          "unclear: the map supplies no reply commands.",
          "",
      ]
      return "\n".join(lines)
  ```
- Reuse `_field`, `_md`, and `_links` from Phase 1. Do not add optional map fields for films, stills or replies; this phase treats absent map material as `unclear`.

**Definition of done:**
- [ ] `tests/explain/test_page_pull_request.py`, `test_pull_request_lists_every_claim_with_evidence_links`: proves spec 19. Monkeypatch `page.claims` to return one clear row with evidence `a.py` line 2 and one unclear row with evidence `b.py` line 3; call `page.pull_request`; assert both claim sentences appear in `html.unescape(text)` and both exact URLs appear: `https://github.com/owner/name/blob/abc123/a.py#L2` and `https://github.com/owner/name/blob/abc123/b.py#L3`.
- [ ] `test_unclear_claims_come_first`: proves spec 19. Use the same two rows; assert `html.unescape(text).index("An unclear claim.") < html.unescape(text).index("A clear claim.")`.
- [ ] `test_film_line_still_and_reply_parts_are_marked_unclear`: proves spec 20. Split the output at `## Film lines`, `## Stills`, and `## Replies`; assert each section contains `unclear`; assert `/line`, `stills/`, and `Line 1` are absent from the whole output.
- [ ] `test_pull_request_escapes_quotes_bars_and_brackets`: proves spec 7 for pull-request labels. Use a claim sentence `A "quoted" | [claim]`; assert `html.unescape(text)` contains the original sentence and the output has no raw table-breaking pipe in the claim bullet.
- [ ] No server, thread, or file teardown is required; use pytest’s automatic `monkeypatch` cleanup.

**Verify:**
```bash
python -m pytest tests/explain/test_page_pull_request.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: `page` command and CLI
<!-- phase: 3 -->
<!-- targets: vdlc_explain/page.py, vdlc_explain/__main__.py, tests/explain/test_page_command.py -->
<!-- frozen: vdlc_explain/map.py, vdlc_explain/scan.py, tests/explain/conftest.py, tests/explain/test_map_check.py, tests/test_readme.py -->

**Goal:** `python -m vdlc_explain [--root R] page` writes `docs/explain/README.md` from a usable map without model calls, exits 2 for a missing/unreadable map, and exits 1 for an unusable map without changing an existing README.

**Changes:**
- In `vdlc_explain/page.py`, add imports:
  ```python
  from pathlib import Path

  from vdlc.report import Report
  from vdlc_explain.map import read_map, usable
  from vdlc_explain.scan import GUIDE, ExplainInputError
  ```
- Add:
  ```python
  def page_repo(root: str | Path = ".") -> tuple[Report, bool]:
      report = Report("VDLC explain")
      try:
          made = read_map(root)
      except (ExplainInputError, OSError, ValueError, KeyError, TypeError) as exc:
          raise ExplainInputError("make the map first") from exc
      reason = usable(made)
      if reason:
          report.add("fail", "map", reason)
          return report, False
      folder = Path(root) / GUIDE
      folder.mkdir(parents=True, exist_ok=True)
      (folder / "README.md").write_text(readme(made), encoding="utf-8")
      report.add("ok", "page", f"wrote {GUIDE}/README.md")
      report.add("info", "pull request", pull_request(made))
      return report, True
  ```
- In `vdlc_explain/__main__.py`, add `from vdlc_explain.page import page_repo`.
- In `build_parser()`, add:
  ```python
  commands.add_parser("page", help="Write docs/explain/README.md from the map. Needs no key.")
  ```
- In `run(args)`, add:
  ```python
  if args.command == "page":
      return page_repo(args.root)
  ```
- Keep `main(argv)` unchanged so `ExplainInputError` still becomes exit 2 and `(report, False)` becomes exit 1.

**Definition of done:**
- [ ] `tests/explain/test_page_command.py`, `test_page_repo_writes_readme_from_a_usable_map_without_a_model`: proves specs 1 and 2. Use `tmp_path`, monkeypatch `page.read_map` to return a `SimpleNamespace` usable map, monkeypatch `page.usable` to return `""`, monkeypatch `page.claims` to return `[]`, and patch `vdlc.ollama.chat`, `vdlc_cartoon.lines.slow_post`, and `vdlc_explain.map.slow_post` with functions that raise `AssertionError`; call `page.page_repo(root)`; assert `clean is True` and `docs/explain/README.md` contains the purpose text. `tmp_path` and `monkeypatch` clean up automatically.
- [ ] `test_main_page_exits_zero_and_reports_pull_request_text`: proves specs 1 and 3. Monkeypatch `page.read_map`, `page.usable`, `page.claims`, and `page.pull_request` so `pull_request` returns `"PR TEXT"`; call `main(["--root", str(root), "page"])`; assert return value `0`, README exists, and `capsys.readouterr().out` contains `"PR TEXT"`.
- [ ] `test_page_refuses_missing_map_with_exit_2`: proves spec 17. Monkeypatch `page.read_map` to raise `ExplainInputError("missing")`; call `main(["--root", str(tmp_path), "page"])`; assert return value `2`, captured output contains `make the map first`, and no `docs/explain/README.md` exists.
- [ ] `test_page_refuses_unusable_map_and_leaves_existing_readme`: proves spec 18. Precreate `docs/explain/README.md` with `"old guide\n"`; monkeypatch `page.read_map` to return a `SimpleNamespace`, and `page.usable` to return `"the map has no parts"`; call `main(["--root", str(root), "page"])`; assert return value `1`, captured output contains the reason, and the README content is exactly `"old guide\n"`.
- [ ] `test_page_reports_readmap_value_error_as_make_map_first`: proves spec 17 for an unreadable map. Monkeypatch `page.read_map` to raise `ValueError("bad json")`; call `main(["--root", str(tmp_path), "page"])`; assert exit `2` and `make the map first` in output.
- [ ] No server or thread is started; use pytest `tmp_path` and `monkeypatch` teardown only.

**Verify:**
```bash
python -m pytest tests/explain/test_page_command.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The exact `Map` container type is not shown. Phase 1’s `_field` supports both mappings and objects; Phase 1 and Phase 2 tests use `SimpleNamespace` and monkeypatched `claims`, and Phase 3 tests monkeypatch `read_map`/`usable`, so a wrong container assumption is caught before integration.
- `read_map` may raise a different exception for a missing or unreadable map. Phase 3 catches `ExplainInputError`, `OSError`, `ValueError`, `KeyError`, and `TypeError` and translates them to `make the map first`; `test_page_refuses_missing_map_with_exit_2` and `test_page_reports_readmap_value_error_as_make_map_first` catch regressions.
- `usable` may reject maps that omit `start`, `decisions`, or `journey`. Phase 1’s tests prove rendering tolerates those absences; Phase 3’s unusable-map test proves refusal leaves an existing README unchanged.
- Mermaid or Markdown escaping could change visible text or break table cell counts. Phase 1’s `test_labels_with_quotes_bars_and_brackets_stay_visible` and Phase 2’s `test_pull_request_escapes_quotes_bars_and_brackets` catch this.
- The pull-request text may accidentally invent film lines, stills, or replies. Phase 2’s `test_film_line_still_and_reply_parts_are_marked_unclear` catches any invented commands or paths.
- CLI dispatch could leave `page` unreachable or change the 0/1/2 contract. Phase 3’s `main(...)` tests cover exit 0, 1, and 2, and the final whole-suite run covers existing tests.

## Open questions
- The exact runtime type of `Map` is not shown. Assumption: `_field` duck-typing over `Mapping` and attributes is sufficient; tests use `SimpleNamespace` plus monkeypatched `claims`.
- The map has no shown fields for film lines, stills, or replies. Assumption: this piece does not add them, so `pull_request` always marks those three sections `unclear`.
- The exact repository field name is not shown. Assumption: use `repo`, falling back to `repository`; tests set `repo="owner/name"`.
- Whether `usable` accepts a minimal map with empty `start`, `decisions`, and `journey` is not shown. Assumption: rendering must tolerate them, while Phase 3 command tests monkeypatch `usable` for the usable/unusable split.
- Exact section headings other than `Your first day` are not specified. Assumption: the headings chosen in Phase 1 are acceptable, and tests assert order by content rather than exact extra heading names.
- The exact `Report.emit()` output format is not shown. Assumption: tests assert substrings such as the unusable reason and prepared pull-request text, not a full report format.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/033-vdlc-explain-piece-3-the-page/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/033-vdlc-explain-piece-3-the-page`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

