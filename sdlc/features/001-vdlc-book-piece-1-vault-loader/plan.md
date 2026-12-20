<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#piece-1@63652fb -->
## Approach
Create a small repository-root `vdlc/` package in four reviewable slices: first the reusable config/lint/report helpers, then the vault loader and `tmp_path` fixture, then the `check` CLI that wires loader, lint, report, and exit codes together, and finally the injected Ollama client. The plan changes no existing vault, card, or workflow file; every phase adds focused pytest coverage and runs only its own test file(s).

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `python -m vdlc check films/001-walter-dad` loads the film's scenes sorted by `order`, its cards by id and its `story.canvas` (or `None`), prints a Markdown report, appends it to `GITHUB_STEP_SUMMARY` when that is set, and exits 0. | 1, 2, 3, 15, 16 | 1, 2, 3 |
| A scene link to a missing card, a missing sketch file, a canvas `file` node pointing at a missing file, and a blocklisted term in any card prompt text each fail the check with a named row and exit 1. | 4, 5, 6, 12 | 3 |
| `[guess:` markers are reported as a count per scene, as a warning rather than a failure. | 13, 14 | 3 |
| Every prompt passes `lint_prompt(text, terms)` first, which raises `BlockedTerm(term)` naming the hit; `vdlc/ollama.py`'s `chat` parses JSON replies and retries once on invalid JSON; model names, host and keys come from the environment variables in `vdlc/config.py` with the documented defaults. | 8, 9, 10, 11, 17, 18, 19, 20, 21, 22 | 1, 4 |
| pytest tests in `tests/`, one file per module and using the `vault` fixture (`tmp_path` copies of `films/001-walter-dad` and `cards/`) with no network or keys, cover film 001 checking clean, the broken link, missing file and blocked term failures, and `chat` driven by a fake `post_json`. | 1, 4, 5, 6, 7, 12, 13, 14, 17, 18, 19, 20, 24 | 1, 2, 3, 4 |
| The existing tests still pass. | 24 | 4; final whole-suite verification |

## Phase 1: Config, lint and report foundations
<!-- phase: 1 -->
<!-- targets: requirements.txt, vdlc/__init__.py, vdlc/config.py, vdlc/lint.py, vdlc/report.py, tests/test_config.py, tests/test_lint.py, tests/test_report.py -->
<!-- frozen: films/**, cards/**, docs/**, .github/workflows/sdlc-phase.yml, .github/workflows/sdlc.yml -->

**Goal:** The new package imports cleanly, reads the documented environment defaults, raises on blocked prompt terms case-insensitively, and emits/appends Markdown without touching the vault.

**Changes:**
- `requirements.txt`: add exactly `PyYAML>=6.0.5`; no other dependency is needed in this phase.
- `vdlc/__init__.py`: create an empty package marker file.
- `vdlc/config.py`: import `os` and `dataclasses.dataclass`; define:
  - `@dataclass(frozen=True) class Config` with fields `text_model: str`, `vision_model: str`, `image_model: str`, `ollama_host: str`, `ollama_api_key: str | None`, `gemini_api_key: str | None`.
  - `def load_config() -> Config` that reads `os.environ.get("VDLC_TEXT_MODEL", "deepseek-v4.1-flash:cloud")`, `os.environ.get("VDLC_VISION_MODEL", "qwen3-vl:235b-cloud")`, `os.environ.get("VDLC_IMAGE_MODEL", "gemini-nano-banana-2.1")`, `os.environ.get("OLLAMA_HOST", "https://ollama.com")`, `os.environ.get("OLLAMA_API_KEY")`, and `os.environ.get("GEMINI_API_KEY")`.
- `vdlc/lint.py`: import `Path` from `pathlib`; define:
  - `class BlockedTerm(Exception)` with `term: str`; `__init__(self, term: str)` stores `self.term = term` and calls `super().__init__(f"blocked term: {term}")`.
  - `def blocklist(root: str | Path) -> list[str]`: read `Path(root) / "cards/rules/ip-blocklist.md"`; return `[]` if the file is absent; for each line whose stripped form starts with `"- "`, take the text after the bullet, split on `","`, strip each piece, drop empty pieces, and append them in file order.
  - `def lint_prompt(text: str, terms: list[str]) -> None`: compare `term.lower()` against `text.lower()` for each non-empty term; raise `BlockedTerm(term)` on the first hit; return `None` on a clean prompt.
- `vdlc/report.py`: import `os`, `dataclasses.dataclass`, `pathlib.Path`; define:
  - `@dataclass(frozen=True) class ReportRow` with `status: str`, `item: str`, `note: str`.
  - `class Report` with `def __init__(self, title: str) -> None`, public `title: str`, public `rows: list[ReportRow]`, `def add(self, status: str, item: str, note: str) -> None`, `def markdown(self) -> str`, `def emit(self) -> None`.
  - `markdown()` returns `# {title}\n\n| Status | Item | Note |\n| :-- | :-- | :-- |\n` plus one `| {status} | {item} | {note} |` line per row, with literal `|` replaced by `\|` and newlines replaced by spaces; end with one newline.
  - `emit()` writes `markdown()` to stdout exactly once with `print(md, end="")`, then if `os.environ.get("GITHUB_STEP_SUMMARY")` is truthy opens that path with mode `"a"`, encoding `"utf-8"`, and writes the same Markdown.

**Definition of done:**
- [ ] `tests/test_config.py`, test `test_config_defaults`: uses `monkeypatch.delenv` for `VDLC_TEXT_MODEL`, `VDLC_VISION_MODEL`, `VDLC_IMAGE_MODEL`, `OLLAMA_HOST`, `OLLAMA_API_KEY`, and `GEMINI_API_KEY`; calls `load_config()`; asserts defaults are `deepseek-v4.1-flash:cloud`, `qwen3-vl:235b-cloud`, `gemini-nano-banana-2.1`, `https://ollama.com`, and `None` for both keys. Proves spec 21.
- [ ] `tests/test_config.py`, test `test_config_reads_environment`: uses `monkeypatch.setenv` to set every variable; asserts `load_config()` returns those exact values, including `OLLAMA_API_KEY` and `GEMINI_API_KEY`. Proves spec 21 and env plumbing used by spec 22.
- [ ] `tests/test_lint.py`, test `test_blocklist_parses_comma_separated_terms`: creates `tmp_path / "cards/rules/ip-blocklist.md"` with `- Alpha, Beta`; asserts `blocklist(tmp_path) == ["Alpha", "Beta"]`. Uses `tmp_path` only; no teardown. Proves spec 8.
- [ ] `tests/test_lint.py`, test `test_blocklist_empty`: writes a blocklist file with no `- ` bullet terms; asserts `blocklist(tmp_path) == []`. Proves spec 9.
- [ ] `tests/test_lint.py`, test `test_lint_prompt_case_insensitive_raises`: calls `lint_prompt("a BEN STILLER b", ["Ben Stiller"])` inside `pytest.raises(BlockedTerm)`; asserts `exc.value.term == "Ben Stiller"` and `"Ben Stiller" in str(exc.value)`. Proves spec 10.
- [ ] `tests/test_lint.py`, test `test_lint_prompt_allows_clean`: asserts `lint_prompt("clean prompt", ["Ben Stiller"]) is None`. Proves spec 11.
- [ ] `tests/test_report.py`, test `test_report_markdown_and_emit_appends`: uses `tmp_path`, `capsys`, and `monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))`; pre-writes `"prefix\n"` to the summary; builds `Report("T")`, adds `("fail", "item", "note")`, captures `md = report.markdown()`, calls `report.emit()`, asserts stdout equals `md`, and asserts the summary file is exactly `"prefix\n" + md`. `monkeypatch` and `capsys` clean up automatically. Proves spec 15.
- [ ] `tests/test_report.py`, test `test_report_emit_without_summary`: uses `monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)` and `capsys`; calls `report.emit()`; asserts no exception and stdout equals `report.markdown()`. Proves spec 16.

**Verify:**
```bash
python -m pytest tests/test_config.py tests/test_lint.py tests/test_report.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Vault loader and shared fixture
<!-- phase: 2 -->
<!-- targets: vdlc/vault.py, tests/conftest.py, tests/test_vault.py -->
<!-- frozen: requirements.txt, vdlc/__init__.py, vdlc/config.py, vdlc/lint.py, vdlc/report.py, tests/test_config.py, tests/test_lint.py, tests/test_report.py, films/**, cards/**, docs/** -->

**Goal:** `load_film()` returns sorted scenes, id-keyed cards, a parsed or `None` canvas, and the `vault` fixture gives later tests isolated copies of film 001 and `cards/`.

**Changes:**
- `vdlc/vault.py`: import `json`, `re`, `dataclasses.dataclass`, `pathlib.Path`, and `yaml`; define:
  - `@dataclass class Scene` with fields `type: str`, `film: str`, `scene: str`, `title: str`, `layer: str`, `order: int`, `character: str`, `prop: str`, `style: str`, `sketch: str`, `status: str`, `action: str`, `dialogue: str`, `ad_slots: str`, `prompt_text: str`, `body: str`, `path: Path`.
  - `@dataclass class Card` with fields `type: str`, `id: str`, `face_refs: list[str]`, `refs: list[str]`, `aspect: str`, `negative_terms: list[str]`, `prompt_text: str`, `sections: dict[str, str]`, `path: Path`.
  - `@dataclass class Film` with fields `path: Path`, `root: Path`, `scenes: list[Scene]`, `cards: dict[str, Card]`, `canvas: dict | None`; method `def resolve_link(self, link: str) -> Card` extracting the id from `[[id]]` or `[[id|alias]]`, returning `self.cards[card_id]`, and raising `KeyError(f"card not found: {card_id}")` if absent.
  - `def resolve_link(film: Film, link: str) -> Card` as a thin module-level wrapper around `film.resolve_link(link)`.
  - `def load_film(path: str | Path) -> Film`: set `film_dir = Path(path)`, `root = film_dir.parents[1]`; read `film_dir / "scenes" / "*.md"` with `sorted(...)`; read all `root / "cards" / "**/*.md"` recursively; parse `film_dir / "story.canvas"` with `json.loads` if it exists, otherwise set `canvas = None`; sort scenes ascending by `order`; return `Film`.
  - Private helpers: `_read_front_matter(path: Path) -> tuple[dict, str]` using `yaml.safe_load` between the first two `---` lines; `_sections(body: str) -> dict[str, str]` splitting on lines beginning `"## "` and storing stripped headings as keys; `_first_quote(section: str) -> str` returning the first stripped line beginning `"> "` with the `"> "` removed; `_prop_prompt(body: str) -> str` returning `"\n".join` of non-separator `| ... |` rows excluding the `Form` header, with non-empty cells joined by `" | "`; `_negative_terms(section: str) -> list[str]` collecting stripped `"- "` bullet text.
  - `load_film` sets scene `action` from section `"Action"`, `dialogue` from `"Dialogue"`, `ad_slots` from `"Ad slot"` falling back to `"Ad slots"`, `prompt_text` as the non-empty `action`, `dialogue`, `ad_slots` joined by `"\n\n"`, and `body` as the raw body after front matter. It sets card `prompt_text` from `_first_quote` for `type == "character"` under heading `"Prompt text (compiled into every shot)"`, from `_first_quote` for `type == "style"` under heading `"Style tokens (compiled into every shot)"`, and from `_prop_prompt(body)` for `type == "prop"`; all other card types get `""`. It sets `negative_terms` from `_negative_terms(sections.get("Negative terms", ""))`.
- `tests/conftest.py`: import `pytest`, `shutil`, `pathlib.Path`; define `@pytest.fixture def vault(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path` that computes `repo = Path(__file__).resolve().parents[1]`, creates `tmp_path / "films"`, copies `repo / "films/001-walter-dad"` to `tmp_path / "films/001-walter-dad"` with `shutil.copytree`, copies `repo / "cards"` to `tmp_path / "cards"` with `shutil.copytree`, calls `monkeypatch.chdir(tmp_path)`, and returns `tmp_path`. Pytest removes `tmp_path`; no background process or server exists.
- `tests/test_vault.py`: import `json`, `pytest`, `Path`, `load_film`, and `resolve_link`.

**Definition of done:**
- [ ] `tests/conftest.py`, fixture `vault`: the fixture copies only `films/001-walter-dad` and `cards/` into a fresh `tmp_path`, changes cwd there, and returns the temporary repository root. Proves the no-network, no-secret fixture requirement.
- [ ] `tests/test_vault.py`, test `test_load_film_sorts_scenes_and_indexes_cards`: loads `vault / "films/001-walter-dad"`; asserts `[s.order for s in film.scenes] == sorted(s.order for s in film.scenes)`, `film.cards["dad-v2"].type == "character"`, and `isinstance(film.canvas, dict)` with `"nodes" in film.canvas`. Proves spec 2.
- [ ] `tests/test_vault.py`, test `test_load_film_canvas_absent_is_none`: unlinks `film_path / "story.canvas"` inside the isolated fixture; calls `load_film(film_path)`; asserts `film.canvas is None`. Proves spec 3.
- [ ] `tests/test_vault.py`, test `test_scene_body_sections`: writes `vault / "films/001-walter-dad/scenes/zz-test.md"` with order `99`, empty character/prop/style, sketch `"../sketches/s1-dinner.jpg"`, and sections `## Action`, `## Dialogue`, `## Ad slots`; loads the film; finds the scene with `scene == "ZZ"`; asserts `action`, `dialogue`, and `ad_slots` contain the known text. Proves Scene body-section parsing.
- [ ] `tests/test_vault.py`, test `test_character_prompt_text_from_first_quote`: writes `vault / "cards/characters/test-char.md"` with `type: character`, `id: test-char`, `face_refs: []`, and `## Prompt text (compiled into every shot)` followed by `> A test character`; loads the film; asserts `film.cards["test-char"].prompt_text == "A test character"`. Proves Card character prompt parsing.
- [ ] `tests/test_vault.py`, test `test_style_prompt_text_from_first_quote`: writes `vault / "cards/styles/test-style.md"` with `type: style`, `id: test-style`, `aspect: "9:16"`, and `## Style tokens (compiled into every shot)` followed by `> Ink test style`; asserts `film.cards["test-style"].prompt_text == "Ink test style"`. Proves Card style prompt parsing.
- [ ] `tests/test_vault.py`, test `test_prop_prompt_text_from_form_table`: writes `vault / "cards/props/test-prop.md"` with `type: prop`, `id: test-prop`, `refs: []`, and a `| Form | Where | Description |` table with one data row `| boxy | desk | test |`; asserts `film.cards["test-prop"].prompt_text == "boxy | desk | test"`. Proves Card prop prompt parsing.
- [ ] `tests/test_vault.py`, test `test_resolve_link_returns_card_and_missing_raises`: loads film 001; asserts `film.resolve_link("[[dad-v2]]").id == "dad-v2"` and `resolve_link(film, "[[dad-v2]]").id == "dad-v2"`; asserts `pytest.raises(KeyError)` around `film.resolve_link("[[missing]]")`. Proves wiki-link resolution.

**Verify:**
```bash
python -m pytest tests/test_vault.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: `check` subcommand and failure/warning report
<!-- phase: 3 -->
<!-- targets: vdlc/__main__.py, tests/test_main.py -->
<!-- frozen: requirements.txt, vdlc/__init__.py, vdlc/config.py, vdlc/lint.py, vdlc/report.py, vdlc/vault.py, tests/conftest.py, tests/test_config.py, tests/test_lint.py, tests/test_report.py, tests/test_vault.py, films/**, cards/**, docs/** -->

**Goal:** `python -m vdlc check films/<film>` reports clean films, all four failure classes, guess warnings, summary-file appending, and the argparse missing-path exit code.

**Changes:**
- `vdlc/__main__.py`: import `argparse`, `re`, `pathlib.Path`, `vdlc.vault.load_film`, `vdlc.lint.blocklist`, `vdlc.lint.lint_prompt`, `vdlc.lint.BlockedTerm`, and `vdlc.report.Report`; define:
  - `def _wiki_id(link: str) -> str` using `re.search(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]", link)` and returning the stripped id, or the stripped original link when no wiki markup matches.
  - `def check_film(film_path: str | Path, root: str | Path | None = None) -> tuple[Report, bool]`: use `Path.cwd()` when `root is None`; load the film; create `Report(f"VDLC check: {film_path}")`; add one info row `report.add("ok", "film", f"{len(film.scenes)} scenes, {len(film.cards)} cards, canvas {'present' if film.canvas is not None else 'absent'}")`.
  - For each scene and each of `character`, `prop`, `style`: if the field is non-empty, extract `_wiki_id`, and if that id is absent from `film.cards`, add exactly `report.add("fail", f"scene {scene.scene} {field}", f"missing card {link}")`.
  - For each scene with non-empty `sketch`: resolve `scene.path.parent / scene.sketch`; if it does not exist, add `report.add("fail", f"scene {scene.scene} sketch", scene.sketch)`.
  - If `film.canvas is not None`, iterate `film.canvas.get("nodes", [])`; for each node with `node.get("type") == "file"` and non-empty `file`, check `Path(root) / file`; if absent, add `report.add("fail", f"canvas node {node.get('id', file)}", f"missing file {file}")`. Do not add any row for an absent canvas.
  - Load `terms = blocklist(root)` once; for each card in `film.cards.values()`, call `lint_prompt(card.prompt_text, terms)`; catch `BlockedTerm as exc` and add `report.add("fail", f"card {card.id}", f"blocked term {exc.term}")`.
  - For each scene, count `scene.body.count("[guess:")`; if greater than zero add `report.add("warn", f"scene {scene.scene}", f"{count} guess markers")`; warnings never set failure.
  - Return `(report, not any(row.status == "fail" for row in report.rows))`.
  - `def build_parser() -> argparse.ArgumentParser`: parser prog `"vdlc"`, subcommand `check`, positional `film`; no other subcommands are wired.
  - `def main(argv: list[str] | None = None) -> int`: parse args; for `check`, call `check_film(args.film)`, call `report.emit()`, return `0` when clean else `1`. A missing film argument must be left to argparse so it exits with code `2`.
  - End with `if __name__ == "__main__": raise SystemExit(main())`.
- `tests/test_main.py`: import `json`, `re`, `pytest`, and `main` from `vdlc.__main__`; every test uses the `vault` fixture so cwd is the temporary repository root.

**Definition of done:**
- [ ] `tests/test_main.py`, test `test_check_clean_film_001_exits_zero_and_emits_markdown`: calls `main(["check", "films/001-walter-dad"])`; captures stdout with `capsys`; asserts return code `0`, stdout starts with `# VDLC check:`, and stdout does not contain `"| fail |"`. Proves spec 1, 7, and clean film 001.
- [ ] `tests/test_main.py`, test `test_check_appends_same_markdown_to_summary`: sets `GITHUB_STEP_SUMMARY` to `vault / "summary.md"` with `monkeypatch.setenv`; runs `main([...])`; asserts summary file text equals captured stdout exactly. Proves spec 15.
- [ ] `tests/test_main.py`, test `test_missing_card_link_fails`: reads `vault / "films/001-walter-dad/scenes/s1-dinner.md"`, replaces the first `"[[dad-v2]]"` with `"[[missing-card]]"`, asserts the text changed, runs `main`; asserts return code `1`, stdout contains `"| fail |"`, `"missing-card"`, and the `"character"` field name. Proves spec 4.
- [ ] `tests/test_main.py`, test `test_missing_sketch_file_fails`: rewrites the first line matching `^sketch:` in `s1-dinner.md` to `sketch: "../sketches/missing.jpg"` with `re.sub(..., flags=re.MULTILINE)`, asserts the text changed, runs `main`; asserts return code `1`, stdout contains `"| fail |"` and `"missing.jpg"`. Proves spec 5.
- [ ] `tests/test_main.py`, test `test_missing_canvas_file_fails`: loads `story.canvas` with `json.loads`, changes the first `type == "file"` node's `file` to `"films/001-walter-dad/sketches/missing.jpg"`, writes it back, runs `main`; asserts return code `1`, stdout contains `"| fail |"`, `"missing.jpg"`, and that node's `id`. Proves spec 6.
- [ ] `tests/test_main.py`, test `test_blocked_term_in_any_card_prompt_fails`: writes `vault / "cards/characters/bad-card.md"` with `type: character`, `id: bad-card`, `face_refs: []`, and prompt text `> Ben Stiller`; runs `main`; asserts return code `1`, stdout contains `"| fail |"`, `"bad-card"`, and `"Ben Stiller"`. Proves spec 12.
- [ ] `tests/test_main.py`, test `test_guess_marker_warns_without_failing`: writes `vault / "films/001-walter-dad/scenes/zz-guess.md"` with valid empty links, sketch `"../sketches/s1-dinner.jpg"`, order `99`, scene `"ZZ"`, and body containing one `[guess: test]`; runs `main`; asserts return code `0`, stdout contains `"| warn |"`, `"ZZ"`, and `"1 guess markers"`. Proves spec 13 and that warnings do not fail.
- [ ] `tests/test_main.py`, test `test_no_guess_marker_adds_no_warning_row`: writes `vault / "films/001-walter-dad/scenes/zz-no-guess.md"` with valid empty links, sketch `"../sketches/s1-dinner.jpg"`, order `99`, scene `"ZZ"`, and no `[guess:` text; runs `main`; asserts return code `0` and stdout does not contain `"ZZ"`. Proves spec 14.
- [ ] `tests/test_main.py`, test `test_check_without_canvas_does_not_fail_for_absent_canvas`: unlinks `story.canvas`; runs `main`; asserts return code `0` and stdout does not contain `"| fail |"`. Proves spec 3.
- [ ] `tests/test_main.py`, test `test_check_missing_film_argument_exits_2`: runs `main(["check"])` inside `pytest.raises(SystemExit)`; asserts `exc.value.code == 2`. Proves spec 23.

**Verify:**
```bash
python -m pytest tests/test_main.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Ollama client and final feature gate
<!-- phase: 4 -->
<!-- targets: vdlc/ollama.py, tests/test_ollama.py -->
<!-- frozen: requirements.txt, vdlc/__init__.py, vdlc/config.py, vdlc/lint.py, vdlc/report.py, vdlc/vault.py, vdlc/__main__.py, tests/conftest.py, tests/test_config.py, tests/test_lint.py, tests/test_report.py, tests/test_vault.py, tests/test_main.py, films/**, cards/**, docs/** -->

**Goal:** `chat()` sends the specified Ollama request, parses JSON, retries exactly once, and is provable entirely through an injected fake `post_json`.

**Changes:**
- `vdlc/ollama.py`: import `json`, `urllib.request`, `typing.Any`, `typing.Callable`, `typing.Iterable`, and `vdlc.config.load_config`; define:
  - `def post_json(url: str, headers: dict[str, str], body: dict) -> dict`: default real transport using `urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json", **headers}, method="POST")` and `urllib.request.urlopen(req, timeout=60)`; return `json.loads(response.read().decode("utf-8"))`. Tests never call this default.
  - `def chat(prompt: str, model: str, images: Iterable[str] = (), as_json: bool = True, post_json: Callable[[str, dict[str, str], dict], dict] = post_json) -> Any`.
  - Inside `chat`, call `load_config()`; build `headers = {"Authorization": f"Bearer {cfg.ollama_api_key or ''}"}` and `body = {"model": model, "messages": [{"role": "user", "content": prompt, "images": list(images)}], "stream": False}`; when `as_json` is true add `body["format"] = "json"`.
  - Post exactly to `f"{cfg.ollama_host.rstrip('/')}/api/chat"`.
  - When `as_json` is false return `response["message"]["content"]` unchanged.
  - When `as_json` is true, parse `response["message"]["content"]` with `json.loads`; on `json.JSONDecodeError`, repeat the same `post_json(url, headers, body)` call exactly once and return `json.loads(second_response["message"]["content"])`. A second invalid reply must raise the `json.JSONDecodeError` after exactly two calls.
- `tests/test_ollama.py`: import `json`, `pytest`, `chat`, and `post_json` only as needed; every test uses a local fake callable and `monkeypatch.setenv`; no network.

**Definition of done:**
- [ ] `tests/test_ollama.py`, test `test_chat_parses_json_and_sends_expected_request`: sets `OLLAMA_HOST="https://example.test"` and `OLLAMA_API_KEY="secret"`; defines a fake `post_json(url, headers, body)` that appends `(url, headers, body)` to `calls` and returns `{"message": {"content": "{\"ok\": true}"}}`; calls `chat("hello", model="m1", images=("aW1n",), as_json=True, post_json=fake)`; asserts result `{"ok": True}`, exactly one call, URL `https://example.test/api/chat`, `headers["Authorization"] == "Bearer secret"`, `body["model"] == "m1"`, `body["messages"][0]["content"] == "hello"`, `body["messages"][0]["images"] == ["aW1n"]`, `body["stream"] is False`, and `body["format"] == "json"`. Proves spec 17, 18, and 22.
- [ ] `tests/test_ollama.py`, test `test_chat_retries_once_on_invalid_json`: fake returns `{"message": {"content": "not json"}}` on call one and `{"message": {"content": "{\"ok\": 2}"}}` on call two; calls `chat("hello", model="m1", post_json=fake)`; asserts result `{"ok": 2}`, exactly two calls, and `calls[0] == calls[1]`. Proves spec 19.
- [ ] `tests/test_ollama.py`, test `test_chat_raises_after_two_invalid_json_replies`: fake always returns `{"message": {"content": "not json"}}`; uses `pytest.raises(json.JSONDecodeError)` around `chat("hello", model="m1", post_json=fake)`; asserts exactly two calls were made. Proves spec 20.
- [ ] Final feature gate, run by the pipeline final verification rather than this phase's PR Verify block: `python -m pytest -q` from the repository root exits 0, collects tests, and proves the previous tests still pass. Proves Done when 6 and spec 24.

**Verify:**
```bash
python -m pytest tests/test_ollama.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Front-matter parsing may split on the wrong `---` line or mishandle quoted wiki links; `tests/test_vault.py` catches this through real and synthetic cards/scenes.
- Prop prompt extraction may include the table header or separator row; `tests/test_vault.py::test_prop_prompt_text_from_form_table` catches it with a known table.
- `check` may resolve scene sketches or canvas files against the wrong root; `tests/test_main.py` uses the `vault` fixture and explicit missing-card, missing-sketch, and missing-canvas tests.
- `Report.emit()` may overwrite instead of append, or may print a different string than it writes; `tests/test_report.py` and `tests/test_main.py` assert byte-for-byte stdout/summary equality.
- The Ollama retry may run zero, one, or more than one extra time; `tests/test_ollama.py` asserts exactly two calls and identical request arguments.
- Adding `vdlc/__main__.py` could accidentally make `python -m vdlc` import heavy modules or execute on import; the module is guarded by `if __name__ == "__main__"` and tests call `main(argv)` directly.
- Existing tests could be affected by added package files or cwd changes; the final `python -m pytest -q` gate catches this, and all fixture cwd changes are scoped to `tmp_path`.

## Open questions
- The spec names `resolve_link("[[dad-v2]]") -> Card` but does not say whether it is a module function or a `Film` method. Assumption: implement `Film.resolve_link(link)` as the primary API and a thin `resolve_link(film, link)` module wrapper so the loader can be used either way.
- The spec does not name a config accessor. Assumption: implement `load_config() -> Config`; tests call that function after changing environment variables.
- The spec does not name dataclass attributes for body sections, compiled prompt text, or status spellings. Assumption: Scene exposes `action`, `dialogue`, `ad_slots`, `prompt_text`, `body`, and `path`; Card exposes `sections`, `negative_terms`, `prompt_text`, and `path`; report status strings are `"ok"`, `"warn"`, and `"fail"`.
- `check` needs a repository root for shared cards and canvas files. Assumption: `main()` passes `Path.cwd()`; tests use the `vault` fixture to chdir into a temporary repository root.
- Behaviour when `cards/rules/ip-blocklist.md` is missing is unspecified. Assumption: `blocklist(root)` returns `[]` and adds no new failure mode.
- `as_json=False` is unspecified beyond being part of the signature. Assumption: it returns the raw reply text and omits `format: json`; tests cover only `as_json=True`.
- The spec says warnings never change the exit code. Assumption preserved: only rows with status `"fail"` cause exit 1.
- The spec says `chat` retries once on invalid JSON. Assumption preserved: exactly one extra attempt with the same prompt/body, then a second invalid reply raises `json.JSONDecodeError`.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/001-vdlc-book-piece-1-vault-loader/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/001-vdlc-book-piece-1-vault-loader`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

