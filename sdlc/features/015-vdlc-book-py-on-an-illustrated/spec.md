<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md@f3cc364 -->
## Summary
On illustrated book pages, the first dialogue baseline moves from 8 pt to 18 pt below the bottom of the narration caption box, giving the printed text clear space from the border. Caption box geometry, narration placement, and every page without an illustration keep their current layout. Coverage is added in `tests/test_book.py`.

## Behaviour
1. Given an illustrated page with a caption box and at least one dialogue item, when the page is written, then the first dialogue baseline is 18 pt below the caption box bottom edge.
2. Given an illustrated page with two or more dialogue entries, when the page is written, then only the first dialogue speaker baseline receives the new separation; later dialogue and gloss baselines keep their existing leading (`14` for dialogue, `13` for gloss).
3. Given an illustrated page, when the caption box is drawn, then its rectangle still uses the existing left edge `margin - 4`, width `text_width + 8`, height `len(wrapped narration lines) * 14 + 12`, and bottom edge at the current caption-box top minus that height.
4. Given an illustrated page, when the caption box is drawn, then it still uses white fill, black stroke, and `0.75` pt line width.
5. Given an illustrated page, when narration is drawn inside the caption box, then its first baseline is still 16 pt below the caption-box top and its leading is still 14 pt.
6. Given a page whose manifest page has `illustration` equal to `None`, when the page is written, then the first dialogue baseline remains 4 pt below the y returned by the narration draw call.
7. Given an illustrated page with an empty dialogue list, when the page is written, then no dialogue text is drawn for that page.
8. Given a panel whose illustration SVG is missing or unreadable, when `book_film` builds the manifest pages, then that page's `illustration` field remains `None`.

## Interfaces
No new or changed public interfaces are required.

- `vdlc/book.py` — `_write_pdf(title: str, logline: str, manifest: dict[str, Any], film_path: Path) -> tuple[bytes, list[str]]`: signature unchanged; the illustrated-page dialogue start position changes as described in Behaviour.
- `tests/test_book.py` — add coverage using existing helpers `_valid_book(film: Path, panels=("p1", "p2")) -> None`, `_write_illustration(film: Path, panel_id: str, content: str | bytes = VALID_ILLUSTRATION) -> Path`, and `_record_draw_text(monkeypatch)`.

## Out of scope
- Changing the caption box height, border, fill, or narration position.
- Changing dialogue font size, leading, or wrapping.
- Changing the layout of pages without illustrations.
- Changing how illustrations or pictures are loaded, scaled, or recorded in the manifest.

## Open questions
- Does the 18 pt gap apply only to the first dialogue line or every line? Assumed: only the separation after the caption box; subsequent dialogue lines keep their current 14 pt leading.
- What happens on an illustrated page with no dialogue? Assumed: nothing visible changes; only the starting y for dialogue is affected, so such pages render as they do today.
