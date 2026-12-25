<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-cartoon.md#rules-for-every-piece,docs/vdlc-cartoon.md#facts-the-plan-must-not-guess,docs/vdlc-cartoon.md#done,docs/vdlc-cartoon.md#piece-4@e50e4fa -->
## Summary
Piece 4 adds `vdlc_cartoon/acting.py` and the `acting` command. It writes and rechecks `cartoon/acting.json`, giving each script panel a camera move and playable timed cues for people, props, and room sounds, using a model once with retry or a deterministic default. It does not record, render, film, post, or add piece 5 sounds.

## Behaviour
1. Given a film with `book/script.json` and `cartoon/cast.json`, when `python -m vdlc_cartoon acting films/<film>` runs, then `films/<film>/cartoon/acting.json` is written with top-level keys `film`, `source`, and `panels`; every script panel appears once under `panels`; every panel has `camera` and `cues`; every cue has exactly `line`, `at`, `who`, `do`, and `to`.
2. Given a valid plan for the current script and cast, when `check(plan, script, cast)` runs, then it returns `None` and raises no `ActingError`.
3. Given a plan with two unplayable cues, when `check(plan, script, cast)` runs, then the raised `ActingError` text contains the earlier cue's `line` value and not the later cue's `line` value.
4. Given a plan whose `panels` keys are not exactly the panel ids in `script["lines"]`, when `check` runs, then it raises `ActingError`.
5. Given a cue whose `line` is not a line id in that cue's panel, when `check` runs, then it raises `ActingError`.
6. Given a cue whose `at` is not `start`, `end`, or a whitespace-delimited word in that line's `text`, when `check` runs, then it raises `ActingError`.
7. Given a panel with 9 cues, when `check` runs, then it raises `ActingError`.
8. Given a panel with 0 cues, when `check` runs, then it accepts the panel.
9. Given a `camera.move` that is not `hold`, `push-in`, `pull-back`, `pan-left`, `pan-right`, or `close-up`, when `check` runs, then it raises `ActingError`.
10. Given a `close-up` camera, when `camera.on` is not a name in `cast_of(panel, cast)`, then `check` raises `ActingError`.
11. Given any camera move other than `close-up`, when `camera.on` is not `""`, then `check` raises `ActingError`.
12. Given a person cue whose `do` is not `look`, `point`, `reach`, `face`, `shake`, `walk-in`, or `walk-out`, when `check` runs, then it raises `ActingError`.
13. Given a `face` cue whose `to` is not `calm`, `smile`, `worried`, `scared`, or `sly`, when `check` runs, then it raises `ActingError`.
14. Given a `look`, `point`, or `reach` cue whose `to` is neither a name in `cast_of(panel, cast)` nor `left`, `right`, `up`, `down`, or `camera`, when `check` runs, then it raises `ActingError`.
15. Given a `walk-in` or `walk-out` cue whose `to` is not `left` or `right`, when `check` runs, then it raises `ActingError`.
16. Given a person `shake` cue whose `to` is not `""`, when `check` runs, then it raises `ActingError`.
17. Given a cue whose `who` is `extra-<number>`, when `check` runs, then it raises `ActingError`.
18. Given a prop cue whose `who` is neither a prop card name for that panel nor `prop-1`, when `check` runs, then it raises `ActingError`.
19. Given a prop cue whose `do` is not `slide`, `hop`, `shake`, `rise`, `drop`, `appear`, or `vanish`, when `check` runs, then it raises `ActingError`.
20. Given a `slide` or `hop` cue whose `to` is neither a name in `cast_of(panel, cast)` nor `left`, `right`, `up`, `down`, or `camera`, when `check` runs, then it raises `ActingError`.
21. Given a prop `shake`, `rise`, `drop`, `appear`, or `vanish` cue whose `to` is not `""`, when `check` runs, then it raises `ActingError`.
22. Given a cue with `who: "room"`, when `do` is not `"sound"`, then `check` raises `ActingError`.
23. Given a cue with `do: "sound"`, when `who` is not `"room"` or `to` is not one of piece 5's sound names, then `check` raises `ActingError`.
24. Given each of the three studio books, when `default_plan(script, cast, shots)` runs, then `check` accepts the returned plan and every panel has at most 8 cues.
25. Given a panel with one visible speaker in `cast_of(panel, cast)` and one other person, when `default_plan` runs, then the other person has a `look` cue to that speaker for that speaker's line.
26. Given a line whose `who` is not in `cast_of(panel, cast)` and is not `narrator`, when `default_plan` runs, then each person in that panel has a `look` cue to `right` for that line.
27. Given a line with non-empty `mood`, when `default_plan` runs, then it includes a `face` cue for that line's `who` whose `to` is one of `calm`, `smile`, `worried`, `scared`, or `sly`.
28. Given a line with `mood` equal to `""`, when `default_plan` runs, then it emits no `face` cue for that line.
29. Given a narration line containing a word in piece 5's room-sound vocabulary, when `default_plan` runs, then it includes a `who: "room"`, `do: "sound"` cue with `to` that sound and `line` that narration line.
30. Given `shots` is `None`, when `default_plan` runs, then every panel's camera move is `push-in` and `camera.on` is `""`.
31. Given `shots` provides a camera move for a panel, when `default_plan` runs, then that panel uses the provided move, and a provided `close-up` uses the provided `on`.
32. Given `post_json` returns an unplayable plan on the first call and a playable plan on the second, when `acting_film` runs, then it calls `post_json` twice, the second prompt contains the first `ActingError` message, and the written plan has `source: "ollama"`.
33. Given `post_json` returns an unplayable plan on both calls, when `acting_film` runs, then it writes `default_plan` with `source: "default"`, adds a `warn` row to the report, and returns clean `True`.
34. Given an existing `cartoon/acting.json` that passes `check` and `force=False`, when `acting_film` runs, then it does not call `post_json`, writes the same panels and cues with `source: "kept"`, and adds an `ok` row.
35. Given an existing `cartoon/acting.json` that fails `check`, when `acting_film` runs, then it asks the model and writes either the model plan with `source: "ollama"` or, after a second failure, the default plan with `source: "default"` and a `warn` row.
36. Given `force=True` and an existing plan that passes `check`, when `acting_film` runs, then it asks the model instead of keeping the existing plan.
37. Given `book/script.json` or `cartoon/cast.json` is missing or unreadable, when `python -m vdlc_cartoon acting films/<film>` runs, then it emits a `fail` row and exits 2 without writing `cartoon/acting.json`.
38. Given a successful write, when the `acting` command exits, then it exits 0; given `acting_film` returns clean `False`, then the command exits 1.
39. Given `cartoon/acting.json` is missing or unreadable, when `read_acting(film_path, script, cast)` runs, then it raises `CartoonInputError`.
40. Given `cartoon/acting.json` contains an unplayable cue, when `read_acting(film_path, script, cast)` runs, then it raises `ActingError`.
41. Given `cartoon/acting.json` is valid for the current script and cast, when `read_acting(film_path, script, cast)` runs, then it returns the plan.
42. Given the repository test suite, when run without network access, secrets, voice model, or browser, then `tests/cartoon/test_acting.py` passes and the existing tests still pass.

## Interfaces

**`vdlc_cartoon/acting.py`**

```python
class ActingError(ValueError):
    ...

def cast_of(panel: str, cast: dict[str, Any]) -> set[str]:
    ...

def check(plan: dict[str, Any], script: dict[str, Any], cast: dict[str, Any]) -> None:
    ...

def default_plan(script: dict[str, Any], cast: dict[str, Any],
                 shots: dict[str, Any] | None) -> dict[str, Any]:
    ...

def acting_film(film_path: str | Path, force: bool = False,
                post_json: Callable[[str, dict[str, str], dict], dict] | None = None
                ) -> tuple[Report, bool]:
    ...

def read_acting(film_path: str | Path, script: dict[str, Any],
                cast: dict[str, Any]) -> dict[str, Any]:
    ...
```

`read_acting` loads `cartoon/acting.json`, calls `check`, and returns the plan. A missing or unreadable file raises `CartoonInputError`; an unplayable plan raises `ActingError`.

The written plan shape is:

```python
{
    "film": str,
    "source": "ollama" | "default" | "kept",
    "panels": {
        "<panel id>": {
            "camera": {
                "move": "hold" | "push-in" | "pull-back" | "pan-left"
                        | "pan-right" | "close-up",
                "on": str,
            },
            "cues": [
                {"line": str, "at": str, "who": str, "do": str, "to": str}
            ],
        }
    },
}
```

`camera.on` is `""` unless `camera.move` is `close-up`. `cue.to` is `""` when the action takes no target.

**`vdlc_cartoon/__main__.py`**

```python
def build_parser() -> argparse.ArgumentParser:
    ...

def main(argv: list[str] | None = None) -> int:
    ...
```

`build_parser` adds the `acting` subcommand with `film` and `--force`:

```python
acting = commands.add_parser("acting", help="Write the film's acting plan.")
acting.add_argument("film")
acting.add_argument("--force", action="store_true", help="Write it again.")
```

`main` dispatches `acting` to `acting_film` and keeps the existing 0/1/2 exit behaviour.

## Out of scope
- Recording voices, rendering frames, filming, or posting anything.
- Implementing or generating piece 5's sounds; piece 4 only records and validates `who: room, do: sound` cues.
- Editing `vdlc/`, `vdlc-github-book.yml`, `templates/vdlc-book.yml`, `requirements.txt`, or the shows.
- Changing the picture-book flow or the existing lines, cast, script, or shots generation.
- Chinese voices, YouTube, paid pictures or video, and Gemini.

## Open questions
- The room-sound vocabulary is not shown in the facts. Assumed piece 5 supplies the sound names and piece 4 validates `who: "room"`, `do: "sound"` against that vocabulary; if piece 4 must reject unknown sounds without piece 5, the exact list is needed.
- The shape of `book/shots.json` is not shown. Assumed it gives each panel a camera move and, for `close-up`, a name; if its field names differ, the exact shape is needed.
- The approved shape shows `camera.on` and `cue.to` but does not say how to represent “not used.” Assumed `""` for non-close-up moves and targetless actions.
- The mood-to-face mapping is not specified. Assumed any of the five face values is acceptable for a non-empty mood, with the exact mapping left to the implementation.
- The cast fields that expose prop names and `extra-N` entries are not shown. Assumed `cast` exposes them the same way it exposes panel people; if not, the exact cast fields are needed.
