"""The guide as a page, docs/explain/README.md, and the text of its pull request: from the map alone, no model."""

import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote

from vdlc.report import Report
from vdlc_explain.map import Map, claims, read_map, usable
from vdlc_explain.scan import GUIDE, ExplainInputError

PAGE = f"{GUIDE}/README.md"
FILMS = {"everyone": "The film for everyone", "developer": "The film for a new developer"}


# ---- the map's words, safe in Markdown and Mermaid ----

def plain(text: Any) -> str:
    """Text as it is, whatever it holds: no mark-up, no link, nobody called by an @."""
    text = " ".join(str(text).split())
    text = re.sub(r"([\\`*_{}\[\]()<>|~!])", r"\\\1", text)
    text = re.sub(r"^([#+-]|\d+[.)])", r"\\\1", text)
    return re.sub(r"([@#])(?=\w)", "\\1\u200b", text)


def code(text: Any) -> str:
    """A command or path between as many backticks as it takes; a bar would end a table's cell."""
    text = " ".join(str(text).split()).replace("|", "¦")
    marks = "`" * (max((len(run) for run in re.findall(r"`+", text)), default=0) + 1)
    space = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{marks}{space}{text}{space}{marks}"


def drawn(text: Any) -> str:
    """A label of a Mermaid diagram: everything but letters, digits and plain marks as a number."""
    return "".join(one if one.isalnum() or one in " .,-'?:" else f"#{ord(one)};" for one in " ".join(str(text).split()))


def address(made: Map, path: str, line: int | None = None) -> str:
    where = f"https://github.com/{quote(made['repo'])}" if "/" in made["repo"] else ""
    if not where:
        return ""
    return f"{where}/blob/{quote(made['commit'] or 'HEAD')}/{quote(path)}" + (f"#L{line}" if line else "")


def link(made: Map, path: str, line: int | None = None) -> str:
    shown, where = code(f"{path}:{line}" if line else path), address(made, path, line)
    return f"[{shown}]({where})" if where else shown


def proofs(made: Map, entry: dict[str, Any]) -> str:
    return " · ".join(link(made, one["path"], one["line"]) for one in entry["evidence"][:2])


# ---- the page ----

def diagram(made: Map) -> list[str]:
    parts = {part["id"]: part for part in made["parts"]}
    number = {name: f"p{n}" for n, name in enumerate(parts, 1)}
    if not made["links"]:
        return []
    rows = ["```mermaid", "flowchart LR"]
    if made["traveller"] and made["journey"]:
        rows += [f"  in([\"{drawn(made['traveller']['name'])}\"]) --> {number[made['journey'][0]]}"]
    for name, part in parts.items():
        left, right = ("[/", "/]") if part["outside"] else ("[", "]")
        rows.append(f"  {number[name]}{left}\"{drawn(part['label'])}\"{right}")
    for n, one in enumerate(made["decisions"], 1):
        rows += [f"  d{n}{{\"{drawn(one['question'])}\"}}", f"  {number[one['at']]} -.- d{n}"]
    for one in made["links"]:
        arrow = "==>" if any(pair == (one["from"], one["to"]) for pair in zip(made["journey"], made["journey"][1:])) else "-->"
        rows.append(f"  {number[one['from']]} {arrow}|\"{drawn(one['what'])}\"| {number[one['to']]}")
    outside = [number[name] for name, part in parts.items() if part["outside"]]
    if outside:
        rows += ["  classDef outside stroke-dasharray: 5 4", f"  class {','.join(outside)} outside"]
    return [*rows, "```", ""]


def page(made: Map) -> str:
    name = made["repo"].rpartition("/")[2]
    unsure = {claim for claim, entry, _ in claims(made) if entry["support"] != "yes"}
    mark = lambda claim: " (?)" if claim in unsure else ""
    out = [f"# How {plain(name)} works", "", f"**{plain(made['purpose']['text'])}**{mark('purpose')}" + (f" It is for {plain(made['purpose']['for_whom'])}." if made["purpose"]["for_whom"] else ""), ""]
    if made["focus"]:
        out += [f"This guide explains the folder {code(made['focus'])} only.", ""]
    drawing = diagram(made)
    if drawing:
        out += ["## The way through", ""]
        if made["journey"]:
            label = {part["id"]: part["label"] for part in made["parts"]}
            goes = f"{plain(made['traveller']['name'])[:1].upper()}{plain(made['traveller']['name'])[1:]} goes in" if made["traveller"] else "The way"
            out += [f"{goes}: " + " → ".join(plain(label[one]) for one in made["journey"]) + "." + mark("traveller"), ""]
        out += drawing
    out += ["## The parts", "", "| Part | What it does | For developers | Where |", "| :-- | :-- | :-- | :-- |"]
    for part in made["parts"]:
        where = "outside this repository" if part["outside"] else link(made, part["path"])
        out.append(f"| **{plain(part['label'])}**{mark('part:' + part['id'])} | {plain(part['plain'])} | {plain(part['dev'])} | {where}<br>shown by {proofs(made, part)} |")
    out.append("")
    if made["decisions"]:
        out += ["## Who decides", ""]
        for n, one in enumerate(made["decisions"], 1):
            who = "A person decides" if one["who"] == "person" else "The code decides"
            out += [f"- **{plain(one['question'])}**{mark(f'decision:{n}')} {who}. Yes: {plain(one['yes'])} No: {plain(one['no'])} ({proofs(made, one)})"]
        out.append("")
    start = made["start"]
    if any(start.get(key) for key in ("run", "test", "read_first", "change_here", "rule")):
        out += ["## Your first day", ""]
        steps = [f"{says}: {(code if key in ('run', 'test') else plain)(start[key]['text'])}{mark('start:' + key)} ({proofs(made, start[key])})"
                 for key, says in (("run", "Run it"), ("test", "Test it")) if start.get(key)]
        if start.get("read_first"):
            steps.append("Read first: " + ", ".join(link(made, path) for path in start["read_first"]))
        steps += [f"{says}: {plain(start[key]['text'])}{mark('start:' + key)} ({proofs(made, start[key])})" for key, says in (("change_here", "Where a change goes"), ("rule", "A rule to keep")) if start.get(key)]
        out += [f"{n}. {step}" for n, step in enumerate(steps, 1)] + [""]
    if made["words"]:
        out += ["## Words to know", "", "| Word | Meaning |", "| :-- | :-- |"] + [f"| **{plain(word['term'])}** | {plain(word['plain'])} |" for word in made["words"]] + [""]
    if unsure:
        out += ["(?) marks what the quoted code only partly shows.", ""]
    if made["left_out"]:
        out += ["<details><summary>Left out, because the code did not show it</summary>", ""] + [f"- {plain(one)}" for one in made["left_out"]] + ["", "</details>", ""]
    at = made["commit"][:7]
    out += [f"Made from commit {f'[{code(at)}](https://github.com/{quote(made["repo"])}/commit/{quote(made["commit"])})' if '/' in made['repo'] and at else code(at or 'unknown')}. "
            "Every statement has a quote from the code behind it, in `map.json`."]
    return "\n".join(out) + "\n"


# ---- the pull request ----

def film_lines(root: str | Path) -> dict[str, list[dict[str, Any]]]:
    """The lines of both films, for those that are written."""
    found = {}
    for film in FILMS:
        path = Path(root) / GUIDE / f"{film}.json"
        if path.is_file():
            try:
                found[film] = [{"id": line["id"], "who": line["who"], "text": line["text"], "joke": line["joke"]} for line in json.loads(path.read_text(encoding="utf-8"))["lines"]]
            except (ValueError, KeyError, TypeError) as exc:
                raise ExplainInputError(f"{GUIDE}/{film}.json has no lines that can be read: {exc}") from None
    return found


def pull_text(made: Map, films: dict[str, list[dict[str, Any]]], stills: str = "") -> str:
    rows = list(claims(made))
    unsure = [row for row in rows if row[1]["support"] != "yes"]
    sure = [row for row in rows if row[1]["support"] == "yes"]
    line = lambda row: f"- {plain(row[2])} ({proofs(made, row[1])})"
    out = [f"A guide on how {plain(made['repo'].rpartition('/')[2])} works, for people who don't code and for a developer on the first day. Nothing is recorded yet: please check it first.", "",
           f"- **The page**: `{PAGE}`, with a diagram and links into the code", "- **The words of the films**, below", *([f"- **The drawings**: {stills}"] if stills else []), "", "## 1. Is this true?", ""]
    if unsure:
        out += ["**Please look at these first.** The quoted code does not fully show them:", "", *map(line, unsure), ""]
    out += [f"<details><summary>{len(sure)} statements that their quote shows</summary>", "", *map(line, sure), "", "</details>", ""]
    if made["left_out"]:
        out += ["<details><summary>Left out, because the code did not show it</summary>", ""] + [f"- {plain(one)}" for one in made["left_out"]] + ["", "</details>", ""]
    if films:
        out += ["## 2. The words", ""]
        for film, lines in films.items():
            out += [f"**{FILMS[film]}** ({sum(len(one['text'].split()) for one in lines)} words)", ""]
            out += [f"- **{one['id']}** {'Narrator' if one['who'] == 'narrator' else plain((made['traveller'] or {}).get('name', 'traveller')).capitalize()}: {plain(one['text'])}{' _(joke)_' if one['joke'] else ''}" for one in lines] + [""]
    out += [f"## {3 if films else 2}. Reply here", "", "| Reply | What happens |", "| :-- | :-- |", "| `/map` and what to change | the map, the page and the words are made again |"]
    if films:
        out += ["| `/line 3 new words` or `/line 3 drop` | one line changes; several in one reply, a row each |", "| `/lines` and what to change | all words are written again |",
                "| `/film` | the films are recorded, about 15 minutes; the links appear here |"]
    out += ["", "Merge it to keep the page. The films are downloads and are never committed or posted."]
    return "\n".join(out) + "\n"


def page_repo(root: str | Path = ".", pull: str | Path | None = None, stills: str = "") -> tuple[Report, bool]:
    root = Path(root)
    made, report = read_map(root), Report("VDLC explain: the page")
    try:
        why = usable(made)
        text = "" if why else page(made)
        asked = "" if why else pull_text(made, film_lines(root), stills)
    except (KeyError, TypeError, IndexError, AttributeError) as exc:
        raise ExplainInputError(f"map.json lacks {exc}; run check, which says what is wrong") from None
    if why:
        report.add("fail", "map.json", why)
        return report, False
    (root / PAGE).write_text(text, encoding="utf-8")
    report.add("ok", PAGE, f"{len(text.splitlines())} lines")
    if pull:
        Path(pull).write_text(asked, encoding="utf-8")
        report.add("ok", "pull request", f"{len(asked)} characters")
    return report, True
