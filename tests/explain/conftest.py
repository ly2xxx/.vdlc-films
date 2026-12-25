"""Small invented repositories, made with git in a temporary folder."""

import subprocess
from pathlib import Path
from typing import Callable

import pytest

APP = {
    "README.md": "# Lunch Box\n\nOrder lunch for the office before ten.\n\nThe orders are kept in `store/orders.py`.\n",
    "package.json": '{"name": "lunch-box", "scripts": {"start": "node web/server.js", "test": "jest"}, "dependencies": {"express": "5.0.0"}}',
    "web/server.js": "// Takes an order from the web page.\nconst express = require('express')\nexport function takeOrder(order) {\n  return save(order)\n}\n",
    "store/orders.py": '"""Keeps every order until the kitchen has cooked it."""\n\n\ndef save(order):\n    if order["hour"] >= 10:\n        raise TooLate("the kitchen has started")\n    return ORDERS.append(order)\n',
    "tests/test_orders.py": "def test_late():\n    assert True\n",
    ".github/workflows/tests.yml": "name: Tests\non: [push]\njobs:\n  unit:\n    name: Unit tests\n    runs-on: ubuntu-latest\n    steps:\n      - run: npm test\n",
    "package-lock.json": "{}",
}
Make = Callable[..., Path]


@pytest.fixture
def repository(tmp_path: Path) -> Make:
    """repository({path: text or bytes}): a git repository with these files, tracked."""
    def make(files: dict[str, str | bytes] | None = None, name: str = "repo") -> Path:
        root = tmp_path / name
        root.mkdir()
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        for path, text in (APP if files is None else files).items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
        subprocess.run(["git", "-C", str(root), "add", "-A", "-f"], check=True)
        return root
    return make
