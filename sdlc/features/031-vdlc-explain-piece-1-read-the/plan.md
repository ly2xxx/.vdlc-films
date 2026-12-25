<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#piece-1@61ddc88 -->
## Approach
Add a new standard-library-only package `vdlc_explain/` beside the existing code, with `scan.py` growing from `files()` to `mask()`/`read()` to `outline()` to the `scan()`/CLI layer, and `tests/explain/` proving each layer against temporary Git repositories. No existing file, workflow, template, requirement, test, or show is changed; `vdlc_explain` imports `vdlc.report.Report` and never the reverse.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `vdlc_explain/scan.py` provides `files(root)`, `mask(text)`, `outline(root, focus)` and `read(root, paths)`, and the command `scan` runs as one step returning `tuple[Report, bool]` with exit codes 0, 1 and 2. | 29–35 | 4 |
| `files(root)` takes its names only from `git ls-files` and leaves out binaries, lock files, generated and vendored folders, files over 200,000 characters, secret-like files (`.env*`, `*.pem`, `*.key`, `id_*`, `credentials*`) and the folder `docs/explain/`. | 1–9 | 1 |
| `mask(text)` replaces what looks like a key, token or password value with `[hidden]`. | 10–12 | 2, 3 |
| `outline(root, focus)` stays within 60,000 characters — README at most 12,000 — covering folder file counts, manifests, workflow and job names, and each file's path, first comment and top-level names, with files near an entry point or named in the README first and whatever is cut counted; `read(root, paths)` delivers at most 12 files with line numbers within 60,000 characters and refuses a path that is not in `files()` or is a link out of the repository. | 13–28 | 2, 3, 4 |
| `tests/explain/` covers small invented repositories (web app, library, workflows only, documents only, empty), a planted key, a link that leads outside, and a file name with odd characters, all with no network, keys, voice model or browser. | 37 | 1–4 |
| The existing tests still pass. | 36 | 4 / final verification |

## Phase 1: Eligible tracked files

<!-- phase: 1 -->
<!-- targets: vdlc_explain/__init__.py, vdlc_explain/scan.py, tests/explain/__init__.py, tests/explain/conftest.py, tests/explain/test_files.py -->
<!-- frozen: vdlc/**, vdlc_cartoon/**, tests/test_*.py, tests/cartoon/**, .github/workflows/**, templates/**, requirements.txt, requirements-cartoon.txt, README.md, docs/** -->

**Goal:** `files(root)` returns only eligible tracked paths, preserving Git’s exact path spelling and returning `[]` for an empty repository.

**Changes:**
- `vdlc_explain/__init__.py`: add a package docstring only: `"""Bounded explain steps for a repository."""`.
- `vdlc_explain/scan.py`: create the module with `from __future__ import annotations`, `import fnmatch`, `import subprocess`, `from pathlib import Path`, and these constants:
  ```python
  MAX_FILE_CHARS = 200_000
  BINARY_SNIFF_BYTES = 8_000
  GENERATED_FOLDERS = (
      "node_modules", "vendor", "dist", "build", ".venv", "venv",
      "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
      "target", "out", ".next", "coverage",
  )
  LOCK_FILES = frozenset({
      "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "poetry.lock",
      "uv.lock", "Pipfile.lock", "Cargo.lock", "Gemfile.lock",
      "composer.lock", "bun.lockb",
  })
  SECRET_PATTERNS = (".env*", "*.pem", "*.key", "id_*", "credentials*")
  ```
- `vdlc_explain/scan.py`: add `_git_ls_files(root: Path) -> list[str]`. Run `subprocess.run(["git", "-C", str(root), "ls-files", "-z"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)`. On `OSError` or non-zero exit, raise `ValueError` with the stderr text or `"git ls-files failed"`. Decode stdout with `bytes.decode("utf-8", "surrogateescape")`, split on `"\0"`, and drop empty entries. This preserves spaces, Unicode, and shell characters.
- `vdlc_explain/scan.py`: add `_is_secret_name(path: str) -> bool`: match `Path(path).name` with `fnmatch.fnmatchcase` against every pattern in `SECRET_PATTERNS`.
- `vdlc_explain/scan.py`: add `_has_generated_folder(path: str) -> bool`: return true when any parent directory component before the file name is in `GENERATED_FOLDERS`.
- `vdlc_explain/scan.py`: add `_is_binary(path: Path) -> bool`: open in `"rb"`, read `BINARY_SNIFF_BYTES`, and return `b"\x00" in data`. Do not follow symlinks for this sniff; a symlink is treated as non-binary.
- `vdlc_explain/scan.py`: add public `files(root: str | Path) -> list[str]`. Call `_git_ls_files(Path(root))`. For each relative path, drop it when:
  - `Path(rel).parts[:2] == ("docs", "explain")`;
  - `_is_secret_name(rel)` is true;
  - `_has_generated_folder(rel)` is true;
  - `Path(rel).name in LOCK_FILES`;
  - the path is not a symlink and `not (root_path / rel).is_file()`;
  - the path is not a symlink and `_is_binary(root_path / rel)` is true;
  - the path is not a symlink and `len((root_path / rel).read_text(encoding="utf-8", errors="replace")) > MAX_FILE_CHARS`.
  Append symlinks without reading their targets. On `OSError` while reading a non-symlink, drop that path. Return the remaining list in `git ls-files` order.
- `tests/explain/__init__.py`: empty file.
- `tests/explain/conftest.py`: add reusable helpers `git(root: Path, *args: str) -> None` and `make_repo(root: Path, files: dict[str, str | bytes]) -> Path`. `make_repo` creates `root`, runs `git -C root init -q`, writes each file with parent directories, writes `bytes` with `write_bytes`, writes text with `write_text(..., encoding="utf-8")`, then runs `git -C root add -A`.
- `tests/explain/test_files.py`: add the tests listed below.

**Definition of done:**
- [ ] `tests/explain/test_files.py`, test `test_files_web_app_repo`: build a tracked web-app repo with `README.md`, `package.json`, `src/app.js`, `src/util.js`, `.env`, `node_modules/pkg/index.js`, `package-lock.json`; assert `set(files(root)) == {"README.md", "package.json", "src/app.js", "src/util.js"}`. Covers spec 1, 3, 4, 7.
- [ ] `tests/explain/test_files.py`, test `test_files_library_repo_filters_binary_lock_generated_oversize_secret_and_docs`: build a library repo with `pyproject.toml`, `lib/__init__.py`, `tests/test_lib.py`, `dist/lib.whl`, `big.txt` (200,001 `"x"` characters), `exact.txt` (exactly 200,000 `"x"` characters), `binary.bin` (bytes `b"abc\x00def"`), `key.pem`, `credentials.json`, `docs/explain/guide.md`; assert `exact.txt` and the ordinary library files are present and the filtered paths are absent. Covers spec 2, 3, 4, 5, 6, 7, 8.
- [ ] `tests/explain/test_files.py`, test `test_files_ignores_untracked_files`: create a tracked `app.py`, then write `untracked.py` without `git add`; assert `files(root) == ["app.py"]`. Covers spec 1.
- [ ] `tests/explain/test_files.py`, test `test_files_empty_repo_returns_empty_list`: run `git init -q` only; assert `files(root) == []`. Covers spec 9.
- [ ] `tests/explain/test_files.py`, test `test_files_preserves_odd_filename`: track `"a b/é#$.py"`; assert `files(root) == ["a b/é#$.py"]`. Covers spec 28’s path spelling half and spec 37.
- [ ] `tests/explain/test_files.py`, test `test_files_non_git_raises_value_error`: use `pytest.raises(ValueError)` around `files(tmp_path)` with no Git repository. Covers the `ValueError` contract.
- [ ] All tests use pytest’s `tmp_path`; no threads, servers, mocks, or background processes are left running. `make_repo` only starts short-lived `git` subprocesses that are waited on.

**Verify:**
```bash
python -m pytest tests/explain/test_files.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Masking and bounded reads

<!-- phase: 2 -->
<!-- targets: vdlc_explain/scan.py, tests/explain/test_mask_read.py -->
<!-- frozen: vdlc/**, vdlc_cartoon/**, tests/explain/test_files.py, tests/explain/conftest.py, tests/test_*.py, tests/cartoon/**, .github/workflows/**, templates/**, requirements.txt, requirements-cartoon.txt, README.md, docs/** -->

**Goal:** `mask(text)` hides assigned key/token/password values, and `read(root, paths)` returns masked, line-numbered text within 12 files and 60,000 characters while refusing ineligible or outside-leading paths.

**Changes:**
- `vdlc_explain/scan.py`: add `import re`, `from dataclasses import dataclass`, and:
  ```python
  _MASK_ASSIGNMENT = re.compile(
      r"(?P<head>(?<![A-Za-z0-9_])[\"']?[A-Za-z0-9_.-]*(?:KEY|TOKEN|PASSWORD)[A-Za-z0-9_.-]*[\"']?\s*[:=]\s*)"
      r"(?P<value>\"[^\"]*\"|'[^']*'|[^\s,;}\]]+)",
      re.IGNORECASE,
  )
  ```
- `vdlc_explain/scan.py`: add `def mask(text: str) -> str`. Use `_MASK_ASSIGNMENT.sub` with a replacement function. If the matched value is quoted with the same quote at both ends, return `head + quote + "[hidden]" + quote`; otherwise return `head + "[hidden]"`. This preserves the name, assignment punctuation, and quote punctuation while replacing only the value.
- `vdlc_explain/scan.py`: add `MAX_READ_FILES = 12`, `MAX_READ_CHARS = 60_000`, and:
  ```python
  @dataclass(frozen=True)
  class ReadResult:
      text: str
      read_paths: list[str]
      omitted_paths: int
      omitted_chars: int
  ```
- `vdlc_explain/scan.py`: add `_inside_root(root: Path, candidate: Path) -> bool`. Resolve both with `strict=True`; return true when the resolved candidate equals the resolved root or has the resolved root in `resolved.parents`; return false on `OSError`.
- `vdlc_explain/scan.py`: add `_read_result(root: str | Path, paths: list[str], eligible: list[str] | None = None) -> ReadResult`.
  - If `eligible is None`, call `files(root)`.
  - Build `eligible_set = set(eligible)`.
  - Validate every requested path, including paths beyond the first twelve: if `rel not in eligible_set`, raise `ValueError(f"path is not eligible: {rel}")`; if `(root_path / rel).is_symlink()` and not `_inside_root(root_path, root_path / rel)`, raise `ValueError(f"path leads outside the repository: {rel}")`; if not `(root_path / rel).is_file()`, raise `ValueError(f"path is not a file: {rel}")`.
  - Select `selected = paths[:MAX_READ_FILES]` and set `omitted_paths = max(0, len(paths) - len(selected))`.
  - Read each selected file with `read_text(encoding="utf-8", errors="replace")`, then apply `mask()` once.
  - Build output by iterating `raw.splitlines(keepends=True)` with one-based `line_number`. Render `f"{line_number}: {content}"` where `content = original.rstrip("\r\n")`. Insert a single `"\n"` separator before every rendered line after the first. Stop before a line if appending it would make the output longer than `MAX_READ_CHARS`; never split a line. Set `omitted_chars = sum(len(raw) for raw in selected_raw_texts) - included_raw_text_characters`, where `included_raw_text_characters` counts the original line strings, including their original line endings, for lines actually emitted. If no truncation happened, `omitted_chars == 0`.
  - Return `ReadResult(text="\n".join(rendered_lines), read_paths=selected, omitted_paths=omitted_paths, omitted_chars=omitted_chars)`.
- `vdlc_explain/scan.py`: add public `def read(root: str | Path, paths: list[str]) -> str` returning `_read_result(root, paths).text`. It raises `ValueError` from `_read_result` and never returns partial content for a refused path.
- `tests/explain/test_mask_read.py`: add the tests listed below.

**Definition of done:**
- [ ] `tests/explain/test_mask_read.py`, test `test_mask_replaces_key_token_password_values`: input `API_KEY=secret\napi_token: "tok"\nPASSWORD = 'pw'\n`; assert `API_KEY=[hidden]`, `api_token: "[hidden]"`, `PASSWORD = '[hidden]'` appear and the original values do not. Covers spec 10.
- [ ] `tests/explain/test_mask_read.py`, test `test_mask_leaves_plain_text_unchanged`: input `hello\nKEY\n`; assert `mask(text) == text`. Covers spec 11.
- [ ] `tests/explain/test_mask_read.py`, test `test_read_numbers_lines_masks_planted_key_and_preserves_odd_filename`: track `"a b/é#$.py"` with `# API_KEY=secret\nfirst\nsecond\n`; assert `read(root, [path]) == "1: # API_KEY=[hidden]\n2: first\n3: second"` and the planted value is absent. Covers spec 12, 24, and 28’s read half.
- [ ] `tests/explain/test_mask_read.py`, test `test_read_refuses_untracked_path_and_outside_symlink`: track `ok.py`; create `untracked.py`; create an outside file next to `tmp_path`, track a symlink inside the repo pointing to it; assert `pytest.raises(ValueError)` for both `read(root, ["untracked.py"])` and `read(root, ["link.py"])`. Covers spec 27.
- [ ] `tests/explain/test_mask_read.py`, test `test_read_stops_at_twelve_files`: create 13 tracked one-line files; assert the number of `"1: "` occurrences in `read(root, paths)` is exactly 12. Covers spec 25’s public-read half.
- [ ] `tests/explain/test_mask_read.py`, test `test_read_stops_at_60000_characters_on_line_boundary`: create one tracked file with 1,000 lines of 100 characters; assert `len(result) <= 60_000`, every emitted line matches `^\d+: `, and the last emitted line is complete (does not end in a partial `[hidden]` or partial line content). Covers spec 26’s public-read half.
- [ ] All new tests use `tmp_path` and `make_repo`; no network, keys, browser, voice model, threads, or servers are used.

**Verify:**
```bash
python -m pytest tests/explain/test_mask_read.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Bounded outline

<!-- phase: 3 -->
<!-- targets: vdlc_explain/scan.py, tests/explain/test_outline.py -->
<!-- frozen: vdlc/**, vdlc_cartoon/**, tests/explain/test_files.py, tests/explain/test_mask_read.py, tests/explain/conftest.py, tests/test_*.py, tests/cartoon/**, .github/workflows/**, templates/**, requirements.txt, requirements-cartoon.txt, README.md, docs/** -->

**Goal:** `outline(root, focus)` returns a masked string no longer than 60,000 characters with a README excerpt no longer than 12,000 characters, folder counts, manifests, workflow job names, and ordered file entries.

**Changes:**
- `vdlc_explain/scan.py`: add constants:
  ```python
  MAX_OUTLINE_CHARS = 60_000
  MAX_README_CHARS = 12_000
  README_NAME = "README.md"
  MANIFESTS = frozenset({
      "package.json", "pyproject.toml", "setup.py", "setup.cfg",
      "requirements.txt", "Cargo.toml", "go.mod", "Gemfile",
      "composer.json", "pom.xml", "build.gradle", "Makefile",
  })
  ENTRY_POINTS = frozenset({
      "main.py", "app.py", "server.py", "manage.py", "wsgi.py", "asgi.py",
      "__main__.py", "index.js", "index.ts", "main.js", "main.ts",
  })
  ```
- `vdlc_explain/scan.py`: add:
  ```python
  @dataclass(frozen=True)
  class OutlineResult:
      text: str
      omitted_items: int
      readme_omitted_chars: int
  ```
- `vdlc_explain/scan.py`: add `_first_comment(text: str) -> str | None`: return the first non-empty line whose `lstrip()` starts with `#`, `//`, `/*`, `*`, `--`, or `<!--`, stripped and truncated to 200 characters; return `None` otherwise.
- `vdlc_explain/scan.py`: add `_top_names(text: str) -> list[str]`: scan the first 400 lines; recognise only column-zero definitions with these patterns, returning unique names in first-seen order, at most 20:
  - `^(?:async\s+)?def\s+([A-Za-z_]\w*)`
  - `^class\s+([A-Za-z_]\w*)`
  - `^(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)`
  - `^(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)`
  - `^(?:export\s+)?(?:interface|type|enum)\s+([A-Za-z_$][\w$]*)`
- `vdlc_explain/scan.py`: add `_mentioned(path: str, readme_text: str) -> bool`: true when the full path or `Path(path).name` appears in `readme_text`.
- `vdlc_explain/scan.py`: add `_sort_key(path: str, focus: str | None, readme_text: str, eligible: list[str]) -> tuple[int, int, int, str]`: `(0 if _mentioned else 1, 0 if same folder as any ENTRY_POINTS basename else 1, 0 if focus and focus.lower() in path.lower() else 1, path.lower())`. This puts README-mentioned files first, then entry-point-neighbour files, then focus matches, then path order.
- `vdlc_explain/scan.py`: add `_workflow_jobs(text: str) -> list[str]`: find the top-level line `jobs:` at column zero; scan following lines until the next column-zero non-comment key; collect keys at indentation exactly two that end with `:` and do not start with `#`; strip surrounding single or double quotes from the key; return in file order.
- `vdlc_explain/scan.py`: add `_folder_counts(eligible: list[str]) -> dict[str, int]`: for every file, count it under each parent directory prefix using `/` separators; include nested folders recursively; do not include the repository root as a folder.
- `vdlc_explain/scan.py`: add `_outline_result(root: str | Path, focus: str | None = None, eligible: list[str] | None = None) -> OutlineResult`.
  - If `eligible is None`, call `files(root)`.
  - Build a list of `(item_text, is_content_item)` pairs in this order:
    1. README item when `README_NAME in eligible`: header `## README.md\n` plus `mask(read_text(...))[: MAX_README_CHARS - len("## README.md\n")]`; `readme_omitted_chars = len(masked_readme) - len(excerpt)`. The whole README item is at most 12,000 characters.
    2. `## Folders` header, then one line per folder: `- {folder} ({count} files)`.
    3. `## Manifests` header, then one line per eligible manifest: `- {path}`.
    4. `## Workflows` header, then one block per eligible workflow under `.github/workflows/`: `- {path}` followed by `  jobs: {", ".join(jobs)}` or `  jobs: (none)`.
    5. `## Files` header, then one block per eligible file except `README_NAME`, sorted by `_sort_key`. Each block:
       ```text
       - {path}
         comment: {masked first comment}
         names: {", ".join(top names)}
       ```
       Omit the `comment:` line when no comment exists; omit the `names:` line when no names are recognised. Mask comments and names.
  - Add items to output while `used + (1 if output else 0) + len(item) <= MAX_OUTLINE_CHARS`. Stop before the first item that would exceed the limit; never split an item. Set `omitted_items` to the count of content items not emitted; headers are not counted. Join accepted items with `"\n"`.
  - Return `OutlineResult(text=output, omitted_items=omitted_items, readme_omitted_chars=readme_omitted_chars)`.
- `vdlc_explain/scan.py`: add public `def outline(root: str | Path, focus: str | None = None) -> str` returning `_outline_result(root, focus).text`.
- `tests/explain/test_outline.py`: add the tests listed below.

**Definition of done:**
- [ ] `tests/explain/test_outline.py`, test `test_outline_web_app_includes_readme_folders_manifests_workflows_and_entries`: create `README.md` mentioning `src/app.js`, `package.json`, `src/app.js` with first comment `// app` and top-level `function main()`, `src/util.js`, `.github/workflows/ci.yml` with `jobs:` and indented `build:` and `test:`; assert the outline is at most 60,000 chars, contains `README.md` excerpt text, `src/`, `package.json`, `.github/workflows/ci.yml`, `build`, `test`, `src/app.js`, `// app`, and `main`. Covers spec 13, 15, 16, 17, 18, 19.
- [ ] `tests/explain/test_outline.py`, test `test_outline_library_orders_readme_and_entry_point`: create `src/main.py`, `src/a.py`, `other/b.py`, and `README.md` mentioning `other/b.py`; assert `other/b.py` appears before `src/a.py`, and `src/a.py` appears before a non-entry-point file in another folder after removing README mention. Covers spec 20, 21.
- [ ] `tests/explain/test_outline.py`, test `test_outline_focus_orders_matching_paths`: create `alpha/one.py` and `beta/two.py` with no README mention and no entry point; assert `outline(root, "beta").index("beta/two.py") < outline(root, "beta").index("alpha/one.py")`. Covers spec 22.
- [ ] `tests/explain/test_outline.py`, test `test_outline_workflows_only`: create only `.github/workflows/ci.yml` with one job `build`; assert the string contains the workflow path and `build`, and does not fail for missing README or manifests. Covers spec 14, 18.
- [ ] `tests/explain/test_outline.py`, test `test_outline_documents_only`: create `README.md` and `docs/a.md`; assert the string contains both paths and no manifest/workflow requirement fails. Covers spec 14.
- [ ] `tests/explain/test_outline.py`, test `test_outline_empty_repo`: create an empty Git repository; assert `outline(root) == ""`. Covers spec 9 and 14 in outline form.
- [ ] `tests/explain/test_outline.py`, test `test_outline_respects_limits`: create `README.md` of 20,000 `"Z"` characters and 30 tracked files with large comments; assert `len(outline(root)) <= 60_000`, the README section is at most 12,000 characters, and the README `"Z"` count is at most 12,000. Covers spec 13 and 15.
- [ ] `tests/explain/test_outline.py`, test `test_outline_masks_planted_key_in_first_comment`: create `app.py` with first line `# API_KEY=secret` and `def main():`; assert `"[hidden]"` appears and `"secret"` does not. Covers spec 12’s outline half.
- [ ] All tests use `tmp_path` and `make_repo`; no network, keys, browser, voice model, threads, servers, or background processes are used.

**Verify:**
```bash
python -m pytest tests/explain/test_outline.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: `scan` step and command exit codes

<!-- phase: 4 -->
<!-- targets: vdlc_explain/scan.py, vdlc_explain/__main__.py, tests/explain/test_scan.py -->
<!-- frozen: vdlc/**, vdlc_cartoon/**, tests/explain/test_files.py, tests/explain/test_mask_read.py, tests/explain/test_outline.py, tests/explain/conftest.py, tests/test_*.py, tests/cartoon/**, .github/workflows/**, templates/**, requirements.txt, requirements-cartoon.txt, README.md, docs/** -->

**Goal:** `scan()` returns `(Report, bool)` with report entries proving file counts, outline limits, read limits, and the fixed generated-folder list, and `python -m vdlc_explain scan ...` exits 0, 1, or 2 for success, refusal, or setup/usage failure.

**Changes:**
- `vdlc_explain/scan.py`: add `from vdlc.report import Report` at module level.
- `vdlc_explain/scan.py`: add public `def scan(root: str | Path, focus: str | None = None, paths: list[str] | None = None) -> tuple[Report, bool]`.
  - Create `report = Report(f"VDLC explain scan: {root}")`.
  - Call `files(root)`. On `ValueError`, add `report.add("error", "setup", str(exc))` and return `(report, False)`.
  - Call `_outline_result(root, focus, eligible)`. Add:
    - `report.add("ok", "files", f"{len(eligible)} files")`
    - `report.add("ok", "outline", f"{len(outline_result.text)} characters, {outline_result.omitted_items} items omitted")`
    - `report.add("ok", "readme", f"{outline_result.readme_omitted_chars} characters omitted")`
    - `report.add("ok", "generated folders", ", ".join(GENERATED_FOLDERS))`
  - If `paths is not None`, call `_read_result(root, paths, eligible)`. On `ValueError`, add `report.add("error", "read", str(exc))` and return `(report, False)`. On success, add:
    `report.add("ok", "read", f"{len(read_result.read_paths)} files, {len(read_result.text)} characters, {read_result.omitted_paths} paths not read, {read_result.omitted_chars} characters omitted")`.
  - Return `(report, True)` when no refusal occurred.
- `vdlc_explain/__main__.py`: add:
  ```python
  from __future__ import annotations

  import argparse

  from vdlc_explain.scan import files, scan


  def main(argv: list[str] | None = None) -> int:
      parser = argparse.ArgumentParser(prog="python -m vdlc_explain")
      sub = parser.add_subparsers(dest="command")
      scan_parser = sub.add_parser("scan")
      scan_parser.add_argument("root")
      scan_parser.add_argument("--focus", default=None)
      scan_parser.add_argument("--read", action="append", default=None, dest="read_paths")
      try:
          args = parser.parse_args(argv)
      except SystemExit as exc:
          return int(exc.code) if isinstance(exc.code, int) else 2
      if args.command != "scan":
          return 2
      try:
          files(args.root)
      except ValueError:
          return 2
      _report, ok = scan(args.root, args.focus, args.read_paths)
      return 0 if ok else 1
  ```
  Do not call `report.emit()` in this phase because the facts do not show its signature; the command contract is the returned Report and exit code.
- `tests/explain/test_scan.py`: add the tests listed below. Define a local `FakeReport` with `__init__(self, title: str)`, `self.calls: list[tuple[str, str, str]] = []`, `add(self, level: str, name: str, detail: str) -> None`, and `emit(self) -> None: pass`. Use `monkeypatch.setattr("vdlc_explain.scan.Report", FakeReport)` when the test needs to inspect report entries.

**Definition of done:**
- [ ] `tests/explain/test_scan.py`, test `test_scan_success_returns_report_and_true`: create a tracked `README.md` and `app.py`; call `scan(root)`; assert `ok is True` and `isinstance(report, Report)`. Covers spec 29.
- [ ] `tests/explain/test_scan.py`, test `test_scan_report_lists_generated_folders_and_read_omissions`: monkeypatch `Report`; create 13 one-line tracked files; call `scan(root, paths=paths)`; assert one `report.calls` entry has name `"generated folders"` and its detail contains every name from `GENERATED_FOLDERS`, and the `"read"` entry contains `"1 paths not read"`. Covers spec 25 and 32.
- [ ] `tests/explain/test_scan.py`, test `test_scan_reports_readme_omitted_characters`: monkeypatch `Report`; create a 20,000-character `README.md`; call `scan(root)`; assert a call named `"readme"` contains `"characters omitted"` and does not contain `"0 characters omitted"`. Covers spec 13’s report half.
- [ ] `tests/explain/test_scan.py`, test `test_scan_refused_path_returns_false`: monkeypatch `Report`; create a tracked `ok.py`; call `scan(root, paths=["untracked.py"])`; assert `ok is False` and a `"read"` error call exists. Covers spec 30.
- [ ] `tests/explain/test_scan.py`, test `test_main_exit_codes`: create a valid repo; assert `main(["scan", str(root)]) == 0`; assert `main(["scan", str(root), "--read", "untracked.py"]) == 1`; assert `main(["scan", str(tmp_path / "missing")]) == 2`; assert `main(["scan", str(tmp_path / "not-git")]) == 2` after creating only a directory; assert `main(["scan"]) == 2` and `main([]) == 2`. Covers spec 29, 30, 31.
- [ ] `tests/explain/test_scan.py`, test `test_scan_does_not_import_or_run_repository_code`: create `evil.py` containing `raise RuntimeError("must not run")`; call `scan(root)`; assert it returns `(Report, True)`. Covers spec 33.
- [ ] `tests/explain/test_scan.py`, test `test_no_reverse_imports`: read every `*.py` under `ROOT / "vdlc"` and `ROOT / "vdlc_cartoon"` where `ROOT = Path(__file__).resolve().parents[2]`; assert `"vdlc_explain"` does not appear in any file text. Covers spec 34.
- [ ] `tests/explain/test_scan.py` and all earlier `tests/explain` tests use `tmp_path`/`make_repo`; no network, keys, browser, voice model, threads, servers, or background processes are used. `FakeReport` is local to the test and has no teardown.

**Verify:**
```bash
python -m pytest tests/explain/test_scan.py -v
python -m pytest -q
git diff --exit-code sdlc/031-vdlc-explain-piece-1-read-the/approved -- vdlc vdlc_cartoon .github/workflows templates requirements.txt requirements-cartoon.txt
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The fixed generated-folder and lock-file lists may exclude a real source folder named `build`, `vendor`, or `out`; Phase 1 tests pin the intended fixed-list behaviour, and the list is reported in Phase 4.
- The simple workflow job parser can miss unusual YAML such as quoted job keys, nested anchors, or `jobs` not at column zero; Phase 3’s concrete workflow fixture catches the supported shape.
- The mask regex intentionally treats any name containing `KEY`, `TOKEN`, or `PASSWORD` as sensitive, so `MONKEY` is masked; this follows spec 10 literally, and Phase 2 tests pin it.
- Truncation at a line boundary can return fewer characters than the limit when the next line is too large; Phase 2 and Phase 4 tests check the boundary and omission counts.
- `files()` includes tracked symlinks without reading their targets; `read()` refuses a symlink resolving outside `root`. Phase 2’s outside-link test catches a regression.
- The CLI deliberately does not call `Report.emit()` because its signature is not shown in the facts; this is listed under Open questions, and the exit code and returned Report still meet the spec.

## Open questions
- `Report.emit` is named in the facts but its signature is not shown. Assumption: the CLI does not need to print; `scan` returns the `Report` and `main` returns the exit code. If stdout is required, add a small follow-up that calls `emit()` with the signature confirmed from `vdlc/report.py`.
- The fixed generated/vendored, lock-file, manifest, and entry-point lists are not supplied by the design. Assumption: the exact constants in Phase 1 and Phase 3 are authoritative and are the lists the tests use.
- `outline` reads only the root `README.md` when it is in `files()`. Assumption: a README over 200,000 characters is excluded by the same rule as other files; if the README excerpt should ignore that size filter, the README branch must read it directly.
- `read`/`scan` validate every requested path, including paths beyond the first twelve. Assumption: a refused path anywhere in the request makes the command exit 1, even if that path would not have been read because of the 12-file cap.
- The exact outline section headers and entry formats are invented because the spec fixes only their content and limits. Assumption: the formats in Phase 3 are the contract, and tests assert them.
- Masking is applied to README excerpts, file comments, top-level names, workflow text-derived names, and read text. Assumption: all text leaving through `outline` and `read` is masked, while structural path strings are left as Git reports them.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/031-vdlc-explain-piece-1-read-the/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/031-vdlc-explain-piece-1-read-the`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

