"""Record the lines of both films."""

import json
from pathlib import Path
from typing import Any, Callable

from vdlc.report import Report
from vdlc_cartoon import voices as cast
from vdlc_explain.lines import check_lines, read_lines, to_make
from vdlc_explain.map import read_map

VOICES = {"narrator": {"voice": "bm_george", "pace": 1.0, "change": ""}, "traveller": {"voice": "am_puck", "pace": 0.74, "change": "small"}}


def voices_repo(root: str | Path = ".", out: str | Path = "explain-work", speak: Callable[[dict[str, dict[str, Any]]], dict[str, Any]] | None = None) -> tuple[Report, bool]:
    report, folder = Report("VDLC explain: the voices"), Path(out)
    for problem in check_lines(root, read_map(root)):
        report.add("fail", "lines", problem)
    if report.rows:
        return report, False
    lines = [{"id": str(line["id"]), "who": line["who"], "text": line["text"], "mood": line["mood"]} for film in to_make(root) for line in read_lines(root, film)]
    folder.mkdir(parents=True, exist_ok=True)
    recorded = cast.record({"lines": lines}, VOICES, (speak or cast.speakers)(VOICES), folder / "voice")
    (folder / "voices.json").write_text(json.dumps({"said": {line["id"]: line["text"] for line in lines}, **recorded}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    report.add("ok", "voices", f"{len(lines)} lines, {sum(one['seconds'] for one in recorded['lines'].values()):.0f} seconds")
    return report, True
