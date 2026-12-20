import pytest

from vdlc.vault import load_film, resolve_link

FILM = "films/001-walter-dad"


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_load_film_sorts_scenes_and_indexes_cards(vault):
    film = load_film(vault / FILM)
    orders = [s.order for s in film.scenes]
    assert orders == sorted(s.order for s in film.scenes)
    assert film.cards["dad-v2"].type == "character"
    assert isinstance(film.canvas, dict)
    assert "nodes" in film.canvas


def test_load_film_canvas_absent_is_none(vault):
    film_path = vault / FILM
    (film_path / "story.canvas").unlink()
    film = load_film(film_path)
    assert film.canvas is None


def test_scene_body_sections(vault):
    _write(
        vault / FILM / "scenes/zz-test.md",
        "---\ntype: scene\nfilm: 001-walter-dad\nscene: \"ZZ\"\ntitle: Test\nlayer: reality\norder: 99\n"
        "character: \"\"\nprop: \"\"\nstyle: \"\"\nsketch: ../sketches/s1-dinner.jpg\nstatus: draft\n---\n\n"
        "# ZZ\n\n## Action\n\nAction text here.\n\n## Dialogue\n\nDialogue text here.\n\n## Ad slots\n\nAd text here.\n",
    )
    film = load_film(vault / FILM)
    scene = next(s for s in film.scenes if s.scene == "ZZ")
    assert "Action text here." in scene.action
    assert "Dialogue text here." in scene.dialogue
    assert "Ad text here." in scene.ad_slots


def test_character_prompt_text_from_first_quote(vault):
    _write(
        vault / "cards/characters/test-char.md",
        "---\ntype: character\nid: test-char\nface_refs: []\n---\n\n# Test\n\n"
        "## Prompt text (compiled into every shot)\n\n> A test character\n",
    )
    film = load_film(vault / FILM)
    assert film.cards["test-char"].prompt_text == "A test character"


def test_style_prompt_text_from_first_quote(vault):
    _write(
        vault / "cards/styles/test-style.md",
        "---\ntype: style\nid: test-style\naspect: \"9:16\"\n---\n\n# Test\n\n"
        "## Style tokens (compiled into every shot)\n\n> Ink test style\n",
    )
    film = load_film(vault / FILM)
    assert film.cards["test-style"].prompt_text == "Ink test style"


def test_prop_prompt_text_from_form_table(vault):
    _write(
        vault / "cards/props/test-prop.md",
        "---\ntype: prop\nid: test-prop\nrefs: []\n---\n\n# Test\n\n"
        "| Form | Where | Description |\n|---|---|---|\n| boxy | desk | test |\n",
    )
    film = load_film(vault / FILM)
    assert film.cards["test-prop"].prompt_text == "boxy | desk | test"


def test_resolve_link_returns_card_and_missing_raises(vault):
    film = load_film(vault / FILM)
    assert film.resolve_link("[[dad-v2]]").id == "dad-v2"
    assert resolve_link(film, "[[dad-v2]]").id == "dad-v2"
    with pytest.raises(KeyError):
        film.resolve_link("[[missing]]")


def test_load_film_missing_folder_raises_file_not_found(tmp_path):
    (tmp_path / "films").mkdir()
    with pytest.raises(FileNotFoundError) as exc:
        load_film(tmp_path / "films/missing")
    assert "not found" in str(exc.value)


def test_load_film_missing_scenes_raises_file_not_found(tmp_path):
    (tmp_path / "films/plain").mkdir(parents=True)
    with pytest.raises(FileNotFoundError) as exc:
        load_film(tmp_path / "films/plain")
    assert "scenes/" in str(exc.value)


def test_card_negative_terms_includes_first_quote(vault):
    film = load_film("films/001-walter-dad")
    assert film.cards["2p5d-ink"].negative_terms == ["text artifacts", "extra fingers", "logos", "watermark"]
