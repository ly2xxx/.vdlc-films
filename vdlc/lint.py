"""Prompt lint against cards/rules/ip-blocklist.md, and the planning-note check for narration."""

import re
from pathlib import Path

# Words and phrases from the scene files' planning notes that never belong in narration.
PLANNING_PHRASES = ("notebook", "sketch", "labelled", "labeled", "title card", "guess", "card id", "ad slot",
                    "product placement", "storyboard", "left open", "stays hidden", "can be swapped",
                    "to be decided")


class BlockedTerm(Exception):
    def __init__(self, term: str):
        self.term = term
        super().__init__(f"blocked term: {term}")


def blocklist(root: str | Path) -> list[str]:
    path = Path(root) / "cards/rules/ip-blocklist.md"
    if not path.exists():
        return []
    terms: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped.startswith("- "):
            continue
        for piece in stripped[2:].split(","):
            piece = piece.strip()
            if piece:
                terms.append(piece)
    return terms


def lint_prompt(text: str, terms: list[str]) -> None:
    lowered = text.lower()
    for term in terms:
        if term and term.lower() in lowered:
            raise BlockedTerm(term)
    return None


def planning_notes(narration: str) -> list[str]:
    """The planning phrases a narration line contains, in PLANNING_PHRASES order, then quotation marks."""
    notes = [
        phrase for phrase in PLANNING_PHRASES
        if re.search(rf"\b{re.escape(phrase)}\b", narration, re.IGNORECASE)
    ]
    if any(mark in narration for mark in ('"', "“", "”", "「", "」")):
        notes.append("quotation marks")
    return notes
