"""Entrance animation in code (free, local): drop in, land with a squash, settle.

    python arrive.py hu-sanniang lu-zhishen wu-song li-kui

Reads each hero's chosen sprite and parts (cut rows, weapon masks) from
heroes.json, the same ones idle.py uses. The last frame is the untouched
sprite, which is also the idle's first frame, so the idle can loop straight on.

  fall    the whole figure drops in from above the canvas; a ground shadow
          grows where the feet will land
  land    head, torso and hips squash down 2/2/1 px (legs planted), dust puffs
          at the feet
  recover 1/1/0 px, the dust spreads and thins
  settle  the sprite as drawn

Writes output/arrive/<hero>/frame-N.png, strip.png and arrive-4x.gif, plus
output/arrive/pilot-arrive-then-idle.gif with every hero given.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from animate import save_gif
from idle import bands, frame

HERE = Path(__file__).resolve().parent
OUT = HERE / "output" / "arrive"
DUST = (0xcf, 0xae, 0x98, 255)  # shared paper shadow (blush since 27 Nov)
FALL = [-36, -20, -8]  # px above the landing spot, one frame each
STEPS = [  # (band shifts head/torso/hips, dust spread in px or None, ms)
    ((2, 2, 1), 1, 100),
    ((1, 1, 0), 3, 90),
    ((0, 0, 0), None, 220),
]
FALL_MS = 50


def lift(a, dy):
    out = np.zeros_like(a)
    if dy < 0:
        out[:a.shape[0] + dy] = a[-dy:]
    return out


def ground(a):
    """Bottom row of the figure and the x span of the feet on it."""
    op = a[..., 3] > 127
    bottom = np.nonzero(op.any(1))[0][-1]
    xs = np.nonzero(op[bottom - 1:bottom + 1].any(0))[0]
    return bottom, xs.min(), xs.max()


def shadow(f, bottom, x0, x1, share):
    """A flat ground shadow under where the feet will land, `share` of their span."""
    mid, half = (x0 + x1) / 2, (x1 - x0) / 2 * share
    for x in range(int(round(mid - half)), int(round(mid + half)) + 1):
        if f[bottom, x, 3] == 0:
            f[bottom, x] = DUST


def dust(f, bottom, x0, x1, spread):
    """A puff either side of the feet: two pixels close in, one further out as it thins."""
    puffs = [(spread, 0), (spread + 1, 1)] if spread < 2 else [(spread + 1, 1)]
    for out, up in puffs:
        for x in (x0 - out, x1 + out):
            if 0 <= x < f.shape[1] and f[bottom - up, x, 3] == 0:
                f[bottom - up, x] = DUST


def arrive(slug, hero):
    a = np.asarray(Image.open(HERE / hero["sprite"]).convert("RGBA")).copy()
    a[a[..., 3] < 128] = 0
    parts = hero["parts"]
    segs, _ = bands(a, None, parts["cut_rows"])
    rigid = None
    for p in parts.get("rigid", []):
        m = np.asarray(Image.open(HERE / p).convert("RGBA"))[..., 3] > 0
        rigid = m if rigid is None else rigid | m
    bottom, x0, x1 = ground(a)
    frames, ms = [], []
    for i, dy in enumerate(FALL):
        f = lift(a, dy)
        shadow(f, bottom, x0, x1, (i + 1) / (len(FALL) + 1))
        frames.append(f)
        ms.append(FALL_MS)
    for shifts, spread, t in STEPS:
        f = frame(a, segs, shifts, rigid) if any(shifts) else a.copy()
        f[bottom + 1:] = 0  # staffs and cudgels stay planted
        if spread is not None:
            dust(f, bottom, x0, x1, spread)
        frames.append(f)
        ms.append(t)
    d = OUT / slug
    d.mkdir(parents=True, exist_ok=True)
    imgs = [Image.fromarray(f) for f in frames]
    for i, im in enumerate(imgs):
        im.save(d / f"frame-{i}.png")
    strip = Image.new("RGBA", (a.shape[1] * len(imgs), a.shape[0]))
    for i, im in enumerate(imgs):
        strip.paste(im, (i * a.shape[1], 0))
    strip.save(d / "strip.png")
    save_gif(imgs, d / "arrive-4x.gif", ms)
    print(f"{slug}: {len(imgs)} frames, {sum(ms)} ms -> {d}")
    return imgs, ms


def main():
    heroes = json.loads((HERE / "heroes.json").read_text())
    slugs = sys.argv[1:] or [k for k, v in heroes.items() if isinstance(v, dict) and "parts" in v]
    runs = {s: arrive(s, heroes[s]) for s in slugs}
    # Every hero arriving together, then three loops of their idles.
    idle_ms = [320, 80, 400]
    n = len(next(iter(runs.values()))[0])
    w = next(iter(runs.values()))[0][0].width
    seq, ms = [], []
    for i in range(n):
        c = Image.new("RGBA", (w * len(runs), w))
        for j, (imgs, _) in enumerate(runs.values()):
            c.alpha_composite(imgs[i], (j * w, 0))
        seq.append(c)
        ms.append(next(iter(runs.values()))[1][i])
    idles = [[Image.open(HERE / heroes[s]["parts"]["idle"] / f"frame-{k}.png").convert("RGBA")
              for k in range(3)] for s in runs]
    for _ in range(3):
        for k in range(3):
            c = Image.new("RGBA", (w * len(runs), w))
            for j, fr in enumerate(idles):
                c.alpha_composite(fr[k], (j * w, 0))
            seq.append(c)
            ms.append(idle_ms[k])
    save_gif(seq, OUT / "pilot-arrive-then-idle.gif", ms)
    print(f"wrote {OUT / 'pilot-arrive-then-idle.gif'}")


if __name__ == "__main__":
    main()
