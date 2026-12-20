"""Markdown reports, printed and appended to the GitHub job summary."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ReportRow:
    status: str
    item: str
    note: str


def _cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\r\n", " ").replace("\n", " ")


class Report:
    def __init__(self, title: str) -> None:
        self.title = title
        self.rows: list[ReportRow] = []

    def add(self, status: str, item: str, note: str) -> None:
        self.rows.append(ReportRow(status, item, note))

    def markdown(self) -> str:
        lines = [f"# {self.title}", "", "| Status | Item | Note |", "| :-- | :-- | :-- |"]
        for row in self.rows:
            lines.append(f"| {_cell(row.status)} | {_cell(row.item)} | {_cell(row.note)} |")
        return "\n".join(lines) + "\n"

    def emit(self) -> None:
        md = self.markdown()
        print(md, end="")
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary:
            with Path(summary).open("a", encoding="utf-8") as fh:
                fh.write(md)
