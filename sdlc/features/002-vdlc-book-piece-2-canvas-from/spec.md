<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-book.md#rules-for-every-piece,docs/vdlc-book.md#facts-the-plan-must-not-guess,docs/vdlc-book.md#done,docs/vdlc-book.md#piece-2@5c8a801 -->
## Summary
Adds a `canvas` command to the `vdlc` package that turns `films/<film>/sources/*.jpg` into a first-draft JSON Canvas `story.canvas`, Facts-format scene files, JPEG sketch crops, and the character/prop cards the scenes need, using the configured Ollama vision model. It preserves existing files, supports `--force` by writing `story.generated.canvas`, runs `check` after generation, and fixes the piece-1 `load_film`, test-summary and quoted-negative-term gaps.

## Behaviour
1. Given a film folder with at least one `sources/*.jpg` and no `story.canvas`, when `python -m vdlc canvas films/<film>` runs with a fake injected `post_json` returning the two-scene reply, then it exits 0 and writes `story.canvas`, a scene `.md` for each reply scene, and a `sketches/<same>.jpg` for each scene whose bbox is usable.
2. Given the same run, when the vision request is made, then the injected `post_json` receives `{OLLAMA_HOST}/api/chat` with the existing `ollama.chat` headers/body shape, `model` equal to `VDLC_VISION_MODEL`, `stream: false`, `format: "json"`, and one user message whose `images` are base64 strings of the `sources/*.jpg` files in filename order.
3. Given source photos `a.jpg` and `b.jpg`, when the command processes a reply from each, then pages are processed in filename order and scene `order` is the 1-based position across the combined reply scene list.
4. Given a reply scene `2A` with title `Commute`, layer `reality`, action and dialogue lists, transcription, guesses, bbox, and one character id `dad-v2` and one prop id `bag-chevron`, when the scene file is written, then `scenes/2a-commute.md` exists and `load_film` reads it with `type: scene`, `film`, `scene: "2A"`, `title: Commute`, `layer: reality`, `order`, `character: "[[dad-v2]]"`, `prop: "[[bag-chevron]]"`, `style: "[[2p5d-ink]]"`, `sketch: "../sketches/2a-commute.jpg"`, `status: draft`, and body headings `## Action`, `## Dialogue`, and `## Ad slots`.
5. Given a reply scene with `guesses: ["mumbled"]`, when the scene file is written, then the body contains `[guess: mumbled]`; given `guesses: []`, then no `[guess: …]` marker is written for that scene.
6. Given a bbox `[0.1, 0.2, 0.6, 0.7]` on a 1000×800 source JPEG, when the crop is written, then `sketches/<same>.jpg` is a JPEG at quality 85 with pixel dimensions 500×400.
7. Given bbox coordinates outside 0–1, when the crop is written, then the crop coordinates are clamped to the source image bounds and no pixel outside the source is used.
8. Given a bbox that is missing/null or whose normalised area `(x1-x0)*(y1-y0)` is less than 0.05, when the command runs, then no `sketches/<same>.jpg` is written and no `sk-<scene>` file node is added to the canvas.
9. Given a two-scene reply, when `story.canvas` is written, then it parses as JSON with a `nodes` list and an `edges` list, scene groups `g-2a` at `x=0, y=0, width=440, height=760` and `g-2b` at `x=520, y=0, width=440, height=760`, scene file nodes `sc-2a`/`sc-2b`, card file nodes at `y=1000`, a scene→scene edge from `g-2a` right to `g-2b` left, and scene→card edges from each `sc-<scene>` to the referenced character, prop and style cards.
10. Given the card files used by `films/001-walter-dad/story.canvas`, when canvas writes card file nodes, then the reused nodes use the ids and x/width/height in that file: `card-dad` for `cards/characters/dad-v2.md`, `card-bag` for `cards/props/bag-chevron.md`, `card-style` for `cards/styles/2p5d-ink.md`, and `card-ip` for `cards/rules/ip-blocklist.md`, all at `y=1000`.
11. Given a vision reply with character id `newchar` and prop id `newprop` and no card with those ids anywhere under `cards/characters/` or `cards/props/`, when canvas runs, then it creates `cards/characters/newchar.md` with front matter `type: character`, `id: newchar`, `face_refs: []` and `cards/props/newprop.md` with front matter `type: prop`, `id: newprop`, `refs: []`, and the canvas contains card file nodes for those paths at `y=1000`.
12. Given a card with the same id already exists under a different file name, when canvas runs, then it does not create a new card file, leaves the existing card bytes unchanged, and reuses that card.
13. Given existing `cards/styles/2p5d-ink.md` and `cards/rules/ip-blocklist.md`, when canvas runs, then both files are byte-unchanged, every generated scene has `style: "[[2p5d-ink]]"`, and the canvas has `card-style` → `cards/styles/2p5d-ink.md` and `card-ip` → `cards/rules/ip-blocklist.md`.
14. Given any prompt sent to a model or compiled into a created card contains a blocklist term from `cards/rules/ip-blocklist.md`, when canvas runs, then it exits 1 and the report names the term; a prompt that fails lint is not sent to the model.
15. Given `story.canvas` already exists and `--force` is not passed, when the canvas command runs, then it exits 0, reports an entry containing `exists` for `story.canvas`, and leaves `story.canvas`, scene files, crops and cards byte-unchanged.
16. Given `story.canvas` already exists and `--force` is passed, when the canvas command runs, then it writes `story.generated.canvas`, leaves `story.canvas` byte-unchanged, and overwrites an existing `story.generated.canvas`.
17. Given the canvas command writes either `story.canvas` or `story.generated.canvas`, when `check_film` returns failure, then the command exits 1; when `check_film` returns success, then it exits 0.
18. Given an existing generated scene file or crop at its target path, when canvas runs without `--force`, then that file is not overwritten.
19. Given the film folder is missing or its `scenes/` directory is missing, when `load_film(path)` is called, then it raises `FileNotFoundError`; when `main(["canvas", "films/missing"])` or `main(["check", "films/missing"])` runs, then it exits 2 with a message.
20. Given `GITHUB_STEP_SUMMARY` points to a real file, when the test suite calls `main()`, then the autouse fixture clears the variable before each test and the real file receives no bytes.
21. Given a `Card` with a first `> ` quote under `## Negative terms`, when `negative_terms` is read, then the quote is split on `, ` and included alongside the existing `- ` bullets.
22. Given a film's `sources` directory has no `*.jpg`, when the canvas command runs, then it exits 2 with a message and writes no `story.canvas`, scene files or crops.
23. Given a fake vision reply has `scenes: []`, when the canvas command runs, then it exits 2 with a message and writes no `story.canvas`.

## Interfaces
- `vdlc/__main__.py`
  - `build_parser()` — existing; add a `canvas` subcommand taking `film` and `--force`.
  - `main(argv)` — existing; catch `FileNotFoundError` from `load_film` and return exit code `2` with a message. Return values remain `0` pass, `1` fail, `2` bad input.
- `vdlc/vault.py`
  - `load_film(path) -> Film` — existing; raise `FileNotFoundError` when `path` is missing or `path / "scenes"` is missing.
  - `Card.negative_terms` — existing member; no parameters. Change its value to also include the first `> ` quote under `## Negative terms`, split on `, `, in addition to `- ` bullets. Return type unchanged.
- `vdlc/canvas.py`
  - New module implementing the `canvas` command. The approved documents do not name a public function or signature for this module; see Open questions. It is invoked only from `vdlc/__main__.py`, accepts the film path plus `--force`, and accepts an injectable `post_json` for tests.
- `requirements.txt`
  - Add `Pillow>=13.0.0`.
- `tests/conftest.py`
  - Existing `vault(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path` unchanged.
  - Add an autouse fixture that clears `GITHUB_STEP_SUMMARY` before each test; fixture name is not specified by the approved documents (see Open questions).

## Out of scope
- Later book stages: `script`, `refs`, `pictures`, `book`.
- Overwriting an existing `story.canvas` or hand-written vault files.
- Changing existing cards that share an id, or changing `cards/styles/2p5d-ink.md` and `cards/rules/ip-blocklist.md`.
- Video, audio, local ML models, cloud uploads, Gemini/image generation, or changing SDLC workflows.
- Producing PNG outputs or changing `.gitignore`.
- New `check` rules beyond running the existing checker and fixing the three piece-1 gaps named in the intent.

## Open questions
- The approved documents do not name the new canvas module’s public function or the autouse fixture. Assumption: the CLI `canvas` command is the public interface, and implementation names are internal.
- The `card-<name>` mapping for newly generated character/prop cards and scene→card edges is not defined. Assumption: reused cards keep the ids from the existing `films/001-walter-dad/story.canvas`; new cards use `card-<id>` and every generated scene links every character/prop id returned for its page.
- The scene slug rule is not fully defined. Assumption: slug is the scene title lowercased with non-alphanumeric runs replaced by `-` and trimmed.
- Multiple source photos are assumed to be pages in filename order, with scenes ordered across pages in that processing order.
- If `story.generated.canvas` already exists, `--force` is assumed to overwrite it while never touching `story.canvas`.
- No `sources/*.jpg` and a vision reply with `scenes: []` are assumed to be bad input: exit 2 and write no canvas.
- A missing/small bbox is assumed to mean no crop file and no `sk-<scene>` canvas node.
- The allowed `status` value is not given. Assumption: generated scenes use `status: draft`.
- The docs do not define how multiple characters/props map to the singular `character`/`prop` scene front-matter fields; the two-scene acceptance case assumes one character and one prop per page reply.
