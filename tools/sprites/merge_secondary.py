"""Merge secondary motion (a cape, scarf ties) from PixelLab frames into a procedural idle.

    python merge_secondary.py output/style-v2/guan-sheng-05.png \
        --cut-rows 29 53 53 --rigid output/idle/mask-run1-05-glaive.png \
        --pixellab output/idle/style-v2-guan-sheng-05 \
        --region 42 35 64 54 --region 29 46 42 53 --region 11 28 16 40 \
        --sequence 0 1 2 1 --sequence-ms 400 --name run1-05-cape

The body comes from idle.py (pattern and timing as there). Inside each --region
(x0 y0 x1 y1, end-exclusive; repeat for cape, skirt flap, tassel...) the
pixels come from the PixelLab frames listed in
--sequence instead, shifted down with the torso so the cape stays attached. The
secondary layer runs on its own clock (--sequence-ms per frame); the GIF
timeline is the union of both clocks over one full common loop. Isolated
pixels PixelLab added in the region (unlike all 8 neighbours) are cleaned up.
"""
import argparse
from math import lcm
from pathlib import Path

import numpy as np
from PIL import Image

import idle
from animate import save_gif

OUT = Path(__file__).resolve().parent / "output" / "idle"


def clean_orphans(a, region):
    """Replace a pixel unlike all 8 neighbours with their commonest colour."""
    out = a.copy()
    h, w = a.shape[:2]
    for y, x in zip(*np.nonzero(region)):
        if a[y, x, 3] == 0:
            continue
        nb = [tuple(a[y + dy, x + dx]) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
              if (dy or dx) and 0 <= y + dy < h and 0 <= x + dx < w]
        if tuple(a[y, x]) not in nb:
            vals, counts = np.unique(np.array(nb), axis=0, return_counts=True)
            out[y, x] = vals[counts.argmax()]
    return out


def at(times, frames, t):
    """Which frame is showing at time t, given each frame's duration."""
    acc = 0
    for f, ms in zip(frames, times):
        if t < acc + ms:
            return f
        acc += ms
    return frames[-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--cut-rows", type=int, nargs=3, required=True)
    ap.add_argument("--rigid", nargs="+")
    ap.add_argument("--pattern", nargs="+", default=["000", "011", "111"])
    ap.add_argument("--ms", type=int, nargs="+", default=[320, 80, 400])
    ap.add_argument("--pixellab", required=True, help="folder with PixelLab frame-N.png")
    ap.add_argument("--region", type=int, nargs=4, required=True, action="append",
                    metavar=("X0", "Y0", "X1", "Y1"), help="repeat for each moving part")
    ap.add_argument("--sequence", type=int, nargs="+", required=True, help="PixelLab frame order")
    ap.add_argument("--sequence-ms", type=int, default=400)
    ap.add_argument("--name", required=True)
    a = ap.parse_args()

    img = np.asarray(Image.open(a.image).convert("RGBA")).copy()
    img[img[..., 3] == 0] = 0
    segs, _ = idle.bands(img, None, a.cut_rows)
    rigid = None
    for p in a.rigid or []:
        m = np.asarray(Image.open(p).convert("RGBA"))[..., 3] > 0
        rigid = m if rigid is None else rigid | m
    pats = [[int(c) for c in p] for p in a.pattern]

    region = np.zeros(img.shape[:2], bool)
    for x0, y0, x1, y1 in a.region:
        region[y0:y1, x0:x1] = True
    pl = {}
    for i in set(a.sequence):
        f = np.asarray(Image.open(Path(a.pixellab) / f"frame-{i}.png").convert("RGBA")).copy()
        f[f[..., 3] == 0] = 0
        # Only clean pixels PixelLab changed: single-pixel highlights in the
        # original art are deliberate.
        pl[i] = clean_orphans(f, region & np.any(f != img, axis=2))

    body_loop, sec_loop = sum(a.ms), a.sequence_ms * len(a.sequence)
    total = lcm(body_loop, sec_loop)
    sec_ms = [a.sequence_ms] * len(a.sequence)
    cuts = sorted({t for loop, ms in ((body_loop, a.ms), (sec_loop, sec_ms))
                   for k in range(total // loop) for t in np.cumsum([k * loop] + ms[:-1])})
    durs = [b - t for t, b in zip(cuts, cuts[1:] + [total])]

    frames = []
    for t in cuts:
        p = at(a.ms, pats, t % body_loop)
        f = idle.frame(img, segs, p, rigid)
        sec = idle.down(pl[at(sec_ms, a.sequence, t % sec_loop)].copy(), p[1])  # rides the torso
        reg = idle.down(region.copy(), p[1])
        f[reg] = sec[reg]
        frames.append(Image.fromarray(f))

    d = OUT / f"procedural-{a.name}"
    d.mkdir(parents=True, exist_ok=True)
    for i, f in enumerate(frames):
        f.save(d / f"frame-{i}.png")
    save_gif(frames, d / "idle-4x.gif", durs)
    print(f"{len(frames)} frames over {total} ms, durations {durs} -> {d}")


if __name__ == "__main__":
    main()
