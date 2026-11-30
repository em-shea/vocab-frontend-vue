"""Suggest the neck and hem rows idle.py needs, and draw them for a quick check.

    python mark_parts.py output/style-v2/guan-sheng-05.png [more sprites...]
    python mark_parts.py --palette hu-sanniang output/hu-sanniang-3/hu-sanniang-03-paperface.png
    python mark_parts.py --face-colour "#9d6243" output/wu-song-1/wu-song-22-final.png  # skin-coloured face

Neck: the first row under the blank face where the face's own colour covers
less than 3/4 of the face's width (the beard or collar starts there).
Hem: walking up from the feet, the last row where the figure is still two
legs, each no wider than its foot plus LEG_SLACK px; the row above is skirt or
cape. The feet are found on the lowest row with two runs.
Weapons are not found here: mark them by hand (a mask PNG for --rigid).

Prints `--cut-rows NECK HEM HEM` per sprite and writes <name>-marks-8x.png
beside it under output/marks/.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from fix_faces import face_mask

OUT = Path(__file__).resolve().parent / "output" / "marks"
LEG_SLACK = 1  # px a leg may be wider than its foot before it counts as skirt


def neck_row(a, palette="guan-sheng", colours=None):
    face = face_mask(a, palette, colours)
    ys, xs = np.nonzero(face)
    colours, counts = np.unique(a[face][:, :3], axis=0, return_counts=True)
    skin = colours[counts.argmax()]
    is_skin = np.all(a[..., :3] == skin, axis=2) & (a[..., 3] > 127)
    cols = slice(xs.min(), xs.max() + 1)
    widths = is_skin[:, cols].sum(1)
    widest = widths[ys.min():ys.max() + 1].max()
    y = int(np.argmax(widths == widest))
    while y < a.shape[0] and widths[y] >= 0.75 * widest:
        y += 1
    return y


def runs(row, gap=2):
    """(start, end) of opaque runs, joining runs separated by fewer than `gap` px."""
    xs = np.nonzero(row)[0]
    if not len(xs):
        return []
    out = [[xs[0], xs[0]]]
    for x in xs[1:]:
        if x - out[-1][1] <= gap:
            out[-1][1] = x
        else:
            out.append([x, x])
    return [tuple(r) for r in out]


def hem_row(a):
    op = a[..., 3] > 127
    rows = np.nonzero(op.any(1))[0]
    # The feet: the two widest runs on the lowest row that has two (one foot
    # can sit a row lower than the other).
    bottom = rows[-1]
    while bottom > rows[0] and len(runs(op[bottom])) < 2:
        bottom -= 1
    feet = sorted(runs(op[bottom]), key=lambda r: r[1] - r[0], reverse=True)[:2]
    if len(feet) < 2:
        return rows[-1] + 1
    y = bottom
    while y > rows[0]:
        legs = []
        for f0, f1 in feet:
            hit = [r for r in runs(op[y - 1]) if r[0] <= f1 + 2 and r[1] >= f0 - 2]
            if len(hit) != 1 or (hit[0][1] - hit[0][0]) > (f1 - f0) + LEG_SLACK:
                break
            legs.append(hit[0])
        if len(legs) != 2 or legs[0] == legs[1]:
            break
        y -= 1
    return int(y)


def draw(a, neck, hem, path):
    S = 8
    img = Image.fromarray(a).resize((a.shape[1] * S, a.shape[0] * S), Image.NEAREST)
    bg = Image.new("RGBA", img.size, (143, 162, 200, 255))
    bg.alpha_composite(img)
    d = ImageDraw.Draw(bg)
    for y, label in ((neck, f"neck {neck}"), (hem, f"hem {hem}")):
        d.line([0, y * S, bg.width, y * S], fill=(255, 0, 80), width=2)
        d.text((4, y * S - 14), label, fill=(255, 0, 80))
    bg.save(path)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    args = sys.argv[1:]
    palette = "guan-sheng"
    colours = None
    while args[:1] in (["--palette"], ["--face-colour"]):
        if args[0] == "--palette":
            palette = args[1]
        else:
            colours = (colours or []) + [args[1]]
        args = args[2:]
    for p in args:
        p = Path(p)
        a = np.asarray(Image.open(p).convert("RGBA")).copy()
        a[a[..., 3] == 0] = 0
        neck, hem = neck_row(a, palette, colours), hem_row(a)
        out = OUT / f"{p.parent.name}-{p.stem}-marks-8x.png"
        draw(a, neck, hem, out)
        print(f"{p}: --cut-rows {neck} {hem} {hem}   ({out.name})")


if __name__ == "__main__":
    main()
