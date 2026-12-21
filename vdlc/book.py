"""Build book/<story-name>.pdf and book/book.json for a film."""

import io
import json
import re
import unicodedata
from math import ceil
from pathlib import Path
from typing import Any

import yaml
from reportlab.graphics import renderPDF
from reportlab.graphics.shapes import Drawing
from reportlab.lib.pagesizes import A5
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas
from svglib.svglib import svg2rlg

from vdlc.config import load_config, resolve_backend
from vdlc.kit import kit_path, svg_problems
from vdlc.layout import Box, layout_problems, text_line_box
from vdlc.lint import planning_notes
from vdlc.refs import selected_ids
from vdlc.report import Report
from vdlc.script import has_han
from vdlc.vault import _read_front_matter

DIALOGUE_KEYS = {"speaker", "line", "gloss"}
# Space from the caption box to the first dialogue baseline on an illustrated page.
CAPTION_DIALOGUE_GAP = 18


def book_slug(title: str, fallback: str) -> str:
    ascii_title = (
        unicodedata.normalize("NFKD", title)
        .encode("ascii", "ignore")
        .decode("ascii")
    )
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_title.lower()).strip("-")
    return slug[:60].strip("-") or fallback


class BookInputError(ValueError):
    pass


def _read_script(film_path: Path) -> dict[str, Any]:
    path = film_path / "book" / "script.json"
    if not path.is_file():
        raise BookInputError(f"missing {path}; run the script stage first")
    try:
        script = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BookInputError(f"cannot read {path}: {exc}") from None
    if not isinstance(script, dict) or not isinstance(script.get("scenes"), list):
        raise BookInputError(f"{path} has no scenes list")
    if not isinstance(script.get("title"), str) or not isinstance(script.get("logline"), str):
        raise BookInputError(f"{path} title and logline must be text")
    for scene in script["scenes"]:
        if not isinstance(scene, dict) or not isinstance(scene.get("panels"), list):
            raise BookInputError(f"{path}: each scene needs a panels list")
        for panel in scene["panels"]:
            if not isinstance(panel, dict) or not isinstance(panel.get("id"), str) or not panel["id"]:
                raise BookInputError(f"{path}: each panel needs a non-empty id")
            if not isinstance(panel.get("narration"), str) or not isinstance(panel.get("shot"), str):
                raise BookInputError(f"{path}: panel {panel['id']} narration and shot must be text")
            dialogue = panel.get("dialogue")
            if not isinstance(dialogue, list) or not all(
                isinstance(item, dict) and set(item) == DIALOGUE_KEYS for item in dialogue
            ):
                raise BookInputError(f"{path}: panel {panel['id']} dialogue items need speaker, line, gloss")
    return script


def _read_checks(film_path: Path) -> dict[str, Any]:
    path = film_path / "book" / "checks.json"
    if not path.exists():
        return {}
    try:
        checks = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BookInputError(f"cannot read {path}: {exc}") from None
    if not isinstance(checks, dict):
        raise BookInputError(f"{path} must be a JSON object")
    return checks


def _scene_id(scene: dict[str, Any]) -> str:
    value = scene.get("scene", scene.get("id"))
    if not isinstance(value, str) or not value:
        raise BookInputError("script scene has no scene id")
    return value


def _picture_repo_path(film_name: str, panel_id: str) -> str:
    return f"films/{film_name}/book/pictures/{panel_id}.jpg"


def _picture_target(film_path: Path, panel_id: str) -> Path:
    return film_path / "book" / "pictures" / f"{panel_id}.jpg"


ILLUSTRATION_MAX_BYTES = 1_000_000


def _illustration_target(film_path: Path, panel_id: str) -> Path:
    return film_path / "book" / "illustrations" / f"{panel_id}.svg"


def _illustration_repo_path(film_name: str, panel_id: str) -> str:
    return f"films/{film_name}/book/illustrations/{panel_id}.svg"


def _load_illustration(path: Path) -> Drawing | None:
    try:
        if path.stat().st_size > ILLUSTRATION_MAX_BYTES:
            return None
        drawing = svg2rlg(str(path))
        if drawing is None or drawing.width <= 0 or drawing.height <= 0:
            return None
        return drawing
    except Exception:
        return None


def _build_pages(script: dict[str, Any], checks: dict[str, Any], film_name: str) -> list[dict[str, Any]]:
    pages: list[dict[str, Any]] = []
    page_no = 1
    for scene in script["scenes"]:
        scene_id = _scene_id(scene)
        for panel in scene["panels"]:
            page_no += 1
            panel_id = panel["id"]
            pages.append({
                "page": page_no,
                "panel": panel_id,
                "scene": scene_id,
                "layer": scene.get("layer"),
                "picture": _picture_repo_path(film_name, panel_id),
                "illustration": None,
                "narration": panel["narration"],
                "dialogue": panel["dialogue"],
                "shot": panel["shot"],
                "check": checks.get(panel_id),
            })
    return pages


def _check_backend(check: Any) -> str:
    if isinstance(check, dict) and isinstance(check.get("backend"), str):
        return check["backend"]
    return "gemini"


def _manifest_backend(script: dict[str, Any], checks: dict[str, Any]) -> str:
    backends = [
        "gemini" if _check_backend(checks.get(panel["id"])) == "existing"
        else _check_backend(checks.get(panel["id"]))
        for scene in script["scenes"]
        for panel in scene["panels"]
    ]
    if not backends or all(b == "gemini" for b in backends):
        return "gemini"
    if all(b == "sketch" for b in backends):
        return "sketch"
    return "mixed"


def _check_ok(check: Any) -> bool:
    return isinstance(check, dict) and check.get("passed") is True


def _font_for(text: str, italic: bool = False) -> str:
    if has_han(text):
        return "STSong-Light"
    return "Helvetica-Oblique" if italic else "Helvetica"


def _fit_size(image_width: float, image_height: float, max_width: float, max_height: float) -> tuple[float, float]:
    scale = min(max_width / image_width, max_height / image_height)
    return image_width * scale, image_height * scale


def _split_word(word: str, font_name: str, font_size: float, max_width: float) -> list[str]:
    chunks: list[str] = []
    chunk = ""
    for ch in word:
        if chunk and stringWidth(chunk + ch, font_name, font_size) > max_width:
            chunks.append(chunk)
            chunk = ch
        else:
            chunk += ch
    if chunk:
        chunks.append(chunk)
    return chunks


def _wrap(text: str, font_name: str, font_size: float, max_width: float) -> list[str]:
    if not text:
        return [""]
    lines: list[str] = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split(" "):
            candidate = f"{line} {word}" if line else word
            if stringWidth(candidate, font_name, font_size) <= max_width:
                line = candidate
                continue
            if line:
                lines.append(line)
            if stringWidth(word, font_name, font_size) <= max_width:
                line = word
            else:
                pieces = _split_word(word, font_name, font_size, max_width)
                lines.extend(pieces[:-1])
                line = pieces[-1] if pieces else ""
        lines.append(line)
    return lines


def _draw_text(
    c: canvas.Canvas,
    text: str,
    x: float,
    y: float,
    font_size: float = 11,
    italic: bool = False,
    max_width: float = 348,
    leading: float = 14,
    boxes: list | None = None,
    label: str = "text",
) -> float:
    font_name = _font_for(text, italic)
    c.setFont(font_name, font_size)
    for line in _wrap(text, font_name, font_size, max_width):
        c.drawString(x, y, line)
        if boxes is not None:
            box = text_line_box(label, line, x, y, font_name, font_size)
            if box is not None:
                boxes.append(box)
        y -= leading
    return y


def _write_pdf(title: str, logline: str, manifest: dict[str, Any], film_path: Path,
               problems: list | None = None) -> tuple[bytes, list[str]]:
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A5, pageCompression=0)
    width, height = A5
    margin = 36
    text_width = width - 2 * margin
    overflow: list[str] = []
    page_boxes: list[Box] = []

    def draw_checked(page_label: str, text: str, x: float, y: float, font_size: float = 11,
                     italic: bool = False, leading: float = 14, max_width: float = text_width,
                     label: str = "text") -> float:
        y_after = _draw_text(c, text, x, y, font_size=font_size, italic=italic, max_width=max_width,
                             leading=leading, boxes=page_boxes, label=label)
        # _draw_text returns one leading below its last baseline.
        if y_after + leading < margin and page_label not in overflow:
            overflow.append(page_label)
        return y_after

    def finish_page(page_label: str) -> None:
        # Check the page's boxes, then start the next page with an empty list.
        if problems is not None:
            for text in layout_problems(page_boxes):
                problems.append((page_label, text))
        page_boxes.clear()
        c.showPage()

    # Each block starts below the y the previous block returned, never at a fixed height.
    y = draw_checked("title", title, margin, height - 120, font_size=24, leading=28, label="title")
    y = draw_checked("title", logline, margin, y - 10, font_size=12, leading=15, label="logline")
    if manifest.get("backend", "gemini") != "gemini":
        draw_checked("title", "Sketch draft: pictures are the notebook sketches", margin, y - 12,
                     font_size=11, leading=14, label="draft line")
    finish_page("title")
    root = film_path.parent.parent
    cast = _problem_free_cast(manifest, root)
    if cast:
        names = _card_names(root)
        cell_w = (width - 2 * margin) / 2
        cell_h = (height - 100) / 3
        for start in range(0, len(cast), CAST_PER_PAGE):
            draw_checked("cast", "Cast", margin, height - 56, font_size=18, leading=22, label="cast heading")
            for index, entry in enumerate(cast[start:start + CAST_PER_PAGE]):
                x = margin + (index % 2) * cell_w
                y_cell = height - 76 - (index // 2 + 1) * cell_h
                drawing = _load_illustration(root / entry["kit"])
                if drawing is not None:
                    s = min((cell_w - 8) / drawing.width, (cell_h - 24) / drawing.height)
                    drawing.scale(s, s)
                    drawing.width *= s
                    drawing.height *= s
                    dx = x + (cell_w - drawing.width) / 2
                    dy = y_cell + 20 + (cell_h - 24 - drawing.height) / 2
                    renderPDF.draw(drawing, c, dx, dy)
                    page_boxes.append(Box("picture", "kit", dx, dy, dx + drawing.width, dy + drawing.height))
                label = names.get(entry["card"]) or entry["card"]
                font = _font_for(label)
                c.setFont(font, 9)
                c.drawCentredString(x + cell_w / 2, y_cell + 6, label)
                box = text_line_box("cast name", label, x + (cell_w - stringWidth(label, font, 9)) / 2,
                                    y_cell + 6, font, 9)
                if box is not None:
                    page_boxes.append(box)
            finish_page("cast")
    for page in manifest["pages"]:
        label = str(page["panel"])
        picture_path = film_path / "book" / "pictures" / f"{page['panel']}.jpg"
        illustration = None
        if page.get("illustration"):
            illustration = _load_illustration(_illustration_target(film_path, page["panel"]))
        y = height - margin
        if illustration is not None:
            # Comic layout: sketch on top, the illustration below it, narration in a caption box.
            if picture_path.is_file():
                img = ImageReader(str(picture_path))
                iw, ih = img.getSize()
                draw_w, draw_h = _fit_size(iw, ih, text_width, 140)
                c.drawImage(img, (width - draw_w) / 2, y - draw_h, width=draw_w, height=draw_h,
                            preserveAspectRatio=True, mask="auto")
                page_boxes.append(Box("picture", "picture", (width - draw_w) / 2, y - draw_h,
                                      (width - draw_w) / 2 + draw_w, y))
                y = y - draw_h - 10
            d = illustration
            s = min(text_width / d.width, 220 / d.height)
            d.scale(s, s)
            d.width *= s
            d.height *= s
            renderPDF.draw(d, c, (width - d.width) / 2, y - d.height)
            page_boxes.append(Box("illustration", "illustration", (width - d.width) / 2, y - d.height,
                                  (width - d.width) / 2 + d.width, y))
            y = y - d.height - 12
            lines = _wrap(page["narration"], _font_for(page["narration"]), 11, text_width)
            box_h = len(lines) * 14 + 12
            c.setFillColorRGB(1, 1, 1)
            c.setStrokeColorRGB(0, 0, 0)
            c.setLineWidth(0.75)
            c.rect(margin - 4, y - box_h, text_width + 8, box_h, stroke=1, fill=1)
            page_boxes.append(Box("caption", "caption", margin - 4, y - box_h, margin - 4 + text_width + 8, y))
            c.setFillColorRGB(0, 0, 0)
            draw_checked(label, page["narration"], margin, y - 16, font_size=11, leading=14, label="narration")
            y = y - box_h - CAPTION_DIALOGUE_GAP
        else:
            if picture_path.is_file():
                img = ImageReader(str(picture_path))
                iw, ih = img.getSize()
                draw_w, draw_h = _fit_size(iw, ih, text_width, 300)
                c.drawImage(img, (width - draw_w) / 2, y - draw_h, width=draw_w, height=draw_h,
                            preserveAspectRatio=True, mask="auto")
                page_boxes.append(Box("picture", "picture", (width - draw_w) / 2, y - draw_h,
                                      (width - draw_w) / 2 + draw_w, y))
                y = y - draw_h - 18
            y = draw_checked(label, page["narration"], margin, y, font_size=11, leading=14, label="narration")
            y -= 4
        for item in page["dialogue"]:
            speaker = item.get("speaker", "")
            line = item.get("line", "")
            gloss = item.get("gloss", "")
            y = draw_checked(label, f"{speaker}: {line}", margin, y, font_size=11, leading=14,
                             label="dialogue")
            if gloss:
                y = draw_checked(label, gloss, margin + 12, y, font_size=10, italic=True, leading=13,
                                 max_width=text_width - 12, label="gloss")
        finish_page(label)
    c.save()
    return buffer.getvalue(), overflow


def _previous_pdf_name(json_path: Path) -> str | None:
    """The PDF file name the existing book.json names, or None when it names none."""
    if not json_path.is_file():
        return None
    try:
        previous = json.loads(json_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(previous, dict):
        return None
    name = previous.get("pdf")
    # Only a plain PDF file name inside book/ counts: never a path that leaves the folder.
    if isinstance(name, str) and name.endswith(".pdf") and Path(name).name == name and name not in (".", ".."):
        return name
    return None


CAST_PER_PAGE = 6


def _problem_free_cast(manifest: dict[str, Any], root: Path) -> list[dict[str, Any]]:
    """The cast entries whose kit exists and has no problems, in manifest order."""
    return [entry for entry in manifest.get("cast") or []
            if entry.get("kit") and not svg_problems(root / entry["kit"])]


def _cast_page_count(manifest: dict[str, Any], root: Path) -> int:
    return ceil(len(_problem_free_cast(manifest, root)) / CAST_PER_PAGE)


def _card_names(root: Path) -> dict[str, str]:
    """Card id to its front-matter name, for every card under cards/ that has both."""
    names: dict[str, str] = {}
    for path in sorted((root / "cards").glob("**/*.md")):
        try:
            meta, _ = _read_front_matter(path)
        except (OSError, UnicodeDecodeError, yaml.YAMLError):
            continue
        card_id, name = meta.get("id"), meta.get("name")
        if isinstance(card_id, str) and isinstance(name, str) and name.strip():
            names[card_id] = name.strip()
    return names


def _cast_entries(film_path: str | Path, script: dict[str, Any]) -> list[dict[str, Any]]:
    """Every character, then every prop, the script uses, with its kit's repo path or None."""
    root = Path(film_path).parent.parent
    character_ids, prop_ids = selected_ids(script)
    return [
        {"card": card_id, "kit": f"cards/kit/{card_id}.svg" if kit_path(root, card_id).is_file() else None}
        for card_id in character_ids + prop_ids
    ]


def _cast_rows(report: Report, cast: list[dict[str, Any]], root: Path) -> None:
    have_kit = [entry for entry in cast if entry["kit"] is not None]
    missing = [entry["card"] for entry in cast if entry["kit"] is None]
    note = f"{len(have_kit)} of {len(cast)} cards have a kit"
    if missing:
        note += "; missing: " + ", ".join(missing)
    report.add("ok", "cast", note)
    for entry in have_kit:
        for problem in svg_problems(root / entry["kit"]):
            report.add("warn", f"card {entry['card']} kit", problem)


def _layout_item(label: str) -> str:
    if label in ("title", "cast"):
        return f"{label} page layout"
    return f"panel {label} layout"


def book_film(film_path: str | Path, force: bool = False, allow_failed: bool = False) -> tuple[Report, bool]:
    film = Path(film_path)
    resolve_backend(load_config())
    report = Report(f"VDLC book: {film_path}")
    script = _read_script(film)
    book_dir = film / "book"
    new_name = f"{book_slug(script['title'], film.name)}.pdf"
    pdf_path = book_dir / new_name
    json_path = book_dir / "book.json"
    previous_pdf_name = _previous_pdf_name(json_path)
    if not force and previous_pdf_name == new_name and pdf_path.is_file():
        report.add("ok", "exists", f"{new_name} and book.json already exist")
        return report, True
    checks = _read_checks(film)
    pages = _build_pages(script, checks, film.name)
    status = "warn" if allow_failed else "fail"
    blocked = False
    for page in pages:
        if not _picture_target(film, page["panel"]).is_file():
            report.add(status, f"panel {page['panel']} picture", f"missing {page['picture']}")
            blocked = True
        if not _check_ok(page["check"]):
            note = "missing check" if page["check"] is None else "check did not pass"
            report.add(status, f"panel {page['panel']} check", note)
            blocked = True
    if blocked and not allow_failed:
        return report, False
    illustrated = 0
    for page in pages:
        panel_id = page["panel"]
        target = _illustration_target(film, panel_id)
        if not target.is_file():
            continue
        if _load_illustration(target) is None:
            report.add("warn", f"panel {panel_id} illustration", "unreadable SVG, page drawn without it")
            continue
        page["illustration"] = _illustration_repo_path(film.name, panel_id)
        illustrated += 1
    if illustrated > 0:
        report.add("ok", "illustrations", f"{illustrated} of {len(pages)} panels illustrated")
    manifest = {"film": film.name, "title": script["title"], "logline": script["logline"], "pages": pages}
    manifest["backend"] = _manifest_backend(script, checks)
    manifest["cast"] = _cast_entries(film, script)
    _cast_rows(report, manifest["cast"], film.parent.parent)
    shift = _cast_page_count(manifest, film.parent.parent)
    for page in pages:
        page["page"] += shift
    manifest["pdf"] = new_name
    problems: list[tuple[str, str]] = []
    # problems goes fifth by position: tests replace _write_pdf with a positional-only stub.
    pdf_bytes, overflow = _write_pdf(manifest["title"], manifest["logline"], manifest, film, problems)
    film.joinpath("book").mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    pdf_path.write_bytes(pdf_bytes)
    for stale_name in {"book.pdf", previous_pdf_name}:
        if stale_name and stale_name != new_name:
            stale_path = book_dir / stale_name
            if stale_path.is_file():
                stale_path.unlink()
    report.add("ok", "book", f"{len(pages)} panel pages")
    for label in overflow:
        report.add("warn", _layout_item(label), "text runs past the bottom margin")
    for label, text in problems:
        report.add("warn", _layout_item(label), text)
    for scene in script.get("scenes", []):
        for panel in scene.get("panels", []):
            narration = panel.get("narration", "")
            if not isinstance(narration, str):
                continue
            notes = planning_notes(narration)
            panel_id = panel.get("id")
            if notes and panel_id:
                report.add("warn", f"panel {panel_id} narration", "planning note: " + ", ".join(notes))
    if manifest["backend"] != "gemini":
        report.add("warn", "backend", manifest["backend"])
    return report, True
