<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-3@48dacfc -->
## Approach
Add a single new module, `vdlc_cartoon/lines.py`, plus one `lines` subcommand, building the smallest deterministic script pipeline: split book narration into sentence lines, let a model reply only reference book-line ids or propose added lines, validate the reply before writing, retry once, fall back to book words only, support `/line` edits, and write `cartoon/script.json` and `script.md` without touching `vdlc/`, workflows, templates, shows or dependencies.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `python -m vdlc_cartoon lines films/<film> [--note TEXT] [--reply "/line …"] [--force]` writes `cartoon/script.json` and `script.md` with the required fields and allowed `who`/`mood` values, keeps an existing script unless there is a note or `--force`, and exits 1 when a supplied note fails while keeping the script. | 1, 2, 3, 4, 21, 22, 23, 24, 25, 26, 29 | 4 |
| `book_lines(book, who)` cuts narration only between sentences and numbers book lines `<panel>.n1` / `<panel>.d1`; the model reply only says existing book-line ids or new `{who, text, mood}` lines; and `arrange(reply, book, cast, terms)` keeps every book line exactly once and unchanged while enforcing: every panel once and in order; every book line once; narration in its panel and order; spoken lines in their scene; at most 5 added lines per panel, 12 words and 90 characters each; no markup, Chinese, link, planning note or blocked term; a known speaker, two joined, or one unseen story-named film voice; added lines never `extra-N` or `narrator`; total `seconds(lines)` at most 1.6 times the book alone; `LinesError` names the first broken rule. | 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 27 | 1, 2, 3 |
| `lines_film(...)` retries once with the reason, then falls back to the book's words only with a `warn` row, allows 300 seconds for the book-sized reply, and provides `edit`, `show`, `plain_lines` and `read_script`; `/line 3 new words` and `/line 3 drop` work, and `show(script, cast)` numbers added lines through the film in `script.md`. | 18, 19, 20, 25, 26, 27, 28 | 1, 4 |
| Offline tests in `tests/cartoon/test_lines.py` on The Field Snail prove Yang's ten lines of version B pass, each rule is broken once, the retry and fallback work, and every reply is covered. | 31 | 1, 2, 3, 4 |
| A person can review and merge the script before anything is recorded or filmed; no sound or video is produced or committed, and no film is posted. | 30 | 4 |
| The existing tests still pass. | 32 | 4 |

## Phase 1: Book lines and script helpers
<!-- phase: 1 -->
<!-- targets: vdlc_cartoon/lines.py, tests/cartoon/test_lines.py -->
<!-- frozen: vdlc/**, requirements.txt, templates/vdlc-book.yml, .github/workflows/vdlc-github-book.yml, tests/cartoon/test_book.py, tests/cartoon/test_cast.py, tests/cartoon/test_figures.py, tests/cartoon/test_imports.py -->

**Goal:** `book_lines`, `seconds`, `read_script`, `plain_lines` and `show` produce deterministic, reviewable script data without any model call.

**Changes:**
- `vdlc_cartoon/lines.py`: create the module with imports `json`, `re`, `copy.deepcopy`, `pathlib.Path`, `typing.Any`, `Callable`, `Iterable`, `Mapping`, `Sequence`, and `from vdlc_cartoon.book import CartoonInputError`.
- Add `class LinesError(Exception): ...`.
- Add `def _panel_ids(book: dict) -> list[str]`: flatten `book["scenes"][*]["panels"][*]["id"]` in book order.
- Add `def _sentence_split(text: str) -> list[str]`: return `[]` for empty/whitespace text; otherwise `re.split(r"(?<=[.!?])\s+", text.strip())` and drop empty strings. Never split on commas, semicolons or colons.
- Add `def _speaker_name(who, speaker: str) -> str`: if `who is None`, return `speaker`; if callable, return `str(who(speaker))`; if mapping, return `str(who.get(speaker, speaker))`; otherwise return `speaker`.
- Add `def book_lines(book: dict, who: Mapping[str, str] | Callable[[str], str] | None = None) -> list[dict]`. For each panel in book order:
  - narration: `text = str(panel.get("narration") or "")`; for each sentence from `_sentence_split(text)`, emit `{"id": f"{panel_id}.n{n}", "panel": panel_id, "who": "narrator", "text": sentence, "mood": "", "added": False}`, numbering `n` from 1 only for non-empty sentences.
  - dialogue: iterate `panel.get("dialogue") or []`; skip entries whose `line` is empty; number emitted lines `d` from 1 as `f"{panel_id}.d{d}"`; emit `{"id": ..., "panel": panel_id, "who": _speaker_name(who, str(item.get("speaker") or "")), "text": str(item.get("line") or ""), "mood": "", "added": False}`.
- Add `def seconds(lines: Sequence[dict]) -> float`: count words with `re.findall(r"[A-Za-z0-9']+", str(line.get("text") or ""))`, add `max(1.0, word_count / 2.5)` per line, return `round(total, 3)`.
- Add `def read_script(film_path: str | Path) -> dict`: read `Path(film_path) / "cartoon" / "script.json"` with `encoding="utf-8"`; raise `CartoonInputError(f"missing script: {path}")` when absent; catch `json.JSONDecodeError` and raise `CartoonInputError(f"unreadable script: {path}")`.
- Add `def plain_lines(script: dict) -> list[str]`: return `[str(line["text"]) for line in script["lines"]]`.
- Add `def show(script: dict, cast: Iterable[str] | Mapping[str, object]) -> str`: return Markdown with `# {title}`, `Film: {film}`, `Source: {source}`, then each line in `script["lines"]` order. Group with `## {panel}` only when the panel changes. Book lines use `- {line["id"]} {who}{mood_suffix}: {text}`. Added lines use film-wide counter `A1`, `A2`, … in playback order: `- A{n} {who}{mood_suffix}: {text}`. `mood_suffix` is ` f" ({mood})"` when mood is non-empty. End with exactly one trailing newline. The `cast` argument is accepted for the approved signature; no cast-file change is made.
- `tests/cartoon/test_lines.py`: add offline tests for only the above.
  - `test_field_snail_book_lines_ids_and_sentences`: load `tests/cartoon/studio/films/002-field-snail/book/script.json`; call `book_lines(book, None)`; assert every narration id matches `r".+\.n\d+$"`, every dialogue id matches `r".+\.d\d+$"`, numbers start at 1 per panel/kind, and every emitted text appears inside the original panel narration/dialogue text.
  - `test_book_lines_empty_narration_and_dialogue_create_no_line`: small in-test book with empty narration and one empty dialogue; assert no `.n` or `.d` line is emitted for it.
  - `test_seconds_counts_words`: assert `seconds([{"text": "one two three"}]) == 1.2`.
  - `test_read_script_reads_cartoon_script_json`: `tmp_path / "cartoon" / "script.json"` with `{"film": "f", "title": "t", "source": "book", "lines": []}`; assert `read_script(tmp_path) == data`; missing file raises `CartoonInputError`.
  - `test_plain_lines_returns_text_in_order`: assert `plain_lines({"lines": [{"text": "a"}, {"text": "b"}]}) == ["a", "b"]`.
  - `test_show_numbers_added_lines_across_film`: script with one book line and two added lines in different panels; assert `"- A1 "` appears before `"- A2 "`, both are after the book line, and the returned text ends with `"\n"`.

**Definition of done:**
- [ ] `tests/cartoon/test_lines.py`, tests `test_field_snail_book_lines_ids_and_sentences`, `test_book_lines_empty_narration_and_dialogue_create_no_line`, `test_seconds_counts_words`, `test_read_script_reads_cartoon_script_json`, `test_plain_lines_returns_text_in_order`, `test_show_numbers_added_lines_across_film`: prove behaviours 5, 6, 28 and the `seconds`/`show`/`plain_lines` parts of the intent with the concrete assertions above.
- [ ] No file under `vdlc/`, `requirements.txt`, `templates/vdlc-book.yml` or `.github/workflows/vdlc-github-book.yml` changes.

**Verify:**
```bash
python -m pytest tests/cartoon/test_lines.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Arrange structural rules
<!-- phase: 2 -->
<!-- targets: vdlc_cartoon/lines.py, tests/cartoon/test_lines.py -->
<!-- frozen: vdlc/**, requirements.txt, templates/vdlc-book.yml, .github/workflows/vdlc-github-book.yml, tests/cartoon/test_book.py, tests/cartoon/test_cast.py, tests/cartoon/test_figures.py, tests/cartoon/test_imports.py -->

**Goal:** `arrange` accepts only a reply whose panels, book-line references, narration placement and spoken-line scenes match the book before any added-line rule is applied.

**Changes:**
- `vdlc_cartoon/lines.py`: add `_MOODS = {"", "happy", "excited", "shock", "deadpan"}` and helper `def _cast_names(cast: Iterable[str] | Mapping[str, object]) -> list[str]`: mapping keys become names; iterable items may be strings or dicts with a `"name"` key; preserve order and deduplicate.
- Add `def _slug(name: str) -> str`: lower-case, replace every run of non-alphanumeric characters with `"-"`, strip `"-"`.
- Add `def _book_speaker_map(book: dict, cast_names: list[str]) -> dict[str, str]`: for each unique dialogue speaker, use the exact cast name if present; else use the single cast name whose `_slug` equals `_slug(speaker)`; else use `"narrator"`.
- Add `def _book_line_map(book: dict, cast_names: list[str]) -> dict[str, dict]`: index `book_lines(book, _book_speaker_map(book, cast_names))` by `id`.
- Add `def _scene_of_panel(book: dict) -> dict[str, int]`: panel id to scene index.
- Add `def _parse_reply(text: str) -> dict`: strip whitespace and Markdown code fences; take the first `{` through the last `}`; `json.loads`; raise `LinesError("reply-shape: reply is not a JSON object")` for invalid JSON or non-dict.
- Add `def arrange(reply: dict, book: dict, cast: Iterable[str] | Mapping[str, object], terms: Iterable[str]) -> list[dict]` with validation in exactly this order:
  1. `reply-shape`: `reply` is a dict with exactly `{"panels"}`; `panels` is a list; each panel is a dict with exactly `{"id", "lines"}`; `id` and `lines` have the right types; each line is either exactly `{"say": str}` where `say` is an existing book-line id, or exactly `{"who": str, "text": str, "mood": str}`. Extra fields, missing fields, or unknown `say` raise `LinesError("reply-shape: ...")`.
  2. `every-panel-once-and-in-order`: reply panel ids exactly equal `_panel_ids(book)`.
  3. `every-book-line-once-and-unchanged`: every `say` id occurs exactly once and all book ids from `_book_line_map` occur exactly once.
  4. `narration-panel-and-order`: for each reply panel, narration `say` ids whose source panel differs from the reply panel id, or whose source order is not increasing, raise `LinesError("narration-panel-and-order: ...")`.
  5. `spoken-line-scene`: for each dialogue `say` placed under a reply panel, require `_scene_of_panel[book_line["panel"]] == _scene_of_panel[reply_panel_id]`; otherwise raise `LinesError("spoken-line-scene: ...")`.
- Build and return `list[dict]` in reply order. For `say`, copy the exact `book_map[say]` dict unchanged. For new lines, assign `id = f"{panel_id}-{n}"` with `n` starting at 1 per panel, and `{"id": id, "panel": panel_id, "who": who, "text": text, "mood": mood, "added": True}`.
- Defer phases 3 rules: Phase 2 `arrange` must not yet reject added-line limits, text content, speaker names or duration.
- `tests/cartoon/test_lines.py`: add structural tests. Use helper `_field_book()` and `_valid_reply(book)` that emits every book line as `{"say": id}` in book panel order.
  - `test_arrange_accepts_field_snail_yang_version_b_ten_lines`: build `_valid_reply` and insert ten added lines for `who="Yang"` across panels, at most 5 in one panel; call `arrange(reply, book, ["Yang"], ())`; assert success and every book line equal to its `book_lines` dict.
  - `test_arrange_reply_shape_rejects_unknown_say_extra_field_missing_field`: parameterized three mutations; assert `str(exc.value).startswith("reply-shape:")`.
  - `test_arrange_panel_rule_rejects_omitted_repeated_reordered`: parameterized three panel-list mutations; assert `str(exc.value).startswith("every-panel-once-and-in-order:")`.
  - `test_arrange_book_line_rule_rejects_omitted_repeated`: parameterized omission and duplication of one `say`; assert `str(exc.value).startswith("every-book-line-once-and-unchanged:")`.
  - `test_arrange_narration_rule_rejects_wrong_panel_and_order`: small in-test book with two narration sentences in one panel and another panel; parameterized wrong-panel and reversed-order cases; assert `str(exc.value).startswith("narration-panel-and-order:")`.
  - `test_arrange_spoken_rule_rejects_dialogue_outside_scene`: small in-test book with two scenes; move a dialogue `say` into the other scene; assert `str(exc.value).startswith("spoken-line-scene:")`.

**Definition of done:**
- [ ] `tests/cartoon/test_lines.py`, tests `test_arrange_accepts_field_snail_yang_version_b_ten_lines`, `test_arrange_reply_shape_rejects_unknown_say_extra_field_missing_field`, `test_arrange_panel_rule_rejects_omitted_repeated_reordered`, `test_arrange_book_line_rule_rejects_omitted_repeated`, `test_arrange_narration_rule_rejects_wrong_panel_and_order`, `test_arrange_spoken_rule_rejects_dialogue_outside_scene`: prove behaviours 7–12 and 17 for the structural part, and prove the valid Field Snail reply keeps every book line unchanged.
- [ ] `arrange` raises `LinesError` with the exact rule prefixes above and nothing else for these failures.

**Verify:**
```bash
python -m pytest tests/cartoon/test_lines.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Added-line content, speaker and duration rules
<!-- phase: 3 -->
<!-- targets: vdlc_cartoon/lines.py, tests/cartoon/test_lines.py -->
<!-- frozen: vdlc/**, requirements.txt, templates/vdlc-book.yml, .github/workflows/vdlc-github-book.yml, tests/cartoon/test_book.py, tests/cartoon/test_cast.py, tests/cartoon/test_figures.py, tests/cartoon/test_imports.py -->

**Goal:** `arrange` rejects every added line that breaks a limit, text rule, speaker rule or the 1.6× duration rule, while still accepting the valid Field Snail Yang reply.

**Changes:**
- `vdlc_cartoon/lines.py`: add `from vdlc.lint import BlockedTerm, lint_prompt`; add constants `_WORD_RE = re.compile(r"[A-Za-z0-9']+")`, `_MARKUP_RE = re.compile(r"[<>]|\*\*|__|`|^#", re.MULTILINE)`, `_CHINESE_RE = re.compile(r"[\u4e00-\u9fff]")`, `_LINK_RE = re.compile(r"https?://|www\.", re.IGNORECASE)`, `_PLANNING_RE = re.compile(r"\b(todo|tbd|note:|planning|outline|placeholder)\b", re.IGNORECASE)`.
- Add `def _word_count(text: str) -> int`: `len(_WORD_RE.findall(text))`.
- Add `def _check_added_text(text: str, terms: Iterable[str]) -> None`: raise `LinesError("text-content: ...")` if markup, Chinese, link or planning note matches; call `lint_prompt(text, terms)` and convert `BlockedTerm` into `LinesError("text-content: blocked term: ...")`.
- Add `def _story_names(book: dict) -> list[str]`: collect `\b[A-Z][a-z]{2,}\b` from `title`, `logline`, every panel `narration`, and every dialogue `line`/`gloss`; exclude common words `{"The","And","But","Then","When","She","He","They","His","Her","Their","This","That","With","From","For"}`; preserve first-seen order.
- Add `def _unseen_voice(book: dict, cast_names: list[str]) -> str | None`: return the single story name not in `cast_names`, else `None`.
- Add `def _check_added_speaker(who: str, cast_names: list[str], unseen: str | None) -> None`: raise `LinesError("speaker: ...")` for `who == "narrator"`, `re.fullmatch(r"extra-\d+", who)`, `who.count("+") > 1`, a two-part joined speaker when either part is not in `cast_names`, a single speaker not in `cast_names` and not equal to `unseen`, or an empty speaker.
- Extend `arrange` after the `spoken-line-scene` checks, in this exact order:
  1. `added-line-limit`: per reply panel, count new lines; more than 5 raises; any new line with `_word_count(text) > 12` or `len(text) > 90` raises.
  2. `text-content`: call `_check_added_text` for every new line.
  3. `speaker`: call `_check_added_speaker` for every new line.
  4. `duration`: compute `book_duration = seconds(book_lines(book, None))`; compute `arranged_duration = seconds(out)`; if `book_duration > 0` and `arranged_duration > 1.6 * book_duration + 1e-9`, raise `LinesError("duration: ...")`.
- `tests/cartoon/test_lines.py`: add tests using the Phase 2 `_valid_reply` helper.
  - `test_arrange_added_limit_rejects_six_per_panel`: add six new lines to one panel; assert `str(exc.value).startswith("added-line-limit:")`.
  - `test_arrange_added_limit_rejects_overlong_text`: parameterized 13-word text and 91-character text; assert `added-line-limit`.
  - `test_arrange_text_rule_rejects_markup_chinese_link_planning_blocked`: parameterized texts `"<b>hi</b>"`, `"你好"`, `"see https://example.com"`, `"TODO later"`, and `"forbidden"` with `terms=("forbidden",)`; assert `text-content`.
  - `test_arrange_speaker_rule_rejects_unknown_three_extra_narrator`: parameterized `who="Nobody"`, `who="a+b+c"`, `who="extra-1"`, `who="narrator"`; assert `speaker`.
  - `test_arrange_accepts_one_unseen_story_named_voice`: small book with `title="Grandma's Garden"`, cast `["Yang"]`, one added line `who="Grandma"`; assert success.
  - `test_arrange_duration_rule_rejects_too_long`: small one-line book; add five 12-word lines to one panel; assert `duration`.
  - Re-run `test_arrange_accepts_field_snail_yang_version_b_ten_lines` with cast `["Yang"]` and ensure the ten version-B fixture lines stay short enough to pass duration.

**Definition of done:**
- [ ] `tests/cartoon/test_lines.py`, tests `test_arrange_added_limit_rejects_six_per_panel`, `test_arrange_added_limit_rejects_overlong_text`, `test_arrange_text_rule_rejects_markup_chinese_link_planning_blocked`, `test_arrange_speaker_rule_rejects_unknown_three_extra_narrator`, `test_arrange_accepts_one_unseen_story_named_voice`, `test_arrange_duration_rule_rejects_too_long`: prove behaviours 13–16 and the `speaker` exception for one unseen story-named voice.
- [ ] `test_arrange_accepts_field_snail_yang_version_b_ten_lines` still passes after all rules are enabled.

**Verify:**
```bash
python -m pytest tests/cartoon/test_lines.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Edit, lines_film, retry/fallback and CLI
<!-- phase: 4 -->
<!-- targets: vdlc_cartoon/lines.py, vdlc_cartoon/__main__.py, tests/cartoon/test_lines.py -->
<!-- frozen: vdlc/**, requirements.txt, templates/vdlc-book.yml, .github/workflows/vdlc-github-book.yml, tests/cartoon/test_book.py, tests/cartoon/test_cast.py, tests/cartoon/test_figures.py, tests/cartoon/test_imports.py -->

**Goal:** `python -m vdlc_cartoon lines films/<film>` writes or preserves the reviewable script as specified, including `/line` edits, one retry, fallback, 300-second model timeout and exit codes 0/1/2.

**Changes:**
- `vdlc_cartoon/lines.py`: add `from pathlib import Path`, `from vdlc.report import Report`, `from vdlc.ollama import chat`, `from vdlc.lint import blocklist`, `from vdlc_cartoon.book import read_book`, `from vdlc_cartoon.cast import read_cast`.
- Add `def slow_post(prompt: str) -> str`: return `chat(prompt, timeout=300)`. Add `def _chat(prompt: str, post_json=None) -> str`: if `post_json is not None`, return `chat(prompt, timeout=300, post_json=post_json)`; else return `slow_post(prompt)`.
- Add `def _load_cast_names(film_path: str | Path) -> list[str]`: return `_cast_names(read_cast(film_path))`.
- Add `def _prompt(book: dict, cast_names: list[str], note: str = "", reason: str = "") -> str`: include the allowed cast names, every book-line id from `book_lines(book, None)`, the reply shape, the rule list, the optional note, and the optional retry `reason`. The exact prose is free; the test only checks that the second prompt contains the first `LinesError` reason.
- Add `def _write_script(film_path: str | Path, script: dict) -> None`: create `Path(film_path) / "cartoon"` with `mkdir(parents=True, exist_ok=True)`; write `script.json` with `json.dumps(script, ensure_ascii=False, indent=2) + "\n"` using UTF-8; write `script.md` with `show(script, [line["who"] for line in script["lines"]])`.
- Add `def edit(script: dict, reply: str, terms: Iterable[str] = ()) -> dict`: deep-copy `script`; parse `reply.strip()` with `re.fullmatch(r"/line\s+(\d+)(?:\s+(.*))?", ...)`; malformed raises `LinesError("reply-shape: malformed /line")`. Select the `N`-th added line in `script["lines"]` order, 1-based. `drop` deletes it. A non-empty new text validates `_word_count(text) <= 12`, `len(text) <= 90`, and `_check_added_text(text, terms)`, then replaces only `text`. Empty action raises `LinesError("reply-shape: missing /line text or drop")`. Out of range raises `LinesError("reply-shape: /line N out of range")`. Set `new["source"] = "edited"` and return the new dict.
- Add `def lines_film(film_path, note: str = "", reply: str = "", force: bool = False, post_json=None, root=None) -> tuple[Report, bool]`:
  - Create `report = Report("VDLC cartoon lines")`; convert `film_path = Path(film_path)`; call `read_book(film_path)`; `cast_names = _load_cast_names(film_path)`; `terms = blocklist(root if root is not None else Path.cwd())`.
  - Compute `script_path = film_path / "cartoon" / "script.json"`. If it exists, load `existing = read_script(film_path)`, else `existing = None`.
  - If `existing is not None and not force and not note and not reply`: `report.add("ok", "lines", "kept existing script")`; return `(report, True)` without writing.
  - If `reply`: require `existing`; otherwise raise `CartoonInputError("cartoon/script.json is required for --reply")`. Call `edit(existing, reply, terms)`, `_write_script`, `report.add("ok", "lines", "edited script")`, return `(report, True)`. On `LinesError`, add `report.add("fail", "lines", str(exc))` and return `(report, False)`.
  - Otherwise generate: build `prompt = _prompt(book, cast_names, note)`. First try `_parse_reply(_chat(prompt, post_json))` then `arrange(..., cast_names, terms)`. If `LinesError`, build retry prompt with `reason=str(exc)` and try once more. If the second try succeeds, use its result and set `source = "edited" if note else "ollama"`.
  - If both tries fail and `note` is non-empty: add `report.add("fail", "lines", f"note failed: {second_exc}")`; return `(report, False)` without writing, preserving `existing`.
  - If both tries fail and `note` is empty: set `lines = book_lines(book, _book_speaker_map(book, cast_names))`, `script = {"film": book.get("film", film_path.name), "title": book.get("title", ""), "source": "book", "lines": lines}`, write it, add `report.add("warn", "lines", f"model reply failed: {second_exc}; using book words only")`, return `(report, True)`.
  - On accepted model reply, set `script = {"film": book.get("film", film_path.name), "title": book.get("title", ""), "source": source, "lines": arranged}`, write it, add `report.add("ok", "lines", "wrote script")`, return `(report, True)`.
- `vdlc_cartoon/__main__.py`: import `lines_film`; in `build_parser()` add `lines = commands.add_parser("lines", help="Write the cartoon script lines.")`, `lines.add_argument("film")`, `lines.add_argument("--note", default="")`, `lines.add_argument("--reply", default="")`, `lines.add_argument("--force", action="store_true")`. In `main()`, dispatch: `cast` keeps the current path; `lines` calls `lines_film(args.film, note=args.note, reply=args.reply, force=args.force)`, catches `(BookInputError, CartoonInputError)` with a `fail`/`input` row and returns 2, emits `report`, and returns `0 if ok else 1`.
- `tests/cartoon/test_lines.py`: add Phase 4 tests. Use `tmp_path` and copy only `tests/cartoon/studio/films/002-field-snail/book/script.json` into `tmp_path / "book" / "script.json"`; monkeypatch `vdlc_cartoon.lines.read_cast` to return `["Yang"]`; monkeypatch `vdlc_cartoon.lines._chat` for model paths.
  - `test_edit_line_replace_and_drop`: script with two added lines; `edit(script, "/line 2 new words")` changes second added text, keeps `added is True`, sets `source == "edited"`; `edit(script, "/line 1 drop")` removes first added line.
  - `test_edit_malformed_and_out_of_range`: parameterized `"/line x"`, `"/line 0 drop"`, `"/line 99 drop"`, `"/line 1"`; assert `LinesError`.
  - `test_lines_film_retry_then_accept`: `_chat` returns invalid JSON first and a valid reply second; assert two calls, second prompt contains `"reply-shape"`, script source `"ollama"`, `script.json` and `script.md` exist.
  - `test_lines_film_fallback_writes_book_script_and_warn`: `_chat` returns invalid JSON both times; assert script source `"book"`, no added lines, `report.emit()` captured output contains `"warn"`, and both files exist.
  - `test_lines_film_keeps_existing_without_note_reply_force`: prewrite script bytes; run `lines_film`; assert `_chat` was not called and both files are byte-identical.
  - `test_lines_film_force_regenerates`: prewrite script; run with `force=True` and a valid `_chat`; assert source changes to `"ollama"`.
  - `test_lines_film_note_failure_keeps_existing_and_exit_1`: prewrite script; `_chat` invalid twice; call `main(["lines", str(film), "--note", "make it fun"])`; assert return 1, both files unchanged, captured output contains `"fail"`.
  - `test_lines_film_note_success_writes_source_edited`: `_chat` valid; call with `--note`; assert return 0, source `"edited"`, both files written.
  - `test_lines_film_reply_edit_and_drop`: prewrite script with added lines; call `main(["lines", str(film), "--reply", "/line 1 new words"])`; assert source `"edited"` and first added text changed; separate drop case removes it.
  - `test_lines_film_input_failure_exit_2`: call `main(["lines", str(tmp_path / "missing")])`; assert return 2 and no script files exist.
  - `test_lines_film_no_sound_or_video`: after successful `lines_film`, assert no file under `film_path` has suffix `.mp4`, `.mov`, `.wav` or `.mp3`.
  - `test_slow_post_uses_300_second_timeout`: monkeypatch `lines.chat` with a fake accepting `**kwargs`; call `lines.slow_post("x")`; assert `kwargs["timeout"] == 300`.

**Definition of done:**
- [ ] `tests/cartoon/test_lines.py`, tests `test_edit_line_replace_and_drop`, `test_edit_malformed_and_out_of_range`, `test_lines_film_retry_then_accept`, `test_lines_film_fallback_writes_book_script_and_warn`, `test_lines_film_keeps_existing_without_note_reply_force`, `test_lines_film_force_regenerates`, `test_lines_film_note_failure_keeps_existing_and_exit_1`, `test_lines_film_note_success_writes_source_edited`, `test_lines_film_reply_edit_and_drop`, `test_lines_film_input_failure_exit_2`, `test_lines_film_no_sound_or_video`, `test_slow_post_uses_300_second_timeout`: prove behaviours 1–4, 18–30 and exit codes 0/1/2 as specified.
- [ ] `python -m vdlc_cartoon lines` is registered and returns 2 on missing film, 1 on a failed note or malformed `/line`, and 0 on a written or intentionally kept script.
- [ ] Final verification runs `python -m pytest -q` and the existing suite still passes; this phase's Verify block remains limited to `tests/cartoon/test_lines.py`.

**Verify:**
```bash
python -m pytest tests/cartoon/test_lines.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Cast-file shape or `read_cast` signature is not fully shown in Facts; Phase 4 isolates it in `_load_cast_names` and tests monkeypatch `read_cast`, so a signature mismatch is caught by `test_lines_film_retry_then_accept`.
- `vdlc.ollama.chat` signature is not fully shown; `_chat` and `slow_post` are the only call sites. `test_slow_post_uses_300_second_timeout` catches a missing `timeout` keyword before the retry/fallback tests.
- The Yang version-B wording is not in the repository; Phase 2/3 keep it as a single `YANG_VERSION_B` test fixture, so only the fixture changes if the prototype wording arrives.
- Duration validation could reject the ten-line fixture; Phase 3 reruns `test_arrange_accepts_field_snail_yang_version_b_ten_lines` after enabling duration, so the fixture will be adjusted there, not in production code.
- The unseen story-named voice rule is deliberately narrow; `test_arrange_accepts_one_unseen_story_named_voice` proves the allowed case, and unknown speakers still fail.
- `show` formatting could drift; Phase 1 asserts only the required added numbering `A1`/`A2` and ordering, not decorative prose.

## Open questions
- Yang's ten lines of version B are not present in the repository. Assumption: they are represented by the `YANG_VERSION_B` test fixture of ten short added lines for Yang across The Field Snail; only that fixture changes if the exact prototype wording is supplied.
- The exact `vdlc.ollama.chat` signature is not in Facts. Assumption: it accepts `timeout` and `post_json`; all use is through `_chat`/`slow_post`, so one adapter change fixes a different real signature without touching tests.
- The exact `read_cast` return shape is not in Facts. Assumption: `_cast_names` accepts a mapping, a string iterable, or dicts with `"name"`; tests monkeypatch `read_cast` to a list of names.
- Return types not fixed by the design are fixed here: `book_lines -> list[dict]`, `arrange -> list[dict]`, `seconds -> float`, `edit -> dict`, `show -> str`, `plain_lines -> list[str]`, `read_script -> dict`.
- Word counting and duration are fixed here: regex word count and `max(1.0, words / 2.5)` per line.
- Markup, Chinese, link and planning-note detection are fixed as the regexes in Phase 3; blocked terms always go through `vdlc.lint.lint_prompt`.
- Empty `--note` and empty `--reply` mean “not supplied”. A successful `--note` sets `source` to `"edited"`; fallback sets `"book"`; accepted model output without a note sets `"ollama"`.
- The first-broken-rule order is fixed as shape, panel order, book-line once, narration, spoken scene, added limit, text, speaker, duration.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/025-vdlc-cartoon-piece-3-the-added/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/025-vdlc-cartoon-piece-3-the-added`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

