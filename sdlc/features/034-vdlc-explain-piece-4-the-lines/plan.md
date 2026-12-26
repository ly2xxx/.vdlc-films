<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#done,docs/vdlc-explain.md#piece-4@9f3c3cd -->
## Approach
Add `vdlc_explain/lines.py` with scene selection, line validation, model arrangement, fallback, file IO, film-wide checks, replies, and `lines_repo`; wire a `lines` subcommand into the existing `vdlc_explain/__main__.py`. The smallest complete change keeps all model input fakeable through the existing `post_json`/`chat` path and writes only `docs/explain/everyone.json` and/or `docs/explain/developer.json`.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| Running `lines` writes the chosen film files under `docs/explain/`: `everyone.json` and/or `developer.json`, each shaped as `{"film", "lines"}`, with line objects `{id, scene, who, text, mood, from, joke}` and ids continuing across both films. | 1, 2, 3, 25 | Phase 2 |
| Code chooses the scenes from the map in the approved order (`door`, `belt`, `gate`, `talk`, `rooms`, `end`), leaves out a scene whose facts are missing, gives `rooms` up to three previously unseen parts without paths for everyone and the folders for a developer, and puts `desk` before `end` only in the developer film. | 4–10 | Phase 1 for order and omission; Phase 2 for rooms in written films |
| Lines use the calm narrator and the traveller; every non-joke line names the claims it tells, a joke states no fact, and text checks enforce map-only numbers, names and paths, at most 14 words a sentence, at most 150 words for everyone and 250 for developers, and no paths, commands or unexplained terms for everyone. | 11, 14–19 | Phase 1 for `check_line`; Phase 2 for `arrange` and film totals |
| `--note`, `--reply` (`/line 3 …`, `/line 3 drop`, `/lines note`) and `--for everyone|developer|both` behave as in the cartoon, and after two model failures the film falls back to the map’s own `plain` or `dev` sentences with no jokes. | 20–25 | Phase 2 for fallback; Phase 3 for CLI, replies, note and `--for` |
| The existing tests still pass. | 26 | Phase 3 whole-suite Verify block |

## Phase 1: Select scenes and check one line
<!-- phase: 1 -->
<!-- targets: vdlc_explain/lines.py, tests/explain/test_lines.py -->
<!-- frozen: tests/explain/test_map.py, tests/explain/test_map_check.py, tests/explain/test_page.py, tests/explain/test_page_command.py, tests/explain/test_page_pull_request.py, tests/explain/test_page_readme.py, tests/explain/test_scan.py, tests/explain/test_files.py, tests/explain/test_mask_read.py, tests/explain/test_outline.py, tests/cartoon/test_lines.py -->

**Goal:** `scenes(made, film)` and `check_line(line, made, film)` select the approved scenes in order and reject lines that miss facts, invent facts, exceed sentence length, or break the everyone-film text rules.

**Changes:**
- `vdlc_explain/lines.py`: create the module with `from __future__ import annotations`, `import json`, `import re`, `from collections.abc import Mapping`, `from typing import Any`, `from vdlc_explain.map import Map, claims`.
  - Add `FILMS = ("everyone", "developer")`.
  - Add `def scenes(made: Map, film: str) -> list[str]`. Raise `ValueError(f"unknown film: {film}")` when `film not in FILMS`. Read map fields through `_field(made, name)` which returns `made.get(name)` for a `Mapping`, else `getattr(made, name, None)`.
  - Add helpers: `_filled(value: Any) -> bool` (non-empty stripped string, non-empty list/tuple/dict, or not `None`/`False`), `_parts(made: Map) -> list[dict[str, Any]]` (list entries that are mappings; a mapping value is treated as one part), `_outside(part: Mapping[str, Any]) -> bool` (checks `outside`, then `is_outside`), `_talk_parts(made: Map) -> list[dict[str, Any]]` (first non-outside part then first outside part, `[]` unless both exist), `_unseen_parts(made: Map) -> list[dict[str, Any]]` (all parts except `_talk_parts(made)`).
  - `scenes` includes: `door` when `purpose` is filled; `belt` when `journey` is filled and `_parts(made)` is non-empty; `gate` when `decisions` is filled; `talk` when both an outside and a non-outside part exist; `rooms` when `_unseen_parts(made)` is non-empty; `end` when `start` is filled; `desk` when `start` is filled. Return everyone order `("door", "belt", "gate", "talk", "rooms", "end")` and developer order `("door", "belt", "gate", "talk", "rooms", "desk", "end")`, filtered to present scenes.
  - Add `def check_line(line: dict[str, Any], made: Map, film: str) -> list[str]`. It returns problem strings, never raises for ordinary bad input. It checks: line is a mapping; `scene` is a string in `scenes(made, film)`; `who` is `"narrator"` or `_traveller(made)`; `text` is non-empty; `mood` is a non-empty string; `from` is a list of strings; `joke` is a bool.
  - Joke lines: `from` must be empty; text must contain no number, map name, or map path.
  - Non-joke lines: `from` must be non-empty and every name must be in `_claim_names(made)`.
  - Text checks: split sentences with `re.split(r"(?<=[.!?])\s+", text.strip())`; each sentence has at most 14 words using `re.findall(r"[\w'-]+", sentence)`; any numeric token not in `_map_numbers(made)` is a problem; any path-like token not in `_map_paths(made)` is a problem; any capitalised token that is not the first word of its sentence, not in `_map_names(made)`, not in `_words(made)`, and not in `_COMMON_WORDS` is a problem.
  - For `film == "everyone"`: any token containing `/` or `\` is a problem; any string from `_commands(made)` appearing in `text` is a problem; any capitalised token not in `_words(made)` and not in `_COMMON_WORDS` is a problem. For `scene == "rooms"`, more than three distinct part names in the line is a problem.
  - For `film == "developer"` and `scene == "rooms"`, the line must contain at least one path from `_unseen_parts(made)`.
  - Add helpers `_traveller(made) -> str`, `_claim_names(made) -> set[str]` from `claims(made)`, `_map_text(made) -> str` using `json.dumps(made, ensure_ascii=False, sort_keys=True, default=str)`, `_map_numbers(made) -> set[str]`, `_map_paths(made) -> set[str]`, `_map_names(made) -> set[str]`, `_commands(made) -> list[str]`, `_words(made) -> set[str]`, `_part_name(part) -> str`, `_part_path(part) -> str`, `_COMMON_WORDS` as a small allow-list of sentence-start and pronoun words (`I`, `A`, `An`, `The`, `This`, `That`, `These`, `Those`, `It`, `We`, `You`, `He`, `She`, `They`, `And`, `But`, `Or`, `So`, `Then`, `When`, `If`, `For`, `With`, `From`, `To`, `In`, `On`, `At`, `By`, `Of`, `As`, `Is`, `Are`, `Was`, `Were`, `Be`, `Been`, `Has`, `Have`, `Had`, `Do`, `Does`, `Did`, `Can`, `Will`, `Would`, `Could`, `Should`, `May`, `Might`, `Must`, `Not`, `No`, `Yes`).
- `tests/explain/test_lines.py`: new tests. Use `from tests.explain.test_map_check import mapped` and `from vdlc_explain.map import claims`. No servers, threads, or real network; `tmp_path` and monkeypatch scopes clean up automatically.

**Definition of done:**
- [ ] `tests/explain/test_lines.py`, `test_scenes_everyone_order`: `made = mapped(repository())`; assert `scenes(made, "everyone") == ["door", "belt", "gate", "talk", "rooms", "end"]`; proves spec 4.
- [ ] `tests/explain/test_lines.py`, `test_scenes_developer_order`: same map; assert `scenes(made, "developer") == ["door", "belt", "gate", "talk", "rooms", "desk", "end"]`; proves spec 4.
- [ ] `tests/explain/test_lines.py`, `test_scenes_leave_out_missing_facts`: copy the `mapped(...)` dict with `copy.deepcopy`; set `["purpose"] = None`, `["journey"] = []`, `["decisions"] = []`, `["parts"] = []`, and only-outside or only-non-outside parts; assert the matching scene id is absent and no other scene is wrongly invented; proves spec 5–9.
- [ ] `tests/explain/test_lines.py`, `test_check_line_accepts_clean_line`: use a real claim name from `next(claims(made))[0]`, `scene` from `scenes(made, "everyone")`, text `"This is clear."`, `who="narrator"`, `mood="calm"`, `from=[claim]`, `joke=False`; assert `check_line(...) == []`.
- [ ] `tests/explain/test_lines.py`, `test_check_line_rejects_unknown_claim`: `from=["not-a-claim"]`; assert non-empty problems; proves spec 14.
- [ ] `tests/explain/test_lines.py`, `test_check_line_rejects_joke_with_fact`: `joke=True`, `from=[claim]`, and text containing a map number or map name; assert non-empty problems; proves spec 15.
- [ ] `tests/explain/test_lines.py`, `test_check_line_rejects_long_sentence`: text of 15 words; assert a problem; proves spec 17.
- [ ] `tests/explain/test_lines.py`, `test_check_line_rejects_everyone_path_and_command`: text containing a part path or a `start.run`/`start.test` command; assert a problem; proves spec 19.
- [ ] `tests/explain/test_lines.py`, `test_check_line_rejects_unknown_number_and_scene`: text containing `"999"` gives a problem, and a line whose `scene` is not returned by `scenes(made, film)` gives a problem; proves spec 11 and 16.
- [ ] No teardown beyond pytest fixtures is needed; no process, thread, server, or network fixture is created.

**Verify:**
```bash
python -m pytest tests/explain/test_lines.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Write both films with model answers or map-sentence fallback
<!-- phase: 2 -->
<!-- targets: vdlc_explain/lines.py, tests/explain/test_lines_write.py -->
<!-- frozen: tests/explain/test_lines.py, tests/explain/test_map.py, tests/explain/test_map_check.py, tests/explain/test_page.py, tests/explain/test_page_command.py, tests/explain/test_page_pull_request.py, tests/explain/test_page_readme.py, tests/explain/test_scan.py, tests/cartoon/test_lines.py -->

**Goal:** `lines_repo(root, ..., post_json=...)` writes `docs/explain/everyone.json` and/or `developer.json` in the exact shape, numbers ids across films, retries the model twice, and falls back to map-sentence lines with no jokes.

**Changes:**
- `vdlc_explain/lines.py`: extend the module.
  - Add `from pathlib import Path`, `from vdlc.report import Report`, `from vdlc.config import load_config`, `from vdlc.ollama import chat`, `from vdlc_explain.map import PostJson, read_map, usable, slow_post`, `from vdlc_explain.scan import ExplainInputError, GUIDE`.
  - Add `def arrange(answer: Any, made: Map, film: str, keep: list[str]) -> list[dict[str, Any]]`. Extract `raw = answer.get("lines") if isinstance(answer, Mapping) else answer`. Return `[]` if `raw` is not a list. For each mapping item, normalise to `{"scene": item.get("scene"), "who": item.get("who", "narrator"), "text": item.get("text", ""), "mood": item.get("mood", "calm"), "from": item.get("from", []), "joke": bool(item.get("joke", False))}`. Drop lines whose `scene` is not in `keep` or whose `check_line(...)` list is non-empty. Return accepted lines sorted stably by `keep.index(line["scene"])`.
  - Add `def plain_lines(scene: str, made: Map) -> list[dict[str, Any]]`, returning `_plain_lines(scene, made, "everyone")`.
  - Add `_plain_lines(scene: str, made: Map, film: str) -> list[dict[str, Any]]`. Collect claim names from `claims(made)` whose name contains a scene key: `purpose` for `door`, `journey` or `part` for `belt`, `decision` for `gate`, `part` for `talk` and `rooms`, `start` for `end` and `desk`. For each matching row prefer `entry["dev" if film == "developer" else "plain"]` when it is a string, then `entry["what"]`, then the row sentence. If no matching row exists, read `made["plain"]` or `made["dev"]` as a `scene -> text` mapping or as a list of `{"scene", "text"}` dicts. Return `[{"scene": scene, "who": "narrator", "text": " ".join(sentences), "mood": "calm", "from": names, "joke": False}]`, or `[]` when no text is found.
  - Add `def read_lines(path: str | Path) -> dict[str, Any]` using `Path(path).read_text(encoding="utf-8")` and `json.loads`; raise `ExplainInputError(f"{path}: {exc}")` on `OSError`/`json.JSONDecodeError`.
  - Add `def write_lines(root: str | Path, film: str, script: dict[str, Any]) -> None`. Raise `ExplainInputError` when `film not in FILMS`, `script.get("film") != film`, or `script.get("lines")` is not a list. Normalise every line to exactly `{"id", "scene", "who", "text", "mood", "from", "joke"}` and raise `ExplainInputError` if any key is missing. Write `Path(root) / GUIDE / f"{film}.json"` with `json.dumps({"film": film, "lines": lines}, ensure_ascii=False, indent=2) + "\n"`, creating parents.
  - Add `def check_lines(root: str | Path, made: Map) -> list[str]`. For each `film in FILMS`, read `Path(root) / GUIDE / f"{film}.json"` when present. Check `script["film"] == film`, `set(script) == {"film", "lines"}`, each line has exactly the seven keys, ids are unique across both films, `check_line(...)` is empty, and total words are at most 150 for `everyone` and 250 for `developer`. Use `_word_count` as the count of `re.findall(r"[\w'-]+", text)` across all `line["text"]`. Return all problem strings.
  - Add `def lines_repo(root: str | Path = ".", note: str = "", reply: str = "", films_for: str = "both", post_json: PostJson = slow_post) -> tuple[Report, bool]`. If `reply` is non-empty, raise `ExplainInputError("reply handling is added in phase 3")` in this phase.
  - In `lines_repo`, read `made = read_map(root)`. If `usable(made)` is non-empty, raise `ExplainInputError(reason)`. If `_traveller(made)` is empty, raise `ExplainInputError("the traveller is missing")`. If `films_for not in (*FILMS, "both")`, raise `ExplainInputError(f"unknown film: {films_for}")`.
  - For `films_for == "both"` process `FILMS`; otherwise process `(films_for,)`. Keep `next_id = 1` before the loop. For each film, `keep = scenes(made, film)`. Try two model attempts: call `_ask(made, film, keep, note, post_json)` where `_ask` calls `chat(_prompt(...), load_config().text_model, post_json=post_json)`. Review with `_review(answer, made, film, keep)`, which returns `(accepted, problems)`: `accepted` is `arrange(...)`, and `problems` records raw lines with an unknown scene, raw lines rejected by `check_line`, missing selected scenes, or total words over the film limit. If no problems, accept `accepted`.
  - After two failed attempts, build fallback lines by extending `_plain_lines(scene, made, film)` for each scene in `keep`. If the fallback is empty, raise `ExplainInputError(f"no plain lines for {film}")`.
  - Assign ids with `_number(lines, next_id) -> int`: set `line["id"] = number` in order and return the next number. Run `_check_film(lines, film, made)` before writing; raise `ExplainInputError("\n".join(problems))` if it reports anything. Write with `write_lines(root, film, {"film": film, "lines": lines})` and add a `Report.add` message.
  - `_check_film` enforces each `check_line`, total word limit, everyone rooms containing no path and naming at most three distinct unseen part names, and developer rooms containing the path of every `_unseen_parts(made)` part.
  - `_prompt(made, film, keep, note)` returns text containing `"Write the lines for the {film} film"`, the ordered scene list, the exact JSON line schema, `json.dumps(made, ensure_ascii=False, sort_keys=True, default=str)`, and `f"Note: {note}"`.
  - `check_lines` must be callable after writing and must not mutate files.
- `tests/explain/test_lines_write.py`: new tests. Use `from tests.explain.test_map_check import Model, mapped` and `from vdlc_explain.map import claims`. No network, servers, threads, or mock scopes; pytest fixtures clean up.

**Definition of done:**
- [ ] `tests/explain/test_lines_write.py`, `test_lines_repo_writes_everyone_shape_and_keys`: `made = mapped(root)`; build a fake answer with one short line per `scenes(made, "everyone")` using a real claim name from `claims(made)` and `who="narrator"`; call `lines_repo(root, films_for="everyone", post_json=Model(answer))`; assert `docs/explain/everyone.json` exists, `json.loads` is exactly `{"film": "everyone", "lines": [...]}`, every line has exactly `{id, scene, who, text, mood, from, joke}`, and ids are positive and increasing; proves spec 1 and 3.
- [ ] `tests/explain/test_lines_write.py`, `test_lines_repo_writes_both_and_ids_continue`: make the model fail twice with `Model({"lines": []}, {"lines": []})`; call `lines_repo(root, films_for="both", post_json=...)`; assert both files exist, everyone ids are all lower than every developer id, and developer scene order has `desk` before `end`; proves spec 2, 3, 4 and 20.
- [ ] `tests/explain/test_lines_write.py`, `test_arrange_drops_unknown_scenes_and_invalid_lines`: call `arrange` with one line whose `scene` is not in `keep` and one line with an unknown `from`; assert only clean in-scene lines are returned; proves spec 11.
- [ ] `tests/explain/test_lines_write.py`, `test_plain_lines_use_map_sentences`: on `mapped(root)`, call `plain_lines("door", made)`; assert a non-empty line with `joke is False`, `who == "narrator"`, and `from` naming a real claim; proves the fallback source shape.
- [ ] `tests/explain/test_lines_write.py`, `test_check_lines_reports_total_word_limit`: write a script with more than 150 words of short everyone lines via `write_lines`, call `check_lines(root, made)`, and assert a problem mentioning the everyone limit; repeat with 251 developer words and assert a developer problem; proves spec 18.
- [ ] `tests/explain/test_lines_write.py`, `test_lines_repo_missing_traveller_and_unusable_map_raise`: write a map with no traveller and call `lines_repo`; assert `ExplainInputError` containing `"traveller"` and no film file. For an unusable map, assert `ExplainInputError` contains the `usable(made)` reason and no film file; proves spec 12 and 13.
- [ ] No teardown beyond pytest fixtures is needed; no process, thread, server, or network fixture is created.

**Verify:**
```bash
python -m pytest tests/explain/test_lines_write.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Add the `lines` command, replies and `--for`
<!-- phase: 3 -->
<!-- targets: vdlc_explain/lines.py, vdlc_explain/__main__.py, tests/explain/test_lines_command.py -->
<!-- frozen: tests/explain/test_lines.py, tests/explain/test_lines_write.py, tests/explain/test_map.py, tests/explain/test_map_check.py, tests/explain/test_page.py, tests/explain/test_page_command.py, tests/explain/test_page_pull_request.py, tests/explain/test_page_readme.py, tests/explain/test_scan.py, tests/cartoon/test_lines.py, tests/test_readme.py -->

**Goal:** The `lines` command parses `--note`, `--reply` and `--for`, dispatches to `lines_repo`, edits existing film files with `/line 3 …`, `/line 3 drop` and `/lines note`, and still leaves the whole suite passing.

**Changes:**
- `vdlc_explain/lines.py`: add `from vdlc_cartoon.lines import edit as cartoon_edit` and implement replies.
  - Add `def edit(films: dict[str, dict[str, Any]], reply: str) -> dict[str, dict[str, Any]]`. If `reply` matches `^/line\s+(\d+)\s+drop$`, remove the line whose `id` equals the captured number from the film containing it and return `films`. If it matches `^/line\s+(\d+)\s+(.+)$`, find the line whose `id` equals the number and set `line["text"] = captured_text.strip()`; keep all other keys and the `{"film", "lines"}` shape. If `reply.startswith("/lines ")`, replace every film script with `cartoon_edit(script, reply, terms=())` and return `films`. Otherwise return `films` unchanged.
  - In `lines_repo`, before reading the map, handle non-empty `reply`: collect existing `docs/explain/everyone.json` and `docs/explain/developer.json` via `read_lines`; raise `ExplainInputError("no lines to edit")` when none exist; call `edit(films, reply)`; write every returned film with `write_lines`; add a report message; return `(report, True)`. This branch makes no model call.
- `vdlc_explain/__main__.py`: import `lines_repo` from `vdlc_explain.lines`. In `build_parser()` add:
  - `lines = commands.add_parser("lines", help="Write the film lines: docs/explain/everyone.json and/or developer.json. Needs OLLAMA_API_KEY.")`
  - `lines.add_argument("--note", default="", help="What to change in the lines.")`
  - `lines.add_argument("--reply", default="", help="A reply: /line 3 ... or /lines note.")`
  - `lines.add_argument("--for", dest="films_for", choices=("everyone", "developer", "both"), default="both", help="Which film or films to write.")`
  - In `run(args)`, before the existing command branches, add `if args.command == "lines": return lines_repo(args.root, note=args.note, reply=args.reply, films_for=args.films_for)`. Keep `build_parser()`, `run(args)` and `main(argv)` signatures unchanged.
- `tests/explain/test_lines_command.py`: new tests. Use `from vdlc.report import Report`, `from vdlc_explain.__main__ import build_parser, run`, `from vdlc_explain.lines import edit, lines_repo, write_lines`, and `from vdlc_cartoon.lines import edit as cartoon_edit`. Use `monkeypatch` only; no network, servers, threads, or live model.

**Definition of done:**
- [ ] `tests/explain/test_lines_command.py`, `test_lines_parser_defaults_to_both`: `args = build_parser().parse_args(["lines"])`; assert `args.command == "lines"`, `args.note == ""`, `args.reply == ""`, `args.films_for == "both"`; proves spec 25 default.
- [ ] `tests/explain/test_lines_command.py`, `test_run_lines_calls_lines_repo_with_arguments`: monkeypatch `vdlc_explain.__main__.lines_repo` to capture `(root, note, reply, films_for)` and return `(Report(), True)`; parse `["--root", "R", "lines", "--note", "n", "--reply", "/line 1 x", "--for", "developer"]`; call `run(args)`; assert every captured value; proves the subcommand dispatch.
- [ ] `tests/explain/test_lines_command.py`, `test_edit_replaces_text_and_keeps_shape`: build `films = {"everyone": {"film": "everyone", "lines": [{"id": 3, "scene": "door", "who": "narrator", "text": "old", "mood": "calm", "from": ["purpose"], "joke": False}]}}`; call `edit(films, "/line 3 new words")`; assert id 3 text is `"new words"` and the outer keys are still `{"film", "lines"}`; proves spec 22.
- [ ] `tests/explain/test_lines_command.py`, `test_edit_drops_line`: same film; call `edit(films, "/line 3 drop")`; assert no line with id 3 remains; proves spec 23.
- [ ] `tests/explain/test_lines_command.py`, `test_lines_note_matches_cartoon`: make two independent copies of a film dict; call `edit(copy, "/lines note")` and `cartoon_edit(other_copy, "/lines note", terms=())`; assert the resulting lines are equal; proves spec 24.
- [ ] `tests/explain/test_lines_command.py`, `test_lines_repo_reply_edits_existing_file`: create `docs/explain/everyone.json` with `write_lines`, call `lines_repo(root, reply="/line 1 new words", post_json=Model())`; assert the file’s line 1 text changed and `Model` was not called; proves reply handling through `lines_repo`.
- [ ] `tests/explain/test_lines_command.py`, `test_note_reaches_the_model_prompt`: monkeypatch `vdlc_explain.lines.chat` with a function that records the prompt and returns a valid answer; call `lines_repo(root, note="keep it short", post_json=Model())`; assert `"keep it short"` appears in the recorded prompt; proves spec 21.
- [ ] `tests/explain/test_lines_command.py`, `test_for_everyone_writes_only_everyone`: call `lines_repo(root, films_for="everyone", post_json=Model(...))`; assert `everyone.json` exists and `developer.json` does not; proves spec 25.
- [ ] No teardown beyond pytest fixtures is needed; no process, thread, server, or network fixture is created.

**Verify:**
```bash
python -m pytest tests/explain/test_lines_command.py -v
python -m pytest -q
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The exact map fields for `purpose`, `journey`, `decisions`, `parts`, `start`, `plain`, `dev` and `words` are not fully shown. The tolerant helpers and fallback order are exercised by Phase 1 and Phase 2 tests; if the real field names differ, those tests fail before the CLI is wired.
- `vdlc.ollama.chat` and `load_config().text_model` usage could differ in argument order. Phase 2 monkeypatches `chat` and uses the real import path; a signature mismatch fails Phase 2 immediately.
- `vdlc_cartoon.lines.edit` may reject `/lines note` or require different terms. Phase 3’s `test_lines_note_matches_cartoon` compares against the real cartoon function and will catch it.
- Heuristic name, number, path and term checks can be too strict or too loose. Phase 1’s clean-line and rejection tests plus Phase 3’s whole-suite run catch regressions.
- Room filtering can omit `rooms` or over-select unseen parts. Phase 1 order/omission tests and Phase 2 `_check_film` room checks catch this.
- IDs can collide across both films or restart incorrectly for a single film. Phase 2’s both-films test and Phase 3’s `--for everyone` test catch this.
- Existing tests can break from new imports or parser changes. Phase 3’s `python -m pytest -q` is the gate.

## Open questions
- `plain_lines(scene, made)` has no film argument, but spec 20 needs both `plain` and `dev`. Assumption: the public function returns the everyone/`plain` form; `lines_repo` calls private `_plain_lines(scene, made, film)` for the developer/`dev` form.
- Map entry shapes for `plain` and `dev` are not shown. Assumption: the implementation prefers `entry["plain"]` or `entry["dev"]`, then `entry["what"]`, then the `claims(made)` row sentence; if absent, it reads a top-level `plain`/`dev` mapping or list keyed by scene. The fallback tests use the real map and fail if this order is wrong.
- Part entry keys are not fully shown. Assumption: helpers accept `path`/`folder`/`file`/`dir`/`directory` for a folder and `what`/`name`/`title`/`label` for a human name, plus `outside`/`is_outside` for the outside flag. The plan stays buildable because unknown keys simply produce no path or name rather than inventing one.
- `who` is assumed to be `"narrator"` or the map’s `traveller.name`; `from` a list of claim-name strings; `joke` a bool; `mood` any non-empty string. These match the spec open questions.
- When only one film is written, ids start at 1. When both are written, ids continue in `FILMS` order (`everyone` then `developer`). This matches the spec open question.
- `/lines note` is delegated to `vdlc_cartoon.lines.edit` with empty terms because `edit(films, reply)` has no map parameter. This is the same observable behaviour as the cartoon function for the same reply.
- `Report.add` is assumed to accept a single string. Existing report usage in the repository defines that shape; Phase 2 and Phase 3 tests use `Report()` only as a return value.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/034-vdlc-explain-piece-4-the-lines/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/034-vdlc-explain-piece-4-the-lines`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

