"""Build book/<story-name>.pdf and book/book.json for a film."""

import io
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

from reportlab.lib.pagesizes import A5
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

from vdlc.config import load_config, resolve_backend
from vdlc.report import Report
from vdlc.script import has_han

DIALOGUE_KEYS = {"speaker", "line", "gloss"}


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
) -> float:
    font_name = _font_for(text, italic)
    c.setFont(font_name, font_size)
    for line in _wrap(text, font_name, font_size, max_width):
        c.drawString(x, y, line)
        y -= leading
    return y


def _write_pdf(title: str, logline: str, manifest: dict[str, Any], film_path: Path) -> bytes:
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A5, pageCompression=0)
    width, height = A5
    margin = 36
    text_width = width - 2 * margin
    c.setFont(_font_for(title), 24)
    c.drawString(margin, height - 120, title)
    _draw_text(c, logline, margin, height - 150, font_size=12, max_width=text_width, leading=15)
    if manifest.get("backend", "gemini") != "gemini":
        _draw_text(c, "Sketch draft: pictures are the notebook sketches", margin, height - 180, 11,
                   max_width=text_width)
    c.showPage()
    for page in manifest["pages"]:
        picture_path = film_path / "book" / "pictures" / f"{page['panel']}.jpg"
        y = height - margin
        if picture_path.is_file():
            img = ImageReader(str(picture_path))
            iw, ih = img.getSize()
            draw_w, draw_h = _fit_size(iw, ih, text_width, 300)
            c.drawImage(img, (width - draw_w) / 2, y - draw_h, width=draw_w, height=draw_h,
                        preserveAspectRatio=True, mask="auto")
            y = y - draw_h - 18
        y = _draw_text(c, page["narration"], margin, y, font_size=11, max_width=text_width, leading=14)
        y -= 4
        for item in page["dialogue"]:
            speaker = item.get("speaker", "")
            line = item.get("line", "")
            gloss = item.get("gloss", "")
            y = _draw_text(c, f"{speaker}: {line}", margin, y, font_size=11, max_width=text_width, leading=14)
            if gloss:
                y = _draw_text(c, gloss, margin + 12, y, font_size=10, italic=True,
                               max_width=text_width - 12, leading=13)
        c.showPage()
    c.save()
    return buffer.getvalue()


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
    manifest = {"film": film.name, "title": script["title"], "logline": script["logline"], "pages": pages}
    manifest["backend"] = _manifest_backend(script, checks)
    manifest["pdf"] = new_name
    pdf_bytes = _write_pdf(manifest["title"], manifest["logline"], manifest, film)
    film.joinpath("book").mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    pdf_path.write_bytes(pdf_bytes)
    for stale_name in {"book.pdf", previous_pdf_name}:
        if stale_name and stale_name != new_name:
            stale_path = book_dir / stale_name
            if stale_path.is_file():
                stale_path.unlink()
    report.add("ok", "book", f"{len(pages)} panel pages")
    if manifest["backend"] != "gemini":
        report.add("warn", "backend", manifest["backend"])
    return report, True
