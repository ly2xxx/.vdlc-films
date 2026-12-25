"""What a run is asked to do: Run workflow's fields, an issue with a film: line, or a reply on the cartoon's pull request."""

import json
import os
import re
from pathlib import Path
from typing import Any

from vdlc.report import Report
from vdlc_cartoon.book import CartoonInputError

HEARD = ("OWNER", "MEMBER", "COLLABORATOR")
STEPS = ("lines", "acting", "film")
REPLIES = {"/line": "line", "/lines": "lines", "/acting": "acting", "/film": "film"}


def film_name(text: str) -> str:
    name = text.strip()
    if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*", name):
        raise CartoonInputError("the film is a folder's name in films/, of letters, digits, dots, dashes and underscores")
    return name


def read_reply(text: str) -> tuple[str, str] | None:
    """What to do and its words; None for a comment that is no reply to the cartoon."""
    text = re.split(r"^[ \t]*---[ \t]*$", text.replace("\r", ""), maxsplit=1, flags=re.MULTILINE)[0].strip()   # below a rule is a signature
    word = text.split(maxsplit=1)[0] if text else ""
    if word not in REPLIES:
        return None
    rest = text[len(word):].strip()
    if word == "/line":   # several, each in a row of its own
        return "line", text
    if word == "/lines" and not rest:
        raise CartoonInputError("write what to change after /lines, such as: /lines make Mum funnier")
    return REPLIES[word], rest if word == "/lines" else ""


def read_request(event: dict[str, Any], fields: dict[str, str], pull: dict[str, Any] | None = None) -> dict[str, str]:
    """`do` is lines, line, acting, film, or nothing; `film`, the branch's folder; `words`, the note or the /line rows."""
    if "comment" in event:
        nothing = {"do": "nothing", "film": "", "words": "", "number": ""}
        head = (pull or {}).get("head", {})
        branch = str(head.get("ref", ""))
        ours = (head.get("repo") or {}).get("full_name") == event.get("repository", {}).get("full_name")
        if event["comment"].get("author_association") not in HEARD or not branch.startswith("cartoon/") or not ours:
            return nothing
        reply = read_reply(str(event["comment"].get("body") or ""))
        if reply is None:
            return nothing
        if pull and pull.get("state") != "open":
            raise CartoonInputError("this pull request is closed: start the cartoon again from the workflow or an issue")
        return {"do": reply[0], "film": film_name(branch.removeprefix("cartoon/")), "words": reply[1], "number": str(event["issue"]["number"])}
    if "issue" in event:
        body = str(event["issue"].get("body") or "").replace("\r", "")
        film = re.search(r"^[ \t]*film:[ \t]*(\S+)[ \t]*$", body, re.MULTILINE)
        if not film:
            raise CartoonInputError("the issue needs a line such as film: 002-field-snail")
        return {"do": "lines", "film": film_name(film.group(1).removeprefix("films/")), "words": "", "number": str(event["issue"]["number"])}
    step = fields.get("step") or "lines"
    if step not in STEPS:
        raise CartoonInputError(f"the step is one of {', '.join(STEPS)}")
    note = " ".join(fields.get("note", "").split())
    return {"do": step, "film": film_name(fields.get("film", "").strip().removeprefix("films/")), "words": note if step == "lines" else "", "number": ""}


def request_run(pull_file: str | None = None) -> tuple[Report, bool]:
    """In GitHub Actions: reads the event and writes the answer for the jobs that follow."""
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    pull = json.loads(Path(pull_file).read_text(encoding="utf-8")) if pull_file and Path(pull_file).is_file() else None
    asked = read_request(event, {key: os.environ.get(f"FIELD_{key.upper()}", "") for key in ("film", "step", "note")}, pull)
    output(asked)
    report = Report("VDLC cartoon")
    report.add("ok", asked["film"] or "nothing to do", asked["do"] + (f": {asked['words']}" if asked["words"] else ""))
    return report, True


def output(values: dict[str, str]) -> None:
    """Values for later steps and jobs, whatever they hold."""
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with Path(path).open("a", encoding="utf-8") as file:
            for key, value in values.items():
                end = f"END-{os.urandom(8).hex()}"
                file.write(f"{key}<<{end}\n{value}\n{end}\n")
