import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
WORKFLOW = (ROOT / ".github/workflows/vdlc-github-book.yml").read_text(encoding="utf-8")

HEADINGS = ["The skills", "How they connect", "From a page to a film", "From a repository to a guide", "What it does", "Engine and content repositories", "One-time setup", "Run it", "Sketch draft",
            "Quality control", "Outputs", "Cartoon", "Exit codes and costs", "Obsidian vault", "Licence"]


def _section(heading: str) -> str:
    match = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", README, re.M | re.S)
    assert match, heading
    return match.group(1)


def test_h2_headings_in_order():
    assert re.findall(r"^## (.+)$", README, re.M) == HEADINGS


def test_stage_display_names():
    section = _section("What it does")
    for name in ["1 · Canvas from the sketch", "2 · Ollama writes the script", "3 · Reference sheets",
                 "4 · Scene pictures + consistency check", "5 · Book PDF", "6 · ⏸ Quality control",
                 "7 · Silent animatic", "8 · ✋ Open the pull request"]:
        assert name in section
        assert f"name: {name}" in WORKFLOW


def test_setup_mentions_secrets_environment_setting_and_label():
    section = _section("One-time setup")
    assert "`OLLAMA_API_KEY`: required" in section
    assert "`GEMINI_API_KEY`: optional" in section
    assert "`vdlc-review`" in section and "Required reviewers" in section
    assert "Allow GitHub Actions to create and approve" in section
    assert "**Label** `vdlc`" in section


def test_setup_lists_every_vdlc_variable_and_default():
    section = _section("One-time setup")
    names = set(re.findall(r"\bVDLC_[A-Z_]+\b", WORKFLOW))
    assert names
    for name in names:
        assert f"`{name}`" in section
    for name, default in [("VDLC_IMAGE_BACKEND", "auto"), ("VDLC_TEXT_MODEL", "deepseek-v4.1-flash:cloud"),
                          ("VDLC_VISION_MODEL", "qwen3-vl:235b-cloud"),
                          ("VDLC_IMAGE_MODEL", "gemini-nano-banana-2.1"), ("VDLC_MAX_IMAGES", "40"),
                          ("VDLC_QC_MINUTES", "60")]:
        assert re.search(rf"\| `{name}` \| `{re.escape(default)}` \|", section), name


def test_run_it_documents_inputs_issue_and_local_command():
    section = _section("Run it")
    assert "`film` (required string)" in section
    assert "`start` (choice `auto`, `canvas`, `script`, `refs`, `pictures`, `book`" in section
    assert "`force` (boolean, default `false`)" in section
    assert "`image_backend` (choice `auto`, `gemini`, `sketch`; default `auto`)" in section
    assert "labelled `vdlc`" in section and "film: 001-walter-dad" in section
    assert "image_backend: sketch" in section
    assert "python -m vdlc <command> films/<film>" in section


def test_sketch_draft_explains_no_key_behavior():
    section = _section("Sketch draft")
    assert "Without `GEMINI_API_KEY`, the `auto` backend becomes a **sketch draft**" in section
    assert "no Gemini or Ollama calls" in section
    assert "`VDLC_MAX_IMAGES`" in section
    assert "Image backend: sketch draft" in section and "(sketch draft)" in section


def test_outputs_lists_committed_and_excluded():
    section = _section("Outputs")
    for path in ["films/<film>/book/script.json", "films/<film>/book/checks.json",
                 "films/<film>/book/pictures/<panel>.jpg", "films/<film>/book/book.json",
                 "films/<film>/book/<story-name>.pdf", "cards/refs/*.jpg"]:
        assert f"`{path}`" in section
    assert "`films/<film>/book/book.pdf`" not in section
    for pattern in ["*.png", "*.mp4", "*.mov", "*.wav"]:
        assert f"`{pattern}`" in section
        assert pattern in (ROOT / ".gitignore").read_text(encoding="utf-8")


def test_wrong_no_full_size_sentence_absent():
    assert "No video, audio or full-size images go in git" not in README


def test_exit_codes_and_costs():
    section = _section("Exit codes and costs")
    for code in ["`0`", "`1`", "`2`"]:
        assert code in section
    assert "`VDLC_MAX_IMAGES`" in section and "Gemini image generations" in section


def test_obsidian_vault():
    section = _section("Obsidian vault")
    assert "Open the content repository folder as a vault" in section
    assert "`cards/`" in section and "`films/" in section


def test_engine_and_content_section():
    section = _section("Engine and content repositories")
    assert "templates/vdlc-book.yml" in section
    assert "`engine_ref`" in section and "secrets: inherit" in section
    assert "content" in _section("One-time setup")
    assert (ROOT / "templates/vdlc-book.yml").exists()


def test_engine_holds_no_studio_content():
    assert not (ROOT / "films").exists() and not (ROOT / "cards").exists()
    assert (ROOT / "tests/fixtures/studio/films/001-walter-dad/story.canvas").exists()
    assert "tests/fixtures/studio/" in _section("Obsidian vault")


def test_workflow_header_lists_qc_minutes():
    header = WORKFLOW.split("\njobs:", 1)[0]
    assert "VDLC_QC_MINUTES" in header


def test_quality_control_section():
    section = _section("Quality control")
    assert "vdlc/<film>" in section
    assert "films/<film>/book/qc.md" in section
    assert "`VDLC_QC_MINUTES`" in section
    assert "0" in section and "300" in section and "60" in section
    assert "# Quality control: <film>" in section
    assert "Verdict: ready" in section
    assert "Verdict: needs author" in section
    assert "## Changes made" in section
    assert "## Findings for the author" in section
    assert "Not quality-checked: no qc.md arrived within" in section
    assert "Quality control skipped (VDLC_QC_MINUTES=0)." in section


def test_quality_control_mentions_book_layout_warnings():
    section = _section("Quality control")
    assert "`panel <id> layout` warn rows" in section


def test_quality_control_mentions_narration_planning_notes():
    section = _section("Quality control")
    assert "planning notes" in section
    assert "asks Ollama to rewrite up to twice" in section
    assert "narration is checked" in section


def test_quality_control_mentions_author_questions():
    section = _section("Quality control")
    assert "**Author questions**" in section
    assert "films/<film>/questions.md" in section


def test_quality_control_mentions_answering_questions():
    section = _section("Quality control")
    assert "**Answering questions**" in section
    assert "questions.md" in section
    assert "Status: applied" in section


def test_author_questions_mentions_equal_lines_share_one_question():
    assert "Equal lines in one scene share one question" in _section("Quality control")



def test_quality_control_mentions_character_kit():
    section = _section("Quality control")
    assert "**Character kit**" in section
    assert "cards/kit/<card-id>.svg" in section
    assert "Cast page" in section


def test_outputs_lists_shot_plan():
    section = _section("Outputs")
    assert "films/<film>/book/shots.json" in section
    assert "python -m vdlc shots films/<film>" in section


def test_what_it_does_names_silent_animatic():
    section = _section("What it does")
    assert "silent animatic" in section.lower()
    assert "`animatic` run artifact" in section
    assert "7 · ✋ Open the pull request" not in README


def test_outputs_lists_animatic():
    section = _section("Outputs")
    assert "`films/<film>/book/<story-name>-animatic.mp4`" in section
    assert "run artifact" in section and "never committed" in section


def test_local_commands_list_shots_and_animatic():
    section = _section("Run it")
    for command in ("questions", "answers", "shots", "animatic"):
        assert f"`{command}`" in section
    assert "ffmpeg" in section


def _paragraph(label: str) -> str:
    match = re.search(rf"\*\*{label}\*\*(.*?)(?=\n\n|\Z)", _section("Quality control"), re.S)
    assert match, label
    return match.group(1)


def test_quality_control_author_questions_are_optional_and_header_not_asked():
    paragraph = _paragraph("Author questions")
    for phrase in ("optional", "never block the run", "[guess: …]", "not asked"):
        assert phrase in paragraph


def test_quality_control_answering_questions_mentions_skip():
    paragraph = _paragraph("Answering questions")
    assert "`skip` closes a question without changing anything" in paragraph
    assert "`Status: skipped`" in paragraph


SKILLS = ("vdlc-github-setup", "vdlc-github-book", "vdlc-github-cartoon", "vdlc-github-show", "vdlc-github-explain")


def test_skills_section_names_every_skill() -> None:
    section = _section("The skills")
    assert set(re.findall(r"vdlc-github-[a-z]+", section)) == set(SKILLS)
    assert "/plugin install vdlc-github@vdlc" in section


def test_skills_table_lists_exactly_these_skills() -> None:
    rows = [line for line in _section("The skills").splitlines() if line.startswith("|") and "vdlc-github-" in line]
    assert [re.findall(r"vdlc-github-[a-z]+", row) for row in rows] == [[skill] for skill in SKILLS]


def test_skills_paragraphs_have_four_lead_ins() -> None:
    parts = re.split(r"^\*\*`(vdlc-github-[a-z]+)`\*\*", _section("The skills"), flags=re.M)
    assert parts[1::2] == list(SKILLS)
    for skill, paragraph in zip(SKILLS, parts[2::2]):
        for lead in ("When to use:", "What to say:", "What it gives back:", "What only a person decides:"):
            assert paragraph.count(f"- **{lead}**") == 1, (skill, lead)


def test_a_show_needs_no_book_and_no_cartoon() -> None:
    assert "need neither a book nor a cartoon" in _section("The skills")


def test_how_they_connect_has_one_mermaid_diagram_naming_everything() -> None:
    section = _section("How they connect")
    assert section.count("```mermaid") == 1
    diagram = section.split("```mermaid", 1)[1].split("```", 1)[0]
    for name in (*SKILLS, "vdlc-github-book.yml", "vdlc-github-cartoon.yml", "vdlc", "studio", "-->"):
        assert name in diagram, name
    rows = dict(re.findall(r"subgraph row(\w+)\[.*?\]\n(.*?)\n    end", diagram, re.S))
    assert set(rows) == {"book", "cartoon", "show", "explain"}
    for name, row in rows.items():   # skill, workflow in the studio, engine, pull request
        assert f"<b>vdlc-github-{name}</b>" in row and ("in your repository" if name == "explain" else "in your studio") in row and "pull request" in row and row.count("-->") == 3, name
    assert "rowbook ==>" in diagram
    for name in ("book", "cartoon", "explain"):
        assert f"vdlc-{name}.yml" in rows[name] and (ROOT / f"templates/vdlc-{name}.yml").exists()


def test_from_page_to_film_names_every_skill() -> None:
    section = _section("From a page to a film")
    for skill in SKILLS[:4]:
        assert f"`{skill}`" in section, skill


def test_from_a_repository_to_a_guide() -> None:
    section = _section("From a repository to a guide")
    for word in ("`vdlc-github-setup`", "`vdlc-github-explain`", "vdlc-explain.yml", "Ollama Cloud", "/map", "/line 3 drop", "/lines", "/film", "docs/explain/README.md"):
        assert word in section, word


def test_cartoon_section_links_the_cartoon_doc() -> None:
    assert "(docs/vdlc-cartoon.md)" in _section("Cartoon") and (ROOT / "docs/vdlc-cartoon.md").exists()


def test_the_cartoon_section_follows_the_workflow_and_the_commands() -> None:
    section = _section("Cartoon")
    workflow = (ROOT / ".github/workflows/vdlc-github-cartoon.yml").read_text(encoding="utf-8")
    for name in re.findall(r"^    name: (\d · .+)$", workflow, re.M):
        assert f"**{name}**" in section, name
    commands = (ROOT / "vdlc_cartoon/__main__.py").read_text(encoding="utf-8")
    for command in ("cast", "lines", "acting", "voices", "sound", "film"):
        assert f"`{command}`" in section and f'"{command}"' in commands, command
    for reply in ("/line", "/acting", "/film"):
        assert f"`{reply}`" in section
    assert "requirements-cartoon.txt" in section and (ROOT / "requirements-cartoon.txt").exists()
