# I Was Framed

[![Make.Fun competition](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![Rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/joyrichh/makefun-u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/rank.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![Reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/joyrichh/makefun-u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/reward.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)

Bounty: https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1

A golden retriever sits dead-centre in the wreckage of a sofa cushion —
chin up, front paws planted like a statue of innocence, eyes slid hard
sideways toward the torn cushion, fluff stuck to its head, nose, ear and
tail tip. The cushion carcass lies on the rug to its left, stuffing still
spilling out; a paw-print trail leads down the surviving cushion, through
the fluff, and ends exactly at its paw. Even the picture frames are crooked.
The caption, delivered deadpan on a plaque: **"I was framed."**

## Why this one

The joke is built to read in under a second, at thumbnail size: one
oversized proud dog, one exploded cushion, one evidence trail, one line of
denial. Everything else — the side-eye, the fluff wig, the single guilty
fang, the wagging tail that betrays him — is expression layered on that
single glance, in a limited palette (gold dog, teal sofa, white fluff) so
the suspect pops against the crime scene. It is drawn programmatically with
Pillow, no image model: layered cartoon shapes, clustered-ellipse stuffing,
supersampled 2x and downscaled for clean edges.

## Running

```sh
python3 main.py
```

Writes one 1024x1024 PNG (<= 1 MiB) to `/output/entry.png`
(`$MAKEFUN_OUTPUT_DIR` or an argv path can override the destination for
local testing). Python 3 + Pillow, deterministic; in a sandbox without
Pillow it falls back to the bundled `entry.png`, the exact output of this
same drawing code.
