"""The guide as a page, docs/explain/README.md: from the map alone, no model."""

import re
from typing import Any
from urllib.parse import quote

from vdlc_explain.map import Map, claims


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
