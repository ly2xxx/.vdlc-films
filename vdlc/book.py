"""Build book/book.pdf and book/book.json for a film."""

import io
import json
from pathlib import Path
from typing import Any

from reportlab.lib.pagesizes import A5
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen import canvas

from vdlc.report import Report
from vdlc.script import has_han

DIALOGUE_KEYS = {"speaker", "line", "gloss"}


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


def _check_ok(check: Any) -> bool:
    return isinstance(check, dict) and check.get("passed") is True


def _font_for(text: str, italic: bool = False) -> str:
    if has_han(text):
        return "STSong-Light"
    return "Helvetica-Oblique" if italic else "Helvetica"


def _write_pdf(title: str, logline: str, manifest: dict[str, Any], film_path: Path) -> bytes:
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A5, pageCompression=0)
    width, height = A5
    c.setFont(_font_for(title), 24)
    c.drawString(36, height - 120, title)
    c.setFont(_font_for(logline), 12)
    c.drawString(36, height - 150, logline)
    c.showPage()
    c.save()
    return buffer.getvalue()


def book_film(film_path: str | Path, force: bool = False, allow_failed: bool = False) -> tuple[Report, bool]:
    film = Path(film_path)
    report = Report(f"VDLC book: {film_path}")
    pdf_path = film / "book" / "book.pdf"
    json_path = film / "book" / "book.json"
    if not force and pdf_path.exists() and json_path.exists():
        report.add("ok", "exists", "book.pdf and book.json already exist")
        return report, True
    script = _read_script(film)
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
    pdf_bytes = _write_pdf(manifest["title"], manifest["logline"], manifest, film)
    film.joinpath("book").mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    pdf_path.write_bytes(pdf_bytes)
    report.add("ok", "book", f"{len(pages)} panel pages")
    return report, True
