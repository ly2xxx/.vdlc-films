# VDLC explain: status

Design: [`docs/vdlc-explain.md`](../../docs/vdlc-explain.md) · Base branch: `main` · State: complete

| Piece | Repository | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- | :-- |
| 1: Read the code | .vdlc-films | `031-vdlc-explain-piece-1-read-the` | [224](https://github.com/ly2xxx/.vdlc-films/issues/224) | [232](https://github.com/ly2xxx/.vdlc-films/pull/232) | merged |
| 2: The map | .vdlc-films | `032-vdlc-explain-piece-2-the-map` | [234](https://github.com/ly2xxx/.vdlc-films/issues/234) | [241](https://github.com/ly2xxx/.vdlc-films/pull/241) | merged |
| 3: The page | .vdlc-films | `033-vdlc-explain-piece-3-the-page` | [243](https://github.com/ly2xxx/.vdlc-films/issues/243) | [247](https://github.com/ly2xxx/.vdlc-films/pull/247) | merged |
| 4: The lines | .vdlc-films | `034-vdlc-explain-piece-4-the-lines` | [249](https://github.com/ly2xxx/.vdlc-films/issues/249) | [253](https://github.com/ly2xxx/.vdlc-films/pull/253) | merged |
| 5: The drawings | .vdlc-films | `035-vdlc-explain-piece-5-the-drawings` | [255](https://github.com/ly2xxx/.vdlc-films/issues/255) | [260](https://github.com/ly2xxx/.vdlc-films/pull/260) | merged |
| 6: The films | .vdlc-films | `036-vdlc-explain-piece-6-the-films` | [262](https://github.com/ly2xxx/.vdlc-films/issues/262) | [267](https://github.com/ly2xxx/.vdlc-films/pull/267) | merged |
| 7: The workflow | .vdlc-films | `037-vdlc-explain-piece-7-the-workflow` | [269](https://github.com/ly2xxx/.vdlc-films/issues/269) | [273](https://github.com/ly2xxx/.vdlc-films/pull/273) | merged |
| 8: The skill and the setup | vdlc-plugin, .vdlc-films | none, instructions only | | [vdlc-plugin 9](https://github.com/ly2xxx/vdlc-plugin/pull/9), [275](https://github.com/ly2xxx/.vdlc-films/pull/275) | merged |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

Decisions (Yang, Dec 25, 2026): the design is approved, with the rule that the setup's film,
cartoon and show steps stay word for word. Claude builds piece by piece and merges when green.
The first real guide is the film studio's, for Yang to examine the next day.

## Next

Nothing left to build. The film studio's guide, [yang_film_studio 190](https://github.com/ly2xxx/yang_film_studio/pull/190), is filmed; Yang looks at it and decides about the merge.

## Deviations and follow-ups

- Piece 1: a value is hidden when it looks like a secret, not after every name with KEY in it. The secret scan
  stopped it on two values invented for a test; both are named by fingerprint in `.gitleaksignore`.
- `timeline.py` moved from piece 6 to piece 5: the stills need it.
- Piece 2: the refusal of a private repository is in the workflow (piece 7), before anything is read, not in the command. An outside
  part has a sentence and a quote like any other. The scan stopped the plan for an invented key; the rules now forbid them.
- Piece 4: the film for everyone also shows parts that the journey doesn't pass (`rooms`), or the studio's shows would be missing.
- After piece 8: the first real guide left out the studio's shows and its lines were dull; [276](https://github.com/ly2xxx/.vdlc-films/pull/276)
  changed both prompts. The second had the shows, but clipped sentences; [278](https://github.com/ly2xxx/.vdlc-films/pull/278) asks for whole
  ones. That change has not met the model yet. The studio's final map and lines were corrected by hand.
- Whole suite on `main` at the close: 1161 passed, 32 skipped.
