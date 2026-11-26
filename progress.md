# progress.md — news-image-20261126

## Design
22 Nov REMAKE layout, re-implemented from scratch in stdlib-only
Python: cream front page, giant serif date header, red stat strip,
9-region count bar, weather strip, 3 large illustrated lead scenes
(Macy's balloon, Mumbai Gateway candle vigil, Geneva chessboard) +
10 illustrated mini cards, dotted numbered world map (13 pins),
23 one-line briefs, DATE CHECK box excluding stale news.

## Stories
36 verified stories from Thursday 26 November 2026 only, across
9 regions (N America 5, S America 2, Europe 8, Middle East 6,
N Africa 2, Sub-Saharan Africa 4, South Asia 3, East Asia 4,
SE Asia 2). Leads: Macy's 100th parade postponed (AP), India marks
18 years since 26/11 (ANI), Gukesh–Sindarov Game 3 (Chess.com).
Weather strip from the Hong Kong Observatory bulletin 22:00 HKT
26 Nov 2026. Full sourcing in STORIES.md / RESEARCH.md; the STORIES
table in main.py matches STORIES.md exactly (verified: 36 rows,
0 mismatches).

## Render check
- `python3 main.py` renders entry.png 1024×1024, 43,727 bytes
  (≤1 MiB), stdlib only (binascii, math, os, struct, sys, zlib).
- Deterministic: two consecutive runs produce byte-identical output
  (sha256 12c8127dd4b7e456e67b8368e3874ded8543112c6e4338122f8cee4308f70e38).
- Also written to /output/entry.png (same sha256).
- Visually checked at full page and at 2× zoom on the card rows:
  headlines, summaries, briefs, map pins and DATE CHECK box are all
  legible with no overlapping text (fixed headline line-height 14→16
  and brief column widths after the first render).
- main.py authored in 3 separate writing steps (base + scenes +
  data/layout), own structure and wording; no other entry's code
  copied.

## Status
Authoring DONE. No git init, no GitHub repo, no bundle, no submit —
handed to the parent for the pipeline.
