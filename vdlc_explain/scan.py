"""What a model may see of a repository: an outline that always fits, and a few whole files. Nothing of the repository is ever run."""

import json
import re
import subprocess
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

from vdlc.report import Report

OUTLINE, README, MANIFESTS, READ = 60_000, 12_000, 12_000, 60_000   # characters
FILES = 12   # whole files in one reading
BIG = 200_000   # a bigger file is data, not something people read
WIDE = 400   # characters of one line, and of one file's row in the outline
GUIDE = "docs/explain"
HIDDEN = "[hidden]"

MADE = {"node_modules", "vendor", "third_party", "dist", "build", "target", "coverage", "__snapshots__", "__pycache__", ".next", ".venv", "site-packages"}
LOCKS = {"package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml", "uv.lock", "poetry.lock", "pipfile.lock", "cargo.lock", "gemfile.lock",
         "composer.lock", "go.sum", "bun.lockb"}
SECRET = re.compile(r"^(\.env.*|.*\.(pem|key|p12|pfx|jks|keystore|kdbx|ppk)|id_(rsa|dsa|ecdsa|ed25519).*|credentials.*|\.netrc|\.npmrc|\.pypirc|\.htpasswd|secrets?\.(ya?ml|json|toml|txt))$", re.I)
MACHINE = re.compile(r"\.(min\.(js|css)|map|snap|svg|csv|tsv|ipynb)$", re.I)

KEYS = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)"
    r"|\b(?:sk|pk|rk)[-_](?:[a-z]+[-_])*[A-Za-z0-9_-]{16,}|\bgh[pousr]_[A-Za-z0-9]{20,}|\bgithub_pat_\w{20,}|\bglpat-[\w-]{16,}"
    r"|\bA(?:KIA|SIA)[0-9A-Z]{16}\b|\bAIza[\w-]{30,}|\bya29\.[\w-]{20,}|\bxox[abeprs]-[\w-]{10,}|\bhf_[A-Za-z0-9]{20,}|\bnpm_[A-Za-z0-9]{30,}"
    r"|\beyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]*|\bhooks\.slack\.com/services/[\w/]+", re.S)
LOGIN = re.compile(r"(\b[a-z][a-z0-9+.-]*://[^\s:/@]*:)([^\s@/]+)(@)", re.I)
NAMED = re.compile(r"""([\w.-]*(?:password|passwd|passphrase|secret|token|api[_-]?key|access[_-]?key|private[_-]?key|credential)[\w-]*["']?[ \t]*(?::|=>?|:=)[ \t]*)"""
                   r"""("[^"\n]{6,}"|'[^'\n]{6,}'|[^\s"'`$<>(){}\[\],;]{8,})""", re.I)
LONG = re.compile(r"(?<![\w/+-])[A-Za-z0-9_-]{40,}(?![\w/])")

FIRST = ("main", "__main__", "app", "index", "server", "cli", "manage", "run", "skill", "program", "startup", "mod", "lib")
MANIFEST = ("package.json", "pyproject.toml", "setup.py", "setup.cfg", "requirements.txt", "go.mod", "cargo.toml", "pom.xml", "build.gradle", "build.gradle.kts", "gemfile",
            "composer.json", "dockerfile", "docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml", "makefile", "justfile", "procfile", "action.yml", "plugin.json")
TESTS = re.compile(r"(^|/)(tests?|spec|specs|__tests__|fixtures?|testdata|examples?)(/|$)|(^|/)(test_[^/]*|[^/]*[._-](test|spec)\.\w+)$", re.I)
WORKFLOW = re.compile(r"^\.github/workflows/[^/]+\.ya?ml$")
NAMES = {
    "py": r"^(?:async def|def|class) ([A-Za-z]\w*)",
    "js": r"^(?:export )?(?:default )?(?:async )?(?:function\*?|class|interface|type|enum|const|let) ([A-Za-z_$][\w$]*)(?=.*(?:\(|\{|=|<|$))",
    "go": r"^(?:func (?:\([^)]*\) )?|type )([A-Z]\w*|main\b)",
    "rs": r"^\s*pub(?:\([^)]*\))? (?:async )?(?:fn|struct|enum|trait|mod) (\w+)",
    "java": r"^\s*(?:(?:public|internal|open|abstract|final|sealed|static|data|partial) )*(?:class|interface|enum|record|object|struct) (\w+)",
    "rb": r"^\s*(?:class|module|def) ([\w.:?!]+)",
    "php": r"^\s*(?:(?:public|abstract|final|static) )*(?:class|interface|trait|function) (\w+)",
    "sh": r"^(?:function )?([\w-]+) ?\(\)",
    "md": r"^#{1,3} +(.+?) *#*$",
    "sql": r"^\s*create (?:or replace )?(?:table|view|function|policy|trigger) (?:if not exists )?([\w.\"]+)",
}
KINDS = {"py": "py", "js": "js", "jsx": "js", "ts": "js", "tsx": "js", "mjs": "js", "cjs": "js", "vue": "js", "svelte": "js", "go": "go", "rs": "rs", "java": "java", "kt": "java",
         "cs": "java", "scala": "java", "swift": "java", "rb": "rb", "php": "php", "sh": "sh", "bash": "sh", "md": "md", "mdx": "md", "sql": "sql"}


class ExplainInputError(ValueError):
    """The repository, or what somebody asked for, can't be used; the message says why."""


def _wanted(path: str) -> bool:
    parts = PurePosixPath(path).parts
    name = parts[-1]
    if any(ord(letter) < 32 for letter in path) or path == GUIDE or path.startswith(GUIDE + "/"):
        return False
    return not (MADE.intersection(parts[:-1]) or name.lower() in LOCKS or SECRET.match(name) or MACHINE.search(name))


def _text(path: Path) -> str | None:
    """The file's text; None for a big or a binary one."""
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > BIG * 4:
            return None
        data = path.read_bytes()
        text = data.decode("utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None
    return None if "\0" in text or len(text) > BIG else text.replace("\r\n", "\n")


def files(root: str | Path) -> list[str]:
    """The tracked files that people write and read, by path. Links and other repositories inside this one are left out."""
    root = Path(root)
    try:
        listed = subprocess.run(["git", "-C", str(root), "ls-files", "-s", "-z"], capture_output=True, check=True).stdout.decode("utf-8", "replace")
    except (OSError, subprocess.CalledProcessError):
        raise ExplainInputError(f"{root} is no git repository") from None
    found = set()
    for row in listed.split("\0"):
        about, _, path = row.partition("\t")
        if path and about.startswith("100") and _wanted(path) and _text(root / path) is not None:
            found.add(path)
    return sorted(found)


def mask(text: str) -> str:
    """The text without what looks like a key, a token or a password. It knows the usual ones, not every one."""
    def named(match: re.Match[str]) -> str:
        value = match.group(2)
        bare = value.strip("\"'")
        if value[0] in "\"'":
            hide = " " not in bare and not re.match(r"[$<{%]|https?://", bare) and not re.fullmatch(r"[A-Z][A-Z0-9_]*|[a-z]+(?:[ ./_-][a-z]+)*", bare)
        else:   # without quotes it is mostly code: hide only what no name looks like
            hide = bool(re.search(r"\d", bare) and re.search(r"[A-Za-z]", bare)) and not re.fullmatch(r"[A-Za-z_]\w{0,24}(?:\.\w+)*", bare)
        return match.group(1) + (value[0] + HIDDEN + value[0] if value[0] in "\"'" else HIDDEN) if hide else match.group(0)

    def long(match: re.Match[str]) -> str:
        word = match.group(0)
        mixed = sum(letter.isdigit() for letter in word) >= 4 and re.search(r"[a-z]", word) and re.search(r"[A-Z]", word)
        return HIDDEN if mixed else word

    return LONG.sub(long, NAMED.sub(named, LOGIN.sub(rf"\1{HIDDEN}\3", KEYS.sub(HIDDEN, text))))


def _about(path: str, text: str) -> str:
    """The file's first comment, or its first words."""
    lines = [line.strip() for line in text.splitlines()[:40]]
    if path.endswith((".md", ".mdx")) and lines[:1] == ["---"]:   # front matter
        about = next((line for line in lines if line.startswith("description:")), "")
        if about:
            return about.removeprefix("description:").strip()[:240]
    words: list[str] = []
    for line in lines:
        if line.startswith("#!") or line in ('"""', "'''", "/*", "/**", "---", '"use strict";', "'use client'", '"use client"'):
            continue
        comment = re.match(r'(?:"""|\'\'\'|//+!?|#+|/\*+|\*|--|<!--|;+)\s*(.*)', line)
        if comment:
            words.append(comment.group(1).removesuffix('"""').removesuffix("*/").removesuffix("-->").strip())
        elif words or line:
            break
        if sum(map(len, words)) > 200:
            break
    return " ".join(filter(None, words))[:240]


def _names(path: str, text: str) -> list[str]:
    kind = KINDS.get(PurePosixPath(path).suffix.lstrip(".").lower())
    return list(dict.fromkeys(re.findall(NAMES[kind], text, re.M | (re.I if kind == "sql" else 0)))) if kind else []


def _workflow(text: str) -> str:
    try:
        flow = yaml.safe_load(text)
    except yaml.YAMLError:
        return ""
    if not isinstance(flow, dict) or not isinstance(flow.get("jobs"), dict):
        return ""
    starts: Any = flow.get("on", flow.get(True)) or []
    jobs = []
    for name, job in flow["jobs"].items():
        job = job if isinstance(job, dict) else {}
        jobs.append(str(job.get("name") or name) + (f" (runs {job['uses']})" if job.get("uses") else ""))
    return f"{flow.get('name') or 'no name'}; starts on {', '.join(map(str, [starts] if isinstance(starts, str) else starts))}; jobs: {' -> '.join(jobs)}"


def _manifest(path: str, text: str) -> str:
    if path.endswith("package.json"):
        try:
            all_of_it = json.loads(text)
            text = json.dumps({key: list(value) if key.endswith("ependencies") and isinstance(value, dict) else value for key, value in all_of_it.items()
                               if key in ("name", "description", "scripts", "bin", "main", "dependencies", "devDependencies", "workspaces")}, ensure_ascii=False)
        except (ValueError, AttributeError):
            pass
    return text[:2500]


def _first(path: str, readme: str) -> int:
    """How early the file is worth a row: 0 first."""
    name = PurePosixPath(path)
    if TESTS.search(path):
        return 5
    if WORKFLOW.match(path) or name.stem.lower() in FIRST and name.suffix != ".md" or name.name == "SKILL.md":
        return 0
    if path in readme or len(name.name) > 6 and re.search(rf"(?<![\w-]){re.escape(name.name)}(?![\w-])", readme):
        return 1
    return 2 if name.suffix.lstrip(".") in KINDS and name.suffix != ".md" else 3 if name.suffix == ".md" else 4


def inside(path: str, focus: str) -> bool:
    return not focus or path == focus or path.startswith(focus + "/")


def clean_focus(root: str | Path, focus: str) -> str:
    """The folder to explain, as `files` writes it; "" for the whole repository."""
    focus = focus.strip().strip("/").removeprefix("./").strip("/")
    if focus and not any(path.startswith(focus + "/") for path in files(root)):
        raise ExplainInputError(f"there is no folder {focus} with readable files in this repository")
    return focus


def _cut(text: str, most: int, what: str) -> str:
    return text if len(text) <= most else text[:most].rsplit("\n", 1)[0] + f"\n(the rest of {what} is cut)"


def outline(root: str | Path, focus: str = "") -> str:
    """The repository in at most OUTLINE characters: README, folders, manifests, workflows, then a row for each file while there is room."""
    root, focus = Path(root), clean_focus(root, focus)
    every = files(root)
    if not every:
        return ""
    texts = {path: mask(_text(root / path) or "") for path in every}
    readmes = sorted((path for path in every if re.fullmatch(r"readme(\.\w+)?", PurePosixPath(path).name, re.I) and
                      str(PurePosixPath(path).parent) in {".", focus}), key=lambda path: (-path.count("/"), path))
    readme = "\n".join(texts[path] for path in readmes)
    parts = []
    if focus:
        parts.append(f"Only the folder {focus} is to be explained; the rest is there to understand it.")
    if readmes:
        parts.append(f"## README\n\n{_cut(readme, README, 'the README')}")
    counts = Counter(str(parent) for path in every for parent in PurePosixPath(path).parents if str(parent) != "." and len(parent.parts) <= 3)
    rows = [f"{name}/ {count} files" for name, count in sorted(counts.items(), key=lambda item: (item[0].count("/"), item[0]))]
    parts.append("## Folders\n\n" + _cut("\n".join(rows) or "(none)", 5000, "the folders"))
    manifests, left = [], MANIFESTS
    for path in sorted((path for path in every if PurePosixPath(path).name.lower() in MANIFEST and not TESTS.search(path)),
                       key=lambda path: (not inside(path, focus), path.count("/"), path)):
        piece = f"### {path}\n{_manifest(path, texts[path])}"
        if len(piece) <= left:
            manifests.append(piece)
            left -= len(piece)
    if manifests:
        parts.append("## Manifests\n\n" + "\n\n".join(manifests))
    flows = [f"{path}: {about}"[:1200] for path in every if WORKFLOW.match(path) and (about := _workflow(texts[path]))]
    if flows:
        parts.append("## Workflows\n\n" + _cut("\n".join(flows), 8000, "the workflows"))
    head = "\n\n".join(parts) + "\n\n## Files\n\n"
    rows, left = [], OUTLINE - len(head) - 80
    chosen = sorted((path for path in every if path not in readmes), key=lambda path: (not inside(path, focus), _first(path, readme), path.count("/"), path))
    alike: Counter[tuple[str, str]] = Counter()
    left_out = 0
    for n, path in enumerate(chosen):
        first, name = _first(path, readme), PurePosixPath(path)
        same = [("name", name.name), ("folder", str(name.parent))] if first > 2 else []   # the tenth episode says no more than the third
        if any(alike[key] >= most for key, most in zip(same, (3, 10))):
            left_out += 1
            continue
        alike.update(same)
        about, names = _about(path, texts[path]), ", ".join(_names(path, texts[path])) if first < 5 else ""
        row = f"{path} ({texts[path].count(chr(10)) + 1} lines)" + (f": {about}" if about else "") + (f" | has: {names}" if names else "")
        row = row if len(row) <= WIDE else row[:WIDE - 1] + "…"
        if len(row) + 1 > left:
            left_out += len(chosen) - n
            break
        rows.append(row)
        left -= len(row) + 1
    return head + "\n".join(rows) + (f"\n({left_out} more files are not shown)" if left_out else "") + "\n"


def read(root: str | Path, paths: list[str]) -> str:
    """The first FILES of these files in full, with line numbers; READ characters in all."""
    root = Path(root)
    known, wanted = set(files(root)), list(dict.fromkeys(paths))
    wrong = [path for path in wanted if path not in known]
    if wrong:
        raise ExplainInputError(f"not a file that may be read: {', '.join(map(str, wrong))}")
    wanted = wanted[:FILES]
    left, shown = READ, {}
    for n, path in enumerate(sorted(wanted, key=lambda path: (root / path).stat().st_size)):   # a small file leaves its room to a big one
        room, lines = left // (len(wanted) - n), []
        text = mask(_text(root / path) or "").splitlines()
        used = len(path) + 70
        for number, line in enumerate(text, 1):
            row = f"{number}: {line if len(line) <= WIDE else line[:WIDE] + '…'}"
            if used + len(row) + 1 > room:
                lines.append(f"(cut here: the file has {len(text)} lines)")
                break
            lines.append(row)
            used += len(row) + 1
        shown[path] = f"=== {path}\n" + "\n".join(lines) + "\n"
        left -= len(shown[path])
    return "".join(shown[path] for path in wanted)


def scan(root: str | Path = ".", focus: str = "", paths: list[str] | None = None, out: str | Path | None = None) -> tuple[Report, bool]:
    every, text = files(root), outline(root, focus)
    report = Report("VDLC explain: the code")
    report.add("ok" if every else "fail", "files", f"{len(every)} can be read; left out: links, binaries, lock files, files over {BIG} characters, secrets, and the folders {', '.join(sorted(MADE))}")
    if every:
        cut = re.search(r"\n\((\d+) more files are not shown\)\n$", text)
        report.add("ok", "outline", f"{len(text)} characters of at most {OUTLINE}" + (f"; {cut.group(1)} files are only counted in their folder" if cut else "") +
                   ("; the README is cut" if "\n(the rest of the README is cut)" in text else ""))
    if out:
        Path(out).write_text(text, encoding="utf-8")
    if paths:
        try:
            whole = read(root, paths)
        except ExplainInputError as exc:
            report.add("fail", "read", str(exc))
            return report, False
        report.add("ok", "read", f"{len(whole)} characters of at most {READ}; {whole.count('(cut here: the file has ')} files are cut, {max(0, len(set(paths)) - FILES)} paths not read")
    return report, bool(every)
