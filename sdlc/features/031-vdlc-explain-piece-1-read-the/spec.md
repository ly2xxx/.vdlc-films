<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#piece-1@a0ac6bc -->
## Summary
Adds a new `vdlc_explain/scan.py` module and `scan` command that decide what a model may see of a repository: eligible tracked files, masked text, a bounded outline, and a bounded full read. Existing `vdlc/`, `vdlc_cartoon/`, workflows, templates, requirements and shows are unchanged, and imports go only from `vdlc_explain/` into them.

## Behaviour
1. Given a Git work tree containing tracked and untracked files, when `files(root)` is called, then every returned path comes from `git ls-files` and no untracked path is returned.
2. Given a tracked file whose first 8,000 bytes contain a NUL byte, when `files(root)` is called, then that path is absent.
3. Given a tracked lock file recognized by the fixed lock-file set, when `files(root)` is called, then that path is absent.
4. Given a tracked file under a folder in the fixed generated-or-vendored set, when `files(root)` is called, then that path is absent.
5. Given a tracked text file longer than 200,000 characters, when `files(root)` is called, then that path is absent.
6. Given a tracked text file of exactly 200,000 characters, when `files(root)` is called, then that path is present.
7. Given a tracked path matching `.env*`, `*.pem`, `*.key`, `id_*`, or `credentials*`, when `files(root)` is called, then that path is absent.
8. Given a tracked file under `docs/explain/`, when `files(root)` is called, then that path is absent.
9. Given a Git work tree with no eligible tracked files, when `files(root)` is called, then it returns an empty list.
10. Given text containing a non-empty value assigned to a name containing `KEY`, `TOKEN`, or `PASSWORD` case-insensitively, when `mask(text)` is called, then the value is replaced by `[hidden]` while the name and assignment punctuation remain.
11. Given text containing no such assignment, when `mask(text)` is called, then the returned text is identical.
12. Given an eligible file containing a planted key-like value, when that file’s text appears in `outline` or `read`, then the planted value is absent and `[hidden]` is present where the value was.
13. Given `README.md` exists, when `scan` produces the outline, then the README section is at most 12,000 characters and the Report counts any README characters omitted.
14. Given `README.md`, manifests, or workflow files are missing, when `outline(root, focus)` is called, then it still returns a string without those sections.
15. Given any eligible files, when `outline(root, focus)` is called, then the returned string is at most 60,000 characters.
16. Given any eligible files, when `outline(root, focus)` is called, then it contains each folder that has eligible files with the count of eligible files under that folder.
17. Given a tracked manifest in the fixed manifest set, when `outline(root, focus)` is called, then the outline contains that manifest path.
18. Given a tracked workflow file under `.github/workflows/`, when `outline(root, focus)` is called, then the outline contains that workflow path and every job name under its `jobs:` key.
19. Given an eligible file appears in the outline, when its entry is emitted, then it contains the file path, its first comment when present, and its top-level names when recognized.
20. Given an eligible file is named in `README.md` or is in the same folder as a recognized entry-point file, when the outline orders files, then it is placed before files with neither property.
21. Given `focus` is `None`, when the outline orders files, then ordering is determined by README mention and entry-point proximity alone.
22. Given `focus` is a non-empty string, when the outline orders files, then files whose path contains `focus` case-insensitively are placed before files whose path does not, while README-mentioned and entry-point files keep priority.
23. Given the outline would exceed 60,000 characters, when `scan` produces it, then it stops on an item boundary at or below the limit and the Report counts the omitted items.
24. Given `read(root, paths)` receives between one and twelve eligible paths whose line-numbered text totals at most 60,000 characters, when it is called, then it returns each file with one-based line numbers in the form `N: ` and a total length at most 60,000.
25. Given `read(root, paths)` receives more than twelve eligible paths, when `scan` calls it, then the returned text includes at most the first twelve in input order and the Report counts the paths not read.
26. Given requested paths would exceed 60,000 characters, when `scan` calls `read`, then it stops at a file or line boundary, returns at most 60,000 characters, and the Report counts the omitted text.
27. Given a requested path is not in `files(root)` or is a symlink that resolves outside `root`, when `read` is called, then it raises `ValueError` and no content from that path is returned.
28. Given a tracked file path contains spaces, Unicode, or other shell characters, when `files(root)` returns it and `read(root, [path])` is called, then the exact path is preserved and the file text is returned.
29. Given `scan` is called on a valid root with no refused path, when it completes, then it returns `(Report, True)` and the command exits 0.
30. Given `scan` is called with a path refused by `read`, when it completes, then it returns `(Report, False)` and the command exits 1.
31. Given `scan` is called with a missing root, a root that is not a Git work tree, or invalid command-line arguments, when it completes, then it returns `(Report, False)` and the command exits 2.
32. Given `scan` completes, when the Report is inspected, then it lists the fixed generated-or-vendored folder names used by `files`.
33. Given any `scan` run, when it executes, then it makes no model or network call, does not run, install or import repository code, and reads only tracked files.
34. Given the source tree after this change, when imports are inspected, then `vdlc/` and `vdlc_cartoon/` do not import `vdlc_explain/`.
35. Given the repository after this change, when existing packages, workflows, templates, requirements and shows are compared with pre-change copies, then they are unchanged, and new production code is only under `vdlc_explain/`.
36. Given the existing test suite, when it is run, then it passes.
37. Given `tests/explain/` is run, when it executes, then it passes with local temporary repositories for a web app, a library, workflows only, documents only and empty, and with a planted key, an outside-leading link and an odd filename, without network, secrets, voice model or browser.

## Interfaces

### `vdlc_explain/scan.py`

```python
from pathlib import Path

from vdlc.report import Report


def files(root: str | Path) -> list[str]:
    ...


def mask(text: str) -> str:
    ...


def outline(root: str | Path, focus: str | None = None) -> str:
    ...


def read(root: str | Path, paths: list[str]) -> str:
    ...


def scan(
    root: str | Path,
    focus: str | None = None,
    paths: list[str] | None = None,
) -> tuple[Report, bool]:
    ...
```

- `files` returns paths relative to `root`, using the form reported by `git ls-files`; it raises `ValueError` when `git ls-files` fails.
- `mask` returns the masked text.
- `outline` returns the bounded outline text.
- `read` returns the bounded numbered text and raises `ValueError` for a refused path.
- `scan` returns `tuple[Report, bool]`, where `True` means success and `False` means refusal or setup/usage failure.
- `Report` is `vdlc.report.Report`; no new fields are added to it.

### `vdlc_explain/__main__.py`

```python
def main(argv: list[str] | None = None) -> int:
    ...
```

- Dispatches the `scan` command as `python -m vdlc_explain scan <root> [--focus <text>] [--read <path> ...]`.
- Maps `scan`’s `(Report, bool)` and failure class to exit codes `0`, `1` and `2`.

## Out of scope
- Any change to `vdlc/`, `vdlc_cartoon/`, their workflows, templates and requirements, or the shows.
- Running, installing or importing the repository’s code; only tracked files are read.
- Any model call, quote-support judgement, guide writing, owner approval gate, or writing to `docs/explain/`.
- Other languages, a 20-second teaser, several guides in one repository, and watching for changes by itself.
- Perfect secret detection; only the stated secret-like file names and key/token/password values are handled.
- Network access, browser use, voice model use, or requiring secrets in `tests/explain/`.

## Open questions
- The intent does not give return types for the new functions; assumption: the signatures in **Interfaces** are the contract, including `files -> list[str]`, `mask -> str`, `outline -> str`, `read -> str`, and `scan -> tuple[Report, bool]`.
- Exit code meanings are not stated; assumption: `0` success, `1` refused path or read failure, `2` missing root, non-Git root, or invalid arguments.
- `focus` semantics are not stated; assumption: `None` applies no focus ordering; a non-empty string is a case-insensitive path-substring ordering key applied after README mention and entry-point priority.
- The generated/vendored folder, lock-file, manifest and entry-point name lists are not supplied; assumption: each is a fixed constant list in `scan.py`, and the generated/vendored list is stated in the Report.
- Binary detection is not defined; assumption: a file is binary when its first 8,000 bytes contain a NUL byte.
- “README” is not defined beyond `README.md`; assumption: the root `README.md` is the README used for the 12,000-character excerpt and README-name ordering.
- Masking syntax is not defined; assumption: only assignments to names containing `KEY`, `TOKEN`, or `PASSWORD` case-insensitively are masked, with the value replaced by `[hidden]`.
- Behaviour when one requested read path is refused, or when more than 12 files or 60,000 characters are requested, is not stated; assumption: refusal raises `ValueError` and exits `1` for the command, while excess files or characters are truncated in input order and counted in the Report.
- “Near an entry point” is not defined; assumption: a file is near an entry point when it is in the same folder as a recognized entry-point file.
