"""The text of the cartoon's pull request: the film's words, a still of each picture, and how to answer."""

import re
from pathlib import Path

from vdlc_cartoon.cast import read_cast
from vdlc_cartoon.lines import read_script, seconds, show

REPLIES = """**What you can reply here**

| Reply | What it does |
| :-- | :-- |
| `/line 3 New words.` | Changes line 3. Several rows in one reply are fine. |
| `/line 3 drop` | Takes line 3 out. |
| `/lines make Mum funnier` | Writes all the added lines again, with your wish. |
| `/acting` | Plans the camera and the movements again. |
| `/film` | Records the voices and makes the video. |
"""


def page(film_path: str | Path, address: str = "", video: str = "", run: str = "") -> str:
    """`address` is where the film's folder is shown at one commit; `video` the download of the finished film."""
    film = Path(film_path)
    script, cast = read_script(film), read_cast(film)
    added = sum(line["added"] for line in script["lines"])
    stills = {path.stem for path in (film / "cartoon" / "stills").glob("*.jpg")}
    words = show(script, cast).split("\n", 2)[2].strip()

    def picture(match: re.Match[str]) -> str:
        name = match.group(1)
        return f"### {name}\n\n<img src=\"{address}/cartoon/stills/{name}.jpg?raw=true\" width=\"480\" alt=\"{name}\">" if address and name in stills else f"### {name}"

    words = re.sub(r"^\*\*([A-Za-z0-9._-]+)\*\*$", picture, words, flags=re.MULTILINE)
    if video:
        top = f"**[Download the film]({video})** (kept for 30 days). Reply `/line` or `/lines` to change words, then `/film` for a new one."
    else:
        top = f"The cartoon of *{script['title']}*, about {round(seconds(script['lines']) / 60, 1):g} minutes, with {added} added lines. Read them, change what you like, then reply `/film`."
    about = f"\n\nMade by [this run]({run})." if run else ""
    return f"{top}\n\n{REPLIES}\n{words}\n\nMerging keeps the words, the acting and the stills in `films/{film.name}/cartoon`. Sound and video are never committed.{about}\n"
