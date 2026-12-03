"""Sway a held prop on top of a procedural idle (free, local).

    python sway.py output/idle/procedural-wu-03 --mask output/idle/mask-wu-03-fan.png --dx 0 -1 1

idle.py breathes a sprite by moving bands up and down; it can't make Wu Yong
fan himself. This takes an idle's frames and, in each frame, moves the masked
prop (any opaque pixel in --mask, as drawn in the source sprite) sideways by
that frame's --dx, on top of where the idle already put it (it should be one
of idle.py's --rigid masks, so it already rises and falls with the hands).
The strip of body it uncovers is filled from the pixel beside it on the far
side, so no hole shows. Rewrites the frames, strip and GIF in place.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from animate import save_gif
from idle import down


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("idle", help="an output/idle/procedural-* folder")
    ap.add_argument("--mask", required=True)
    ap.add_argument("--dx", type=int, nargs="+", required=True, help="sideways shift per frame")
    ap.add_argument("--torso", type=int, nargs="+", default=[0, 1, 1],
                    help="the idle's torso shift per frame (idle.py's pattern middle digit), to find the prop")
    ap.add_argument("--ms", type=int, nargs="+", default=[320, 80, 400])
    a = ap.parse_args()
    d = Path(a.idle)
    paths = sorted(d.glob("frame-*.png"))
    mask = np.asarray(Image.open(a.mask).convert("RGBA"))[..., 3] > 0
    frames = []
    for i, p in enumerate(paths):
        f = np.asarray(Image.open(p).convert("RGBA")).copy()
        m = down(mask.astype(np.uint8)[..., None].repeat(4, -1), a.torso[i])[..., 0] > 0
        dx = a.dx[i]
        if dx:
            prop = np.where(m[..., None], f, 0)
            moved = np.roll(prop, dx, axis=1)
            mm = np.roll(m, dx, axis=1)
            # Uncovered pixels: inside the old prop, outside the moved one. Fill
            # each from its neighbour on the side the prop moved away from.
            hole = m & ~mm
            for y, x in zip(*np.nonzero(hole)):
                sx = x - dx // abs(dx)
                while 0 <= sx < f.shape[1] and hole[y, sx]:
                    sx -= dx // abs(dx)
                f[y, x] = f[y, sx] if 0 <= sx < f.shape[1] and not m[y, sx] else 0
            f[mm] = moved[mm]
        frames.append(Image.fromarray(f))
        frames[-1].save(p)
    strip = Image.new("RGBA", (frames[0].width * len(frames), frames[0].height))
    for i, f in enumerate(frames):
        strip.paste(f, (i * f.width, 0))
    strip.save(d / "strip.png")
    save_gif(frames, d / "idle-4x.gif", a.ms)
    print(f"swayed {len(frames)} frames in {d}")


if __name__ == "__main__":
    main()
