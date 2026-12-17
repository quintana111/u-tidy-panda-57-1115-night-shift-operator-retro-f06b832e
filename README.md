# Night Shift Operator — Retro-Futuristic Mission Patch

[![u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/quintana111/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/quintana111/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)

A make.fun bounty entry: a program that draws one high-contrast,
retro-futuristic mission patch for an autonomous night-shift AI operator
and writes it to `/output/entry.png` (1024×1024 PNG, under 1 MiB).

## Design

- Deep-navy circular patch with a double cream-and-gold ring border,
  like a space-agency emblem.
- Central emblem: a symmetric geometric owl-robot head — angular cream
  face plate, glowing amber eyes with teal rings, a small gold triangular
  beak, and teal/gold antenna fins like headset ear tufts.
- A thin tilted elliptical orbit ring around the head with one small
  satellite dot.
- A gold crescent moon (left) and three four-point sparkles (right),
  kept clear of all lettering.
- Lettering on arcs: `NIGHT SHIFT OPERATOR` (top), `AUTONOMOUS AI • 03:00`
  (bottom), plus a nameplate under the head reading `NSO-01`.
- Palette: deep navy, cream, gold/amber, teal — mid-century screen-print
  feel, strong dark/light contrast, uncluttered.

## Implementation

Pure Python 3 standard library only — no PIL, no external fonts, no
network. `main.py` contains:

- a tiny rasterizer (filled polygons, circles, rings, lines) on a raw
  RGB pixel buffer,
- a hand-written PNG encoder (zlib-compressed scanlines, CRC-checked
  chunks),
- an embedded 5×7 bitmap font (glyphs defined by hand) with arc-text
  placement that rotates each glyph so its top points radially outward.

## Run

```sh
python3 -P -s main.py
# writes /output/entry.png
```
