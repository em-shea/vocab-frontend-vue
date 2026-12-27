"""Procedural idle (free, local): breathe a sprite by shifting body bands a pixel.

    python idle.py output/style-v2-run2/guan-sheng-15.png [--lines 0.28 0.55 0.78]
                   [--pattern 000 110 111 110]

The figure is cut at three lines (fractions of its height from the top of the
figure): neck, waist and knee, giving four bands: head, torso, hips, legs. Each
frame of --pattern gives the downward shift of head/torso/hips; legs never move,
so the feet stay planted. Where an upper band has moved further than the one
below, the seam compresses (the upper band overlaps); where it has moved less
(a head lagging the body on the way down), the seam stretches and the gap is
filled by repeating the lower band's top row. Bands are painted bottom-up, so
the upper band wins at the seam.

Best practice (Slynyrd, Pixelblog 52): everything is anchored to the torso; the
head moves with it and only lags a frame where the motion turns. The default
(chosen on Guan Sheng) lags the head only on the way down: up 320 ms, body
down with head held 80 ms, all down 400 ms, then everything rises together.

--rigid MASK.png marks pixels (any opaque pixel in the mask) that move with the
torso wherever they sit, e.g. a weapon blade that hangs below the waist: held
in the hands, it should move with them, not get cut at a seam.

--head MASK.png marks the head: hair, hat, face and beard. Use it on every
hero. Only these pixels move as the head; everything else above the waist
(shoulders, collar, a weapon beside the head) moves with the torso, and the
neck cut is ignored. Without it the head is a whole band of rows, which drags
the tops of the shoulders and weapon heads along with the head, and the seam
stretch repeats the row under the cut, so a mouth there turns two pixels tall
(Emily, 27 Dec: Qin Ming's shoulders, Liu Tang's mouth). When the head lags the
body, any pixel touching the head that would open up keeps its original colour.

--still MASK.png marks pixels that never move, drawn behind the figure: a
banner planted on the ground beside him, gripped in one hand.

--seam-legs HEX... (e.g. f1dccb): on the knee cut row, wherever a dipped band
above has brought one of these colours down over the legs, show the legs' own
pixel instead. Lu Zhishen: when his robe dips, the bare shin at each end of
the hem would cover the top blue row of his leg wraps.

Outputs go to output/idle/procedural-<name>/: frames, strip and idle-4x.gif.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from animate import save_gif

HERE = Path(__file__).resolve().parent
OUT = HERE / "output" / "idle"


def bands(a, lines, cut_rows=None):
    rows = np.nonzero((a[..., 3] > 127).any(1))[0]
    top, bottom = rows[0], rows[-1] + 1
    cuts = list(cut_rows) if cut_rows else [top + round(f * (bottom - top)) for f in lines]
    edges = [0] + cuts + [a.shape[0]]
    return [(edges[i], edges[i + 1]) for i in range(4)], cuts


def down(part, s):
    if s:
        part = np.roll(part, s, axis=0)
        part[:s] = 0
    return part


def frame(a, segs, shifts, rigid=None, seam_legs=(), still=None, head=None):
    body = a.copy()
    if rigid is not None:
        body[rigid] = 0
    if still is not None:
        body[still] = 0
    if head is not None:
        if rigid is not None:
            head = head & ~rigid
        if still is not None:
            head = head & ~still
        body[head] = 0
    out = np.zeros_like(a)
    s_all = list(shifts) + [0]
    for i in reversed(range(len(segs))):
        (y0, y1), s = segs[i], s_all[i]
        if y0 == y1:
            continue
        part = np.zeros_like(a)
        n = min(y1 + s, a.shape[0]) - (y0 + s)
        part[y0 + s:y0 + s + n] = body[y0:y0 + n]
        # Stretch: the band above moved less, so repeat this band's top row
        # into the gap between them, but only under the band above (the
        # neck); shoulders wider than the head leave the gap empty, or their
        # top edge would look pinned in place.
        above = s_all[i - 1] if i else s
        if head is not None and i == 1:
            above = s  # the torso reaches the top; the head is painted separately
        joined = body[max(y0 - 1, 0)][..., 3] > 0
        for k in range(max(s - above, 0)):
            part[y0 + above + k][joined] = body[y0][joined]
        m = part[..., 3] > 0
        out[m] = part[m]
    if head is not None:
        part = np.zeros_like(a)
        part[head] = a[head]
        part = down(part, shifts[0])
        m = part[..., 3] > 0
        out[m] = part[m]
        # A lagging head leaves gaps where the body or a held prop moved down
        # away from it (below the chin and beard, a weapon passing behind the
        # hair): repeat the original pixel wherever it touches the head.
        near = np.zeros_like(head)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                near |= np.roll(np.roll(head, dy, 0), dx, 1)
        gap = near & ~head & (out[..., 3] == 0) & (a[..., 3] > 0)
        out[gap] = a[gap]
    if rigid is not None:
        part = np.zeros_like(a)
        part[rigid] = a[rigid]
        part = down(part, shifts[1])  # moves with the torso, i.e. the hands
        m = part[..., 3] > 0
        out[m] = part[m]
    knee = segs[-1][0]
    if seam_legs and shifts[2] and knee < a.shape[0]:
        row, legs = out[knee], a[knee]
        hit = np.isin(row[:, :3].view([("", row.dtype)] * 3).ravel(),
                      np.array([tuple(c) for c in seam_legs], dtype=row.dtype).view([("", row.dtype)] * 3).ravel())
        hit &= (row[:, 3] > 0) & (legs[:, 3] > 0)
        row[hit] = legs[hit]
    if still is not None:
        m = still & (out[..., 3] == 0)
        out[m] = a[m]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--lines", type=float, nargs=3, default=[0.28, 0.55, 0.78],
                    help="neck, waist, knee as fractions of the figure height")
    ap.add_argument("--pattern", nargs="+", default=["000", "011", "111"],
                    help="per frame: head/torso/hips shift in px, e.g. 011 = head lags the body")
    ap.add_argument("--cut-rows", type=int, nargs=3, metavar=("NECK", "WAIST", "KNEE"),
                    help="exact cut rows instead of --lines (e.g. first beard row, row below the hem)")
    ap.add_argument("--rigid", nargs="+", help="mask PNG(s): opaque pixels move with the torso")
    ap.add_argument("--head", nargs="+", help="mask PNG(s): the head, hat and beard, which alone move as the head")
    ap.add_argument("--still", help="mask PNG: opaque pixels never move, drawn behind the figure")
    ap.add_argument("--ms", type=int, nargs="+", default=[320, 80, 400],
                    help="per-frame durations (one value applies to all)")
    ap.add_argument("--name", help="output folder suffix (default: image name)")
    ap.add_argument("--seam-legs", nargs="+", default=[],
                    help="hex colours a dipped hem may not bring over the legs' top row (see above)")
    a = ap.parse_args()

    src = Path(a.image)
    img = np.asarray(Image.open(src).convert("RGBA")).copy()
    segs, cuts = bands(img, a.lines, a.cut_rows)
    pats = [[int(c) for c in p] for p in a.pattern]
    for p in pats:
        if len(p) != 3:
            raise SystemExit(f"bad pattern {p}: three digits, head/torso/hips")
    ms = a.ms * len(pats) if len(a.ms) == 1 else a.ms
    if len(ms) != len(pats):
        raise SystemExit("give one --ms value, or one per frame")
    d = OUT / f"procedural-{a.name or src.parent.name + '-' + src.stem}"
    d.mkdir(parents=True, exist_ok=True)
    rigid = None
    for path in a.rigid or []:
        m = np.asarray(Image.open(path).convert("RGBA"))[..., 3] > 0
        rigid = m if rigid is None else rigid | m
    still = None
    if a.still:
        still = np.asarray(Image.open(a.still).convert("RGBA"))[..., 3] > 0
    head = None
    for path in a.head or []:
        m = np.asarray(Image.open(path).convert("RGBA"))[..., 3] > 0
        head = m if head is None else head | m
    if head is not None:
        segs[1] = (0, segs[1][1])  # the torso runs to the top; the head is the mask
        segs[0] = (0, 0)
    seam = [tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) for h in a.seam_legs]
    frames = [Image.fromarray(frame(img, segs, p, rigid, seam, still, head)) for p in pats]
    for i, f in enumerate(frames):
        f.save(d / f"frame-{i}.png")
    strip = Image.new("RGBA", (img.shape[1] * len(frames), img.shape[0]))
    for i, f in enumerate(frames):
        strip.paste(f, (i * img.shape[1], 0))
    strip.save(d / "strip.png")
    save_gif(frames, d / "idle-4x.gif", ms)
    neck = "head mask" if head is not None else "neck"
    print(f"cuts at rows {cuts} ({neck}, waist, knee); {len(frames)} frames -> {d}")


if __name__ == "__main__":
    main()
