"""Prompt lint against cards/rules/ip-blocklist.md."""

from pathlib import Path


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
