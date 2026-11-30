"""Restore the blank face on animated frames (free, local).

    python fix_faces.py output/idle/style-v2-run2-guan-sheng-15 [more dirs...]

Animation models tend to draw eyes onto blank faces. frame-0 is the untouched
input: its face is the paper-coloured pixels in the head area. For each later
frame, find how far the head moved (best match within +-2 px), then paste
frame-0's face, grown by 1 px so brows or a moustache drawn at its edge go too.
Writes frame-N-face.png, strip-face.png and idle-4x-face.gif beside the
originals, which are left alone.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from animate import save_gif

HERE = Path(__file__).resolve().parent
SHIFT = 2
HEAD_SHARE = 0.5  # top share of the figure's height searched for the face
MIN_FACE = 6  # px; smaller light blobs are highlights, not a face


def face_colours(palette="guan-sheng"):
    """The light palette steps: blank faces are drawn in paper or a highlight."""
    strip = Image.open(HERE / "output" / "palette" / f"{palette}.png").convert("RGB")
    cols = [np.array(strip.getpixel((x, 0))) for x in range(strip.width)]
    return [c for c in cols if c @ [0.299, 0.587, 0.114] > 170]


def grow(mask, n=1):
    out = mask.copy()
    for _ in range(n):
        g = out.copy()
        g[1:] |= out[:-1]; g[:-1] |= out[1:]; g[:, 1:] |= out[:, :-1]; g[:, :-1] |= out[:, 1:]
        out = g
    return out


def shifted(a, dx, dy):
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = \
        a[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


def face_mask(f0, palette="guan-sheng", colours=None):
    """The blank face. Light faces: the light blob nearest the body's centre line.
    Skin-coloured faces (colours=[hex, ...]): the topmost blob of those colours,
    since the chest below shares them."""
    opaque = f0[..., 3] > 127
    rows = np.nonzero(opaque.any(1))[0]
    top, bottom = rows[0], rows[-1]
    head = np.zeros_like(opaque)
    head[top:top + int((bottom - top) * HEAD_SHARE) + 1] = True
    cream = np.zeros_like(opaque)
    picks = [np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) for h in colours] if colours else face_colours(palette)
    for c in picks:
        cream |= np.all(f0[..., :3] == c, axis=2)
    cream &= opaque & head
    # The face is the light blob nearest the body's centre line; a raised
    # weapon's blade is light too but sits off to one side.
    torso = opaque[top + int((bottom - top) * 0.4):top + int((bottom - top) * 0.7)]
    body_x = np.median(np.nonzero(torso)[1])
    from crop_refs import components
    labels, n = components(cream, bridge=0)
    blobs = [((np.nonzero(labels == i)[0].min() if colours else abs(np.nonzero(labels == i)[1].mean() - body_x)), i)
             for i in range(1, n + 1) if (labels == i).sum() >= MIN_FACE]
    if not blobs:
        sys.exit("no blank face found in frame-0")
    return labels == min(blobs)[1]


def fix(d):
    d = Path(d)
    paths = sorted(d.glob("frame-[0-9].png"), key=lambda p: int(p.stem.split("-")[1]))
    frames = [np.asarray(Image.open(p).convert("RGBA")).copy() for p in paths]
    f0 = frames[0]
    face = face_mask(f0)
    ys, xs = np.nonzero(face)
    # Grow sideways and up only: the row below the face is beard, which moves
    # with the body, not the head.
    patch = grow(face, 1) & (f0[..., 3] > 127)
    patch[ys.max() + 1:] = False
    print(f"{d.name}: face {face.sum()} px at x{xs.min()}-{xs.max()} y{ys.min()}-{ys.max()}")
    # Track the head by what's level with or above the face (headscarf, hair),
    # never the beard or shoulders below it: those can move while the head doesn't.
    ring = np.zeros_like(face)
    ring[max(ys.min() - 4, 0):ys.min() + 2, max(xs.min() - 3, 0):xs.max() + 4] = True
    ring &= ~grow(face, 1)
    out = [f0]
    for i, f in enumerate(frames[1:], 1):
        best = min(((np.abs(shifted(f0, dx, dy)[..., :3].astype(int) - f[..., :3]).sum(2)
                     * shifted(ring, dx, dy)).sum() + abs(dx) + abs(dy), dx, dy)
                   for dx in range(-SHIFT, SHIFT + 1) for dy in range(-SHIFT, SHIFT + 1))
        _, dx, dy = best
        m = shifted(patch, dx, dy)
        before = (np.abs(f.astype(int) - shifted(f0, dx, dy)).max(2) > 0) & m
        g = f.copy()
        g[m] = shifted(f0, dx, dy)[m]
        out.append(g)
        print(f"  frame {i}: head moved ({dx},{dy}), restored {before.sum()} face pixels")
    imgs = [Image.fromarray(a) for a in out]
    for i, im in enumerate(imgs):
        im.save(d / f"frame-{i}-face.png")
    strip = Image.new("RGBA", (sum(im.width for im in imgs), imgs[0].height))
    for i, im in enumerate(imgs):
        strip.paste(im, (i * im.width, 0))
    strip.save(d / "strip-face.png")
    save_gif(imgs, d / "idle-4x-face.gif", 220)
    return imgs


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        fix(arg)
