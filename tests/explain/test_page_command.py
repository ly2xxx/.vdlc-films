"""The command page: it writes the page, asks no model, and says what is missing."""

import copy
import json

from tests.explain.test_map_check import answer, mapped
from vdlc_explain import map as mapping
from vdlc_explain.__main__ import main
from vdlc_explain.page import film_lines


def test_the_command(repository, tmp_path, capsys, monkeypatch) -> None:
    root = repository()
    assert main(["--root", str(root), "page"]) == 2 and "make the map first" in capsys.readouterr().out
    mapped(root)
    monkeypatch.setattr(mapping, "chat", lambda *_, **__: (_ for _ in ()).throw(AssertionError("asked")))
    (root / "docs/explain/everyone.json").write_text(json.dumps({"lines": [{"id": 1, "who": "narrator", "text": "Lunch is hard.", "joke": False}]}))
    assert main(["--root", str(root), "page", "--pull", str(tmp_path / "pull.md")]) == 0
    assert "# How lunch-box works" in (root / "docs/explain/README.md").read_text(encoding="utf-8") and "Lunch is hard." in (tmp_path / "pull.md").read_text(encoding="utf-8")
    assert list(film_lines(root)) == ["everyone"]
    (root / "docs/explain/everyone.json").write_text("{}")
    assert main(["--root", str(root), "page"]) == 2
    broken = copy.deepcopy(json.loads((root / "docs/explain/map.json").read_text(encoding="utf-8")))
    del broken["parts"][0]["evidence"]
    (root / "docs/explain/everyone.json").unlink()
    (root / "docs/explain/map.json").write_text(json.dumps(broken))
    assert main(["--root", str(root), "page"]) == 2 and "run check" in capsys.readouterr().out


def test_an_unusable_map_makes_no_page(repository) -> None:
    root = repository()
    (root / "docs/explain").mkdir(parents=True)
    (root / "docs/explain/map.json").write_text(json.dumps({"purpose": {}, **{key: value for key, value in answer().items() if key != "purpose"}}))
    assert main(["--root", str(root), "page"]) == 1 and not (root / "docs/explain/README.md").exists()
