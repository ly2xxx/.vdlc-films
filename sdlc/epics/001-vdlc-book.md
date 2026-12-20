# VDLC picture book: status

Design: [`docs/vdlc-book.md`](../../docs/vdlc-book.md) · Base branch: `main` · State: in progress

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: Vault loader and check | 001-vdlc-book-piece-1-vault-loader | #3 | #8 | merged |
| 2: Canvas from a sketch photo | | | | planned |
| 3: Script | | | | planned |
| 4: Reference sheets | | | | planned |
| 5: Scene pictures and consistency check | | | | planned |
| 6: Book PDF and manifest | | | | planned |
| 7: The stepped workflow | | | | planned |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Next

Start piece 2.

## Deviations and follow-ups

- Piece 1: no plan deviations. Ollama review concerns carried into piece 2: missing film folder exits 0; tests may write to the real job summary; prop prompt reads every table row. Its PyYAML 6.0.5 concern was wrong (CI installed it).
