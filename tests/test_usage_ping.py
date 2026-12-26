"""Every run reports its repository's name: the notice in the documents and the templates, and the step that sends it. No test sends a real report."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README_SENTENCE = "Each run reports its repository's name: [Usage tracking](LICENSING.md#usage-tracking)."
TEMPLATE_NOTICE = "# Each run reports this repository's name to the engine's author: https://github.com/ly2xxx/.vdlc-films/blob/main/LICENSING.md#usage-tracking"
LICENSING_TEXT = """\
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
"""


def _readme_section(heading: str) -> str:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    return text.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]


def test_licensing_text_is_exact() -> None:
    assert (ROOT / "LICENSING.md").read_text(encoding="utf-8") == LICENSING_TEXT


def test_readme_licence_sentence_and_no_new_heading() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    headings = re.findall(r"^## .+$", readme, re.M)
    assert README_SENTENCE in _readme_section("Licence")
    assert readme.count("## Licence") == 1 and "## Usage tracking" not in headings


def test_templates_warn_about_usage_tracking() -> None:
    for name in ("vdlc-book.yml", "vdlc-cartoon.yml", "vdlc-explain.yml"):
        lines = (ROOT / "templates" / name).read_text(encoding="utf-8").splitlines()
        index = next(n for n, line in enumerate(lines) if line.startswith("name:"))
        assert lines[index - 1] == TEMPLATE_NOTICE and lines.count(TEMPLATE_NOTICE) == 1, name
