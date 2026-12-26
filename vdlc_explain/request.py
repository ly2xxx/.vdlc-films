"""What a run is asked to do: Run workflow's fields, an issue with the label, or a reply on the guide's pull request."""

import json
import os
import re
from pathlib import Path
from typing import Any

from vdlc.report import Report
from vdlc_explain.scan import GUIDE, ExplainInputError

BRANCH = "explain/guide"
HEARD = ("OWNER", "MEMBER", "COLLABORATOR")
FOR = ("both", "everyone", "developer")
REPLIES = {"/map": "map", "/line": "line", "/lines": "lines", "/film": "film"}
Asked = dict[str, str]


def nothing() -> Asked:
    return {"do": "nothing", "words": "", "focus": "", "for": "", "number": ""}


def read_reply(text: str) -> tuple[str, str] | None:
    """What to do and its words; None for a comment that is no reply to the guide."""
    text = re.split(r"^[ \t]*---[ \t]*$", text.replace("\r", ""), maxsplit=1, flags=re.MULTILINE)[0].strip()   # below a rule is a signature
    word = text.split(maxsplit=1)[0] if text else ""
    if word not in REPLIES:
        return None
    rest = text[len(word):].strip()
    if word == "/line":   # several, each in a row of its own
        return "line", text
    if word == "/lines" and not rest:
        raise ExplainInputError("write what to change after /lines, such as: /lines more jokes for the order")
    return REPLIES[word], "" if word == "/film" else rest


def _whom(text: str) -> str:
    whom = {"": "both", "developers": "developer"}.get(text.strip().lower(), text.strip().lower())
    if whom not in FOR:
        raise ExplainInputError(f"for: is one of {', '.join(FOR)}, not {text.strip()[:40]!r}")
    return whom


def is_ours(event: dict[str, Any], pull: dict[str, Any] | None) -> bool:
    """A reply on the pull request of the guide's branch, in this repository, by somebody who may write here."""
    head = (pull or {}).get("head") or {}
    return (event["comment"].get("author_association") in HEARD and head.get("ref") == BRANCH
            and (head.get("repo") or {}).get("full_name") == (event.get("repository") or {}).get("full_name"))


def read_request(event: dict[str, Any], fields: dict[str, str], pull: dict[str, Any] | None = None) -> Asked:
    """`do` is start, map, lines, line, film or nothing; `words` the note or the /line rows; `number` where to answer."""
    if "comment" in event:
        reply = read_reply(str(event["comment"].get("body") or "")) if is_ours(event, pull) else None
        if reply is None:
            return nothing()
        if pull and pull.get("state") != "open":
            raise ExplainInputError("this pull request is closed: start a new guide from the workflow or an issue")
        return nothing() | {"do": reply[0], "words": reply[1], "number": str(event["issue"]["number"])}
    if "issue" in event:
        body, number = str(event["issue"].get("body") or "").replace("\r", ""), str(event["issue"]["number"])
        found = {key: re.search(rf"^[ \t]*{key}:[ \t]*(.*?)[ \t]*$", body, re.MULTILINE | re.IGNORECASE) for key in ("focus", "for")}
        fields = {key: match.group(1) if match else "" for key, match in found.items()}
    else:
        number = ""
    focus = " ".join(fields.get("focus", "").split()).strip("`\"'")
    return nothing() | {"do": "start", "focus": focus, "for": _whom(fields.get("for", "")), "number": number}


def refuse(event: dict[str, Any], private_ok: bool, root: str | Path) -> str:
    """Why this repository gets no guide, or nothing."""
    if (event.get("repository") or {}).get("private") is not False and not private_ok:
        return ("this repository is private, and a guide sends parts of its code to Ollama Cloud. Its owner allows that with private-ok: true "
                "in .github/workflows/vdlc-explain.yml")
    folder = Path(root) / GUIDE
    if folder.is_symlink() or (folder.exists() and not (folder / "map.json").is_file() and (folder.is_file() or any(folder.iterdir()))):
        return f"{GUIDE} is there already and is not a guide of this kind (it has no map.json), so nothing is written there"
    return ""


def request_run(root: str | Path = ".", pull_file: str | None = None) -> tuple[Report, bool]:
    """In GitHub Actions: reads the event and writes the answer for the jobs that follow. The guide so far, if any, is in `root`."""
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    pull = json.loads(Path(pull_file).read_text(encoding="utf-8")) if pull_file and Path(pull_file).is_file() else None
    if "issue" in event and ("comment" not in event or is_ours(event, pull)):
        output({"number": str(event["issue"]["number"])})   # first, so that a refusal reaches the person who asked
    asked = read_request(event, {key: os.environ.get(f"FIELD_{key.upper()}", "") for key in ("focus", "for")}, pull)
    report = Report("VDLC explain")
    if asked["do"] != "nothing":
        if why := refuse(event, os.environ.get("PRIVATE_OK") == "true", root):
            raise ExplainInputError(why)
        if asked["do"] != "start" and not (Path(root) / GUIDE / "map.json").is_file():
            raise ExplainInputError(f"the branch {BRANCH} has no {GUIDE}/map.json: start a new guide")
    output(asked)
    report.add("ok", asked["do"], asked["words"] or asked["focus"] or "")
    return report, True


def output(values: dict[str, str]) -> None:
    """Values for later steps and jobs, whatever they hold."""
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with Path(path).open("a", encoding="utf-8") as file:
            for key, value in values.items():
                end = f"END-{os.urandom(8).hex()}"
                file.write(f"{key}<<{end}\n{value}\n{end}\n")
