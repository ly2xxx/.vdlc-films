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
