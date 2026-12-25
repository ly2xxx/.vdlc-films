"""Draw the film's frames in Chrome, and join them with the sound."""

import asyncio
import base64
import os
from pathlib import Path


from vdlc.report import Report
from vdlc_cartoon.acting import read_acting
from vdlc_cartoon.book import read_book
from vdlc_cartoon.cast import read_cast
from vdlc_cartoon.lines import read_script
from vdlc_cartoon.stage import FONT, HEIGHT, WIDTH, Stage
from vdlc_cartoon.timeline import silent, timeline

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
