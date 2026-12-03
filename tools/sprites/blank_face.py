"""Keep a hero's face blank through a battle move (free, local).

    python blank_face.py output/battle/lin-chong-pixminimax-1 --rows 26 38 --cols 26 44 --beard 240902

PixMiniMax sometimes animates the face (Lin Chong shouts, his mouth opening
as a patch of skin inside his beard). This closes the mouth and touches
nothing else: in every frame, on each row of the head area (--rows, --cols,
generous enough to cover the head wherever it moves), any pixel enclosed by
beard becomes the beard colour: beard to its left and right on its row (no
more than MAX_GAP apart) and beard above and below in its column (within
REACH rows). The mouth can be drawn in any colour (Lin Chong's uses his
cape's browns and orange), so enclosure decides, not colour; pixels at the
beard's edge, like the cape below it, are never enclosed and stay as drawn.
The head wrap, hair, armour and cape keep their own animation.

Writes <run>-blank/: the frames, strip.png and battle-4x.gif, like battle.py.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from animate import save_gif

MAX_GAP = 8  # px: a wider span between beard pixels is the face, not a mouth
REACH = 5  # rows: how far above and below to look for beard (a shout can be 4 rows tall)


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def close_mouth(f, rows, cols, beard):
    is_beard = (f[..., 3] > 0) & (f[..., :3] == beard).all(-1)
    changed = 0
    for y in range(*rows):
        xs = [x for x in range(*cols) if is_beard[y, x]]
        for left, right in zip(xs, xs[1:]):
            if not 1 < right - left <= MAX_GAP:
                continue
            for x in range(left + 1, right):
                up = is_beard[max(y - REACH, 0):y, x].any()
                down = is_beard[y + 1:y + 1 + REACH, x].any()
                if f[y, x, 3] and up and down:
                    f[y, x, :3] = beard
                    changed += 1
    return changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--rows", type=int, nargs=2, required=True, metavar=("Y0", "Y1"))
    ap.add_argument("--cols", type=int, nargs=2, required=True, metavar=("X0", "X1"))
    ap.add_argument("--beard", required=True, help="hex beard colour")
    ap.add_argument("--ms", type=int, default=70)
    a = ap.parse_args()
    run = Path(a.run)
    paths = sorted(run.glob("frame-*.png"))
    beard = hexrgb(a.beard)
    out = run.parent / f"{run.name}-blank"
    out.mkdir(exist_ok=True)
    imgs = []
    for p in paths:
        f = np.asarray(Image.open(p).convert("RGBA")).copy()
        n = close_mouth(f, a.rows, a.cols, beard)
        im = Image.fromarray(f)
        im.save(out / p.name)
        imgs.append(im)
        print(f"{p.name}: {n} mouth pixels closed")
    w, h = imgs[0].size
    strip = Image.new("RGBA", (w * len(imgs), h))
    for i, im in enumerate(imgs):
        strip.paste(im, (i * w, 0))
    strip.save(out / "strip.png")
    save_gif(imgs, out / "battle-4x.gif", a.ms)
    print(f"-> {out}")


if __name__ == "__main__":
    main()
