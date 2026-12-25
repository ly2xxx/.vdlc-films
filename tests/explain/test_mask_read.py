"""No key leaves the repository, and whole files are read by number of line."""

import os
import subprocess
from pathlib import Path

import pytest

from vdlc_explain.scan import FILES, HIDDEN, READ, ExplainInputError, files, mask, read


@pytest.mark.parametrize("name", [".env", ".env.production", "server.pem", "tls/private.key", "id_rsa", "id_ed25519.pub", "credentials.json", "credentials", ".npmrc", "secrets.yaml", "a/.netrc"])
def test_a_secret_file_is_never_listed_or_read(repository, name: str) -> None:
    root = repository({"a.py": "x = 1\n", name: "s3cret-value-1234\n"})
    assert files(root) == ["a.py"]
    with pytest.raises(ExplainInputError, match="not a file that may be read"):
        read(root, [name])


def test_a_link_leads_nowhere(repository, tmp_path: Path) -> None:
    (tmp_path / "outside.txt").write_text("a neighbour's diary")
    root = repository({"a.py": "x = 1\n"})
    os.symlink(tmp_path / "outside.txt", root / "diary.txt")
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    assert files(root) == ["a.py"]
    (root / "a.py").unlink()
    os.symlink(tmp_path / "outside.txt", root / "a.py")   # tracked as a file, changed into a link afterwards
    assert files(root) == []
    for path in ("diary.txt", "a.py", "../outside.txt", str(tmp_path / "outside.txt")):
        with pytest.raises(ExplainInputError, match="not a file that may be read"):
            read(root, [path])


@pytest.mark.parametrize("text", [
    "sk-proj-abcdEFGH1234ijklMNOP5678", "ghp_" + "a1B2" * 9, "github_pat_" + "a1B2" * 9, "AKIA" + "ABCD1234EFGH5678", "AIza" + "a1B2" * 9, "xoxb-123456789012-abcdef",
    "eyJhbGciOiJIUzI1.eyJzdWIiOiIx.c2lnbmF0dXJl", "-----BEGIN RSA PRIVATE KEY-----\nabc\n-----END RSA PRIVATE KEY-----", "-----BEGIN PRIVATE KEY-----\nabc\ndef",
    "aB3dE5gH7jK9mN1pQ3sT5vW7xY9zA1bC3dE5fG7hJ9k"])
def test_a_key_is_hidden_wherever_it_stands(text: str) -> None:
    assert mask(f"before {text} after").startswith(f"before {HIDDEN}") and text[8:20] not in mask(f"before {text}")


@pytest.mark.parametrize(("line", "shown"), [
    ('password = "correct-Horse7"', f'password = "{HIDDEN}"'), ("API_KEY: 9f8e7d6c5b4a", f"API_KEY: {HIDDEN}"), ('{"clientSecret": "9f8e7d6c5b"}', f'{{"clientSecret": "{HIDDEN}"}}'),
    ("DATABASE=postgres://app:hunter2@db/x", f"DATABASE=postgres://app:{HIDDEN}@db/x"), ("access_token='abc123DEF456'", f"access_token='{HIDDEN}'")])
def test_a_password_is_hidden_and_its_name_stays(line: str, shown: str) -> None:
    assert mask(line) == shown


def test_a_reading_has_numbers_and_keeps_the_order(repository) -> None:
    text = read(repository(), ["web/server.js", "store/orders.py", "web/server.js"])
    assert text.count("=== ") == 2 and text.index("=== web/server.js") < text.index("=== store/orders.py")
    assert '5:     if order["hour"] >= 10:' in text


def test_a_reading_is_cut_to_its_size(repository) -> None:
    tree = {f"f{n}.txt": ("line of a long file\n" * 2000) for n in range(FILES + 1)} | {"small.txt": "all of it\n"}
    root = repository(tree)
    text = read(root, [f"f{n}.txt" for n in range(3)] + ["small.txt"])
    assert len(text) <= READ and text.count("(cut here: the file has 2000 lines)") == 3 and "1: all of it" in text and len(text) > READ * 0.95
    assert read(root, [f"f{n}.txt" for n in range(FILES + 1)]).count("=== ") == FILES


def test_a_strange_name_does_no_harm(repository) -> None:
    root = repository({"a b'$(touch x)`;ü.py": "x = 1\n", "new\nline.py": "x = 1\n"})
    assert files(root) == ["a b'$(touch x)`;ü.py"] and "1: x = 1" in read(root, files(root))


@pytest.mark.parametrize("line", [
    "OLLAMA_API_KEY: ${{ secrets.OLLAMA_API_KEY }}", "token = get_token(user)", "password: string", 'key = os.environ["OLLAMA_API_KEY"]', "tokens = timing.tokens(sentence)",
    'token = "OLLAMA_API_KEY"', "uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262", 'placeholder="your password here"', "def test_a_very_long_name_that_says_what_it_checks_in_2_ways():",
    "secrets:\n  T212_READ_KEY: ${{ secrets.T212_READ_KEY }}", 'TOKEN = "https://oauth2.example.org/token"',
    "the secret: nobody reads the manual", "https://example.org/a/path/that/goes/on/and/on/without/an/end/at/all"])
def test_ordinary_code_stays_as_it_is(line: str) -> None:
    assert mask(line) == line
