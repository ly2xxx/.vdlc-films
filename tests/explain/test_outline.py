"""The outline: what a newcomer would look for, in a size that always fits."""

import pytest

from vdlc_explain.scan import HIDDEN, OUTLINE, ExplainInputError, outline, read


def test_the_outline_says_what_a_newcomer_would_look_for(repository) -> None:
    text = outline(repository())
    for part in ("Order lunch for the office before ten.", "store/ 1 files", '"start": "node web/server.js"', "Tests; starts on push; jobs: Unit tests",
                 "web/server.js (6 lines): Takes an order from the web page. | has: express, takeOrder",
                 "store/orders.py (8 lines): Keeps every order until the kitchen has cooked it. | has: save"):
        assert part in text, part
    assert "5.0.0" not in text and "package-lock" not in text
    order = [text.index(f"\n{path} (") for path in ("web/server.js", "store/orders.py", "tests/test_orders.py")]
    assert order == sorted(order)


@pytest.mark.parametrize(("kind", "tree", "parts"), [
    ("library", {"pyproject.toml": '[project]\nname = "roman"\n', "src/roman/__init__.py": '"""Roman numerals."""\n\nclass Numeral:\n    pass\n\nasync def parse(text):\n    pass\n'},
     ('name = "roman"', "Roman numerals. | has: Numeral, parse")),
    ("workflows only", {".github/workflows/a.yml": "name: Nightly\non:\n  schedule:\n    - cron: '1 1 * * *'\njobs:\n  go:\n    uses: o/r/.github/workflows/x.yml@v1\n"},
     ("Nightly; starts on schedule; jobs: go (runs o/r/.github/workflows/x.yml@v1)",)),
    ("documents only", {"guide/one.md": "# First steps\n\n## Tea\n"}, ("guide/one.md (4 lines): First steps | has: First steps, Tea",)),
    ("a broken workflow", {".github/workflows/a.yml": "jobs: [\n", "b.go": "package b\n\nfunc main() {}\nfunc (s *S) Run() {}\n"}, ("b.go (5 lines) | has: main, Run",))])
def test_other_kinds_of_repository(repository, kind: str, tree: dict, parts: tuple) -> None:
    text = outline(repository(tree))
    assert all(part in text for part in parts), text


def test_the_outline_always_fits_and_counts_what_is_cut(repository) -> None:
    tree = {f"src/part{n:03}/thing{n}.py": f'"""Does thing {n}. {"And more. " * 30}"""\n' + "".join(f"def f{k}(): pass\n" for k in range(80)) for n in range(400)}
    text = outline(repository({"README.md": "word " * 20_000, **tree}))
    assert len(text) <= OUTLINE and "(the rest of the README is cut)" in text and "more files are not shown)" in text
    shown = text.count("\nsrc/part") - text.count(" files\n") + text.count("src/ 400 files")
    assert 50 < text.count(" lines):") < 400 and shown


def test_the_tenth_episode_is_only_counted(repository) -> None:
    text = outline(repository({"app.py": "x = 1\n", **{f"episodes/{n}/story.md": f"# Story {n}\n" for n in range(9)}}))
    assert text.count("/story.md (") == 3 and "(6 more files are not shown)" in text and "episodes/ 9 files" in text


def test_a_focus_puts_one_folder_first(repository) -> None:
    root = repository({"README.md": "# All\n", "a/app.py": "x = 1\n", "b/app.py": "y = 1\n", "b/README.md": "# Only B\n"})
    text = outline(root, "./b/")
    assert text.startswith("Only the folder b is to be explained") and text.index("# Only B") < text.index("# All") and text.index("b/app.py (") < text.index("a/app.py (")
    for wrong in ("c", "../a", "a/app.py"):
        with pytest.raises(ExplainInputError, match="no folder"):
            outline(root, wrong)


def test_no_key_reaches_the_outline_or_a_reading(repository) -> None:
    key = "ghp_" + "a1B2" * 9
    root = repository({"README.md": f"Use {key} to log in.\n", "app.py": f'"""The key is {key}."""\nTOKEN = "{key}"\n'})
    assert key not in outline(root) and key not in read(root, ["README.md", "app.py"]) and HIDDEN in outline(root)


def test_an_empty_repository_has_no_outline(repository) -> None:
    assert outline(repository({})) == ""


def test_a_secret_file_is_not_even_named(repository) -> None:
    text = outline(repository({"a.py": "x = 1\n", "deploy.pem": "s3cret-value-1234\n"}))
    assert "a.py" in text and "s3cret" not in text and "deploy" not in text
