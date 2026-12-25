"""Draw the film's frames in Chrome, and join them with the sound."""

import asyncio
import base64
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image

from vdlc.report import Report
from vdlc_cartoon.acting import read_acting
from vdlc_cartoon.book import CartoonInputError, read_book
from vdlc_cartoon.cast import read_cast
from vdlc_cartoon.lines import read_script
from vdlc_cartoon.stage import FONT, HEIGHT, WIDTH, Stage
from vdlc_cartoon.timeline import FPS, silent, timeline, work_folder

PAGES = 4
PAGE = """<!DOCTYPE html><meta charset="utf-8"><style>@font-face{font-family:Film;src:url(data:font/ttf;base64,%s)}
body{margin:0;background:#000}svg{display:block;font-family:Film}</style>
<svg id="frame" width="%d" height="%d" viewBox="0 0 %d %d"></svg>"""


async def _shoot(stage: Stage, moments: list[tuple[float, Path]]) -> None:
    from playwright.async_api import async_playwright
    chrome = os.environ.get("VDLC_CHROME")
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(**({"executable_path": chrome} if chrome else {"channel": "chrome"}))
        html = PAGE % (base64.b64encode(FONT.read_bytes()).decode("ascii"), WIDTH, HEIGHT, WIDTH, HEIGHT)
        left = iter(moments)

        async def draw() -> None:
            page = await browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
            await page.set_content(html)
            await page.evaluate("document.fonts.load('32px Film')")
            for t, path in left:
                await page.evaluate("inside => { document.getElementById('frame').innerHTML = inside }", stage.svg(t))
                await page.screenshot(path=str(path), type="jpeg", quality=95 if path.suffix == ".jpg" else 80)

        try:
            await asyncio.gather(*(draw() for _ in range(min(PAGES, len(moments)))))
        finally:
            await browser.close()


def shoot(stage: Stage, moments: list[tuple[float, Path]]) -> None:
    asyncio.run(_shoot(stage, moments))


class _Frames:
    """The drawn frames, as vdlc_shows.film.render asks for them."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def frame(self, t: float) -> Image.Image:
        with Image.open(self.folder / f"{round(t * FPS)}.jpg") as image:
            return image.convert("RGB")


def video_name(film: str) -> str:
    return re.sub(r"^\d+-", "", film) + "-cartoon.mp4"


def stills_film(film_path: str | Path) -> tuple[Report, bool]:
    """One picture for each panel, for the pull request: no voices needed."""
    film = Path(film_path)
    book, cast, script = read_book(film), read_cast(film), read_script(film)
    acting = read_acting(film, script, cast)
    plan = timeline(script, silent(script), acting)
    folder = film / "cartoon" / "stills"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.jpg"):
        old.unlink()
    shoot(Stage(book, cast, acting, plan), [(panel["start"] + (panel["end"] - panel["start"]) * 0.6, folder / f"{panel['id']}.jpg") for panel in plan["panels"]])
    report = Report(f"VDLC cartoon stills: {film_path}")
    report.add("ok", "stills", f"{len(plan['panels'])} pictures")
    return report, True


def film_film(film_path: str | Path, out: str | Path | None = None) -> tuple[Report, bool]:
    from vdlc_shows import film as shows_film
    import soundfile as sf
    film = Path(film_path)
    folder = work_folder(film, out)
    book, cast, script = read_book(film), read_cast(film), read_script(film)
    try:
        plan: dict[str, Any] = json.loads((folder / "timeline.json").read_text(encoding="utf-8"))
        sound, _ = sf.read(folder / "sound.wav", dtype="float32")
    except (OSError, ValueError, RuntimeError):
        raise CartoonInputError(f"{folder} has no sound; run the sound step first") from None
    stage = Stage(book, cast, read_acting(film, script, cast), plan)
    video = folder / video_name(film.name)
    with tempfile.TemporaryDirectory(dir=folder) as temporary:
        shoot(stage, [(number / FPS, Path(temporary) / f"{number}.jpg") for number in range(plan["frames"])])
        shows_film.render(_Frames(Path(temporary)), sound, plan["frames"], video)
    report = Report(f"VDLC cartoon film: {film_path}")
    report.add("ok", video.name, f"{plan['seconds'] // 60:.0f}:{plan['seconds'] % 60:02.0f}, {video.stat().st_size / 1e6:.0f} MB, {shows_film.loudness(video)}")
    return report, True
