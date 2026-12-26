<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-explain.md#rules-for-every-piece,docs/vdlc-explain.md#facts-the-plan-must-not-guess,docs/vdlc-explain.md#done,docs/vdlc-explain.md#piece-4@33680e2 -->
## Summary
Piece 4 adds `vdlc_explain/lines.py` and the `lines` command so an approved map becomes reviewable `docs/explain/everyone.json` and `docs/explain/developer.json` line files. Code chooses and orders scenes and validates every line against the map; the model only supplies words, with a map-sentence fallback after two failed answers.

## Behaviour
1. Given a usable map with a traveller and a fake `post_json` returning a valid answer for every selected scene, when `lines_repo(root, films_for="everyone")` runs, then `docs/explain/everyone.json` is written as `{"film":"everyone","lines":[...]}` and every line object has exactly the keys `id`, `scene`, `who`, `text`, `mood`, `from`, `joke`.
2. Given the same map and a valid model answer, when `lines_repo(root, films_for="developer")` runs, then `docs/explain/developer.json` is written as `{"film":"developer","lines":[...]}` with the same line-object keys.
3. Given `films_for="both"`, when `lines_repo` writes both films, then line ids are unique across both files and the developer film's ids continue after the highest everyone id.
4. Given a map with every ordinary scene's facts present, when `scenes(made, "everyone")` is called, then it returns scene ids in the order `door`, `belt`, `gate`, `talk`, `rooms`, `end`; when called with `"developer"`, it returns `door`, `belt`, `gate`, `talk`, `rooms`, `desk`, `end`.
5. Given a map with no `purpose`, when `scenes(made, film)` is called, then `door` is absent and no emitted line has `scene` `"door"`.
6. Given a map with an empty `journey`, when `scenes(made, film)` is called, then `belt` is absent and no emitted line has `scene` `"belt"`.
7. Given a map with an empty `decisions` list, when `scenes(made, film)` is called, then `gate` is absent and no emitted line has `scene` `"gate"`.
8. Given a map with no part marked `outside` or no part not marked `outside`, when `scenes(made, film)` is called, then `talk` is absent.
9. Given a map with no parts available for `rooms`, when `scenes(made, film)` is called, then `rooms` is absent.
10. Given a map with more than three parts not already shown by earlier scenes, when the everyone film is written, then its `rooms` lines name at most three of those parts and contain no part path; when the developer film is written, its `rooms` lines include the folders of those unseen parts.
11. Given a model answer containing a line whose `scene` is not returned by `scenes(made, film)`, when `arrange` or `check_line` reviews it, then that line is not accepted into the film.
12. Given a map with no traveller, when `lines_repo` runs, then it raises `ExplainInputError` saying the traveller is missing and writes no film file.
13. Given a map for which `usable(made)` returns a non-empty reason, when `lines_repo` runs, then it raises `ExplainInputError` containing that reason and writes no film file.
14. Given a non-joke line whose `from` is empty or names a claim not returned by `claims(made)`, when `check_line` reviews it, then it reports at least one problem.
15. Given a line with `joke` true and either a non-empty `from` or text containing a number, name or path from the map, when `check_line` reviews it, then it reports at least one problem.
16. Given a non-joke line whose text contains a number, name or path not present in the map, when `check_line` reviews it, then it reports at least one problem.
17. Given a line whose text contains a sentence longer than 14 words, when `check_line` reviews it, then it reports at least one problem.
18. Given an everyone film whose total line text exceeds 150 words, or a developer film whose total line text exceeds 250 words, when `check_lines(root, made)` reviews the film, then it reports at least one problem for that film.
19. Given an everyone line containing a path from the map, a command from `start.run` or `start.test`, or an unexplained term not present in `words`, when `check_line` reviews it, then it reports at least one problem.
20. Given two successive model answers for one film fail the line checks, when `lines_repo` writes that film, then its lines are built from `plain_lines(scene, made)` using the map's `plain` sentences for everyone or `dev` sentences for developer, and no line has `joke` true.
21. Given `--note TEXT`, when the `lines` command runs, then that note is passed to the line-writing model call.
22. Given a film with a line id 3 and the reply `/line 3 new words`, when `edit(films, reply)` is called, then line id 3 has its text replaced with `new words` and the film file keeps the `{"film","lines"}` shape.
23. Given a film with a line id 3 and the reply `/line 3 drop`, when `edit(films, reply)` is called, then line id 3 is removed from that film.
24. Given the reply `/lines note`, when `edit(films, reply)` is called, then the films change in the same observable way as `vdlc_cartoon.lines.edit` applies the same reply.
25. Given `--for` is omitted, when the `lines` command runs, then both `everyone.json` and `developer.json` are written; given `--for everyone`, then only `everyone.json` is written.
26. Given the repository's existing test suite, when it is run, then all existing tests still pass.

## Interfaces

### `vdlc_explain/lines.py`
```python
FILMS = ("everyone", "developer")

def scenes(made: Map, film: str) -> list[str]
def check_line(line: dict[str, Any], made: Map, film: str) -> list[str]
def arrange(answer: Any, made: Map, film: str, keep: list[str]) -> list[dict[str, Any]]
def plain_lines(scene: str, made: Map) -> list[dict[str, Any]]
def read_lines(path: str | Path) -> dict[str, Any]
def write_lines(root: str | Path, film: str, script: dict[str, Any]) -> None
def check_lines(root: str | Path, made: Map) -> list[str]
def edit(films: dict[str, dict[str, Any]], reply: str) -> dict[str, dict[str, Any]]
def lines_repo(root: str | Path = ".", note: str = "", reply: str = "",
               films_for: str = "both", post_json: PostJson = slow_post) -> tuple[Report, bool]
```

Each written film file has this shape:
```json
{
  "film": "everyone | developer",
  "lines": [
    {"id": 1, "scene": "door", "who": "narrator", "text": "…", "mood": "…", "from": ["claim-name"], "joke": false}
  ]
}
```
`from` and `joke` types, `mood` values and `who` literals are assumptions listed under Open questions.

### `vdlc_explain/__main__.py`
The existing `build_parser()`, `run(args)` and `main(argv)` keep their current signatures; the parser gains the `lines` subcommand:
```text
lines [--note TEXT] [--reply TEXT] [--for {everyone,developer,both}]
```
`--for` defaults to `both`; the subcommand dispatches to `lines_repo`.

Tests belong in `tests/explain/` and use an injected `post_json`, so they need no network, secrets or manual steps.

## Out of scope
- Recording voices, mixing sound, drawing stages, shooting frames, rendering films or posting videos.
- Changes to `vdlc/`, `vdlc_cartoon/`, their workflows, templates, requirements or the shows.
- Changes to the existing map and page from pieces 2 and 3.
- Other languages, a 20-second teaser, several guides in one repository, or watching a repository for changes by itself.
- Any factual claim not in the map, or softening a claim that failed a check into a guess.

## Open questions
- `--for` omitted: assumed `both`.
- Word limits: assumed 150 and 250 are total words per film, with 14 words per sentence.
- Joke recognition: assumed `joke` true marks a joke and its `from` is empty; any factual claim in a joke is rejected.
- No traveller in the map: assumed `ExplainInputError`, with no film files written.
- Exact `who` values: assumed `"narrator"` for the calm narrator and the map's `traveller.name` for the traveller.
- Exact `from`, `joke` and `mood` types are not shown: assumed `from` is a list of claim-name strings from `claims(made)`, `joke` is a boolean, and `mood` is a string with no enum fixed by the facts.
- Exact signatures and return types for `scenes`, `check_line`, `arrange`, `plain_lines`, `read_lines`, `write_lines`, `check_lines` and `edit` are not fully given in the approved text; the Interfaces section records the assumed signatures.
- Minimum map facts per scene are not enumerated: assumed `door` uses `purpose`, `belt` uses `journey` and `parts`, `gate` uses `decisions`, `talk` needs one `outside` and one non-`outside` part, `rooms` uses `parts`, `end` uses `start`, and `desk` uses `start`; a scene is omitted when those facts are empty or absent.
- When only one film is written, ids are assumed to start at 1; when both are written, ids continue across `FILMS` order.
- `/lines note` behaviour is assumed to match `vdlc_cartoon.lines.edit` using the map's `words` as the terms.
