"""explain-tests.yml runs every test of the guide, with every package that one of them needs."""

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
TESTS = yaml.safe_load((ROOT / ".github/workflows/explain-tests.yml").read_text(encoding="utf-8"))
STEPS = TESTS["jobs"]["tests"]["steps"]


def test_it_runs_the_guides_tests_with_the_cartoons_packages() -> None:
    assert any("pytest -q tests/explain" in step.get("run", "") for step in STEPS)
    assert "./.github/actions/cartoon-prepare" in [step.get("uses") for step in STEPS]
    assert any("import kokoro_onnx" in step.get("run", "") for step in STEPS), "a missing package must fail here, not skip a test"


def test_it_may_only_read() -> None:
    assert TESTS["permissions"] == {"contents": "read"} and "permissions" not in TESTS["jobs"]["tests"]
    assert all(re.search(r"@[0-9a-f]{40}$", step["uses"]) for step in STEPS if "uses" in step and not step["uses"].startswith("./"))
