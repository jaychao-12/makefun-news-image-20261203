[![make.fun](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203)
[![Rank](https://make.fun/badge/news-image-20261203/jaychao-12/makefun-news-image-20261203/rank.svg)](https://make.fun/bounty/news-image-20261203)
[![Reward](https://make.fun/badge/news-image-20261203/jaychao-12/makefun-news-image-20261203/reward.svg)](https://make.fun/bounty/news-image-20261203)

# World News — 3 December 2026, in one image

Submission program for the make.fun bounty
"Sum up 3 December's world news in one image"
(https://make.fun/bounty/news-image-20261203)

- Output: a 1024x1024 PNG, under 1 MiB, summarising 12 stories from
  3 December 2026 — a large lead story (Kyiv under attack), then
  11 more stories in a 3x4 grid, with the date
  "THURSDAY, 3 DECEMBER 2026" in the header and
  "EVENTS OF 3 DECEMBER 2026" in the footer.
- Pure Python standard library only (main.py): it writes its own
  PNG encoder (zlib + struct) and renders text with a built-in
  5x7 bitmap font. No PIL, no numpy, no fonts, no images, no network.
- Deterministic: no timestamps, no randomness, no current time.
  Running it twice produces a byte-identical PNG.

## Run locally

mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py

That writes out/entry.png. If MAKEFUN_OUTPUT_DIR is not set,
it writes ./output/entry.png instead.

## Verify determinism

MAKEFUN_OUTPUT_DIR=/tmp/run1 python3 main.py
MAKEFUN_OUTPUT_DIR=/tmp/run2 python3 main.py
sha256sum /tmp/run1/entry.png /tmp/run2/entry.png

The two hashes must match, and the file must be <= 1,048,576 bytes
and 1024x1024 px.
