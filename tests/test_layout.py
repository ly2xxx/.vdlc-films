from reportlab.pdfbase.pdfmetrics import getAscentDescent, stringWidth

from vdlc.layout import Box, layout_problems, text_line_box


def test_empty_boxes_return_empty_list():
    assert layout_problems([]) == []


def test_text_line_box_empty_line_returns_none():
    assert text_line_box("narration", "", 10, 100, "Helvetica", 11) is None


def test_text_line_box_uses_font_metrics():
    ascent, descent = getAscentDescent("Helvetica", 11)
    width = stringWidth("Hello", "Helvetica", 11)
    box = text_line_box("narration", "Hello", 10, 100, "Helvetica", 11)
    assert box == Box("text", "narration", 10, 100 + descent, 10 + width, 100 + ascent)


def test_text_boxes_overlap_in_draw_order():
    boxes = [Box("text", "first", 0, 0, 50, 10), Box("text", "second", 40, 5, 80, 15)]
    assert layout_problems(boxes) == ["first overlaps second"]


def test_overlap_requires_both_dimensions_above_tolerance():
    base = Box("text", "a", 0, 0, 10, 10)
    # An intersection of 0.01 in one axis is within tolerance (the asserts pin the float value).
    width_edge = Box("text", "b", 10 - 0.01, 5, 20, 15)
    assert min(base.x1, width_edge.x1) - max(base.x0, width_edge.x0) <= 0.01
    assert layout_problems([base, width_edge]) == []
    height_edge = Box("text", "b", 5, 10 - 0.01, 15, 20)
    assert min(base.y1, height_edge.y1) - max(base.y0, height_edge.y0) <= 0.01
    assert layout_problems([base, height_edge]) == []
    both = Box("text", "b", 10 - 0.011, 10 - 0.011, 20, 20)
    assert layout_problems([base, both]) == ["a overlaps b"]


def test_text_overlapping_picture_reports_picture():
    boxes = [Box("picture", "picture", 0, 0, 100, 100), Box("text", "narration", 50, 90, 150, 110)]
    assert layout_problems(boxes) == ["narration overlaps the picture"]


def test_text_overlapping_illustration_reports_illustration():
    boxes = [Box("text", "narration", 50, 90, 150, 110), Box("illustration", "illustration", 0, 0, 100, 100)]
    assert layout_problems(boxes) == ["narration overlaps the illustration"]


def test_text_wholly_inside_caption_is_ignored():
    boxes = [Box("caption", "caption", 0, 0, 100, 100), Box("text", "dialogue", 10, 10, 20, 20)]
    assert layout_problems(boxes) == []


def test_text_crossing_caption_border_reports():
    boxes = [Box("caption", "caption", 0, 0, 100, 100), Box("text", "dialogue", 90, 10, 110, 20)]
    assert layout_problems(boxes) == ["dialogue crosses the caption box border"]


def test_text_not_overlapping_caption_is_ignored():
    boxes = [Box("caption", "caption", 0, 0, 100, 100), Box("text", "dialogue", 110, 10, 120, 20)]
    assert layout_problems(boxes) == []


def test_non_text_overlaps_are_ignored():
    boxes = [Box("picture", "picture", 0, 0, 100, 100), Box("illustration", "illustration", 50, 50, 150, 150)]
    assert layout_problems(boxes) == []


def test_messages_are_deduplicated_in_first_detection_order():
    boxes = [
        Box("text", "title", 0, 0, 50, 50),
        Box("picture", "picture", 0, 0, 50, 50),
        Box("text", "logline", 10, 10, 60, 60),
        Box("picture", "picture", 10, 10, 60, 60),
    ]
    assert layout_problems(boxes) == [
        "title overlaps the picture",
        "title overlaps logline",
        "logline overlaps the picture",
    ]
