"""Cut individual characters out of the upscaled pixel-art poster.

    python crop_refs.py input/poster.png            # writes the native poster + an index sheet
    python crop_refs.py input/poster.png 3 7 12 15  # also saves those figures as style refs

1. Find the upscale factor and grid offset on each axis from where colour edges
   fall (edges of a nearest-neighbour upscale all land on k*scale + offset).
2. Sample the centre of every cell: the poster at native size.
3. The background is the commonest colour; it becomes transparent.
4. Each connected figure (8-neighbour, small gaps bridged) gets a number on
   output/refs/index.png. Chosen numbers are saved as output/refs/ref-<n>.png,
   tightly cropped, and as ref-<n>-64.png centred on a 64x64 canvas, feet down.
"""
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE / "output" / "refs"
CANVAS = 64


def edge_positions(arr, axis):
    diff = np.any(arr != np.roll(arr, 1, axis=axis), axis=2)
    diff = diff.take(range(1, arr.shape[axis]), axis=axis)
    counts = diff.sum(axis=1 - axis)
    return np.nonzero(counts)[0] + 1, counts[counts > 0]


def find_grid(arr, axis, lo=4.0, hi=32.0):
    """Best (scale, offset) so edges sit on offset + k*scale."""
    pos, w = edge_positions(arr, axis)
    best = (0, None, None)
    for s in np.arange(lo, hi, 0.01):
        phase = (pos % s) / s * 2 * np.pi
        vec = np.sum(w * np.exp(1j * phase)) / w.sum()
        # Bias toward larger scales so 2x harmonics of the real scale lose
        # ties to the real one.
        score = abs(vec) * (1 + 0.002 * s)
        if score > best[0]:
            best = (score, s, (np.angle(vec) % (2 * np.pi)) / (2 * np.pi) * s)
    return best[1], best[2], best[0]


def downsample(img):
    arr = np.asarray(img.convert("RGBA"))
    sx, ox, qx = find_grid(arr, 1)
    sy, oy, qy = find_grid(arr, 0)
    nx = int((arr.shape[1] - ox) // sx)
    ny = int((arr.shape[0] - oy) // sy)
    xs = np.clip((ox + (np.arange(nx) + 0.5) * sx).astype(int), 0, arr.shape[1] - 1)
    ys = np.clip((oy + (np.arange(ny) + 0.5) * sy).astype(int), 0, arr.shape[0] - 1)
    native = arr[ys][:, xs]
    return native, (sx, sy, ox, oy, qx, qy)


def components(mask, bridge=1):
    """Label 8-connected blobs; pixels within `bridge` steps join (weapons, tassels)."""
    h, w = mask.shape
    labels = np.zeros((h, w), int)
    n = 0
    r = 1 + bridge
    for y, x in zip(*np.nonzero(mask)):
        if labels[y, x]:
            continue
        n += 1
        labels[y, x] = n
        q = deque([(y, x)])
        while q:
            cy, cx = q.popleft()
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not labels[ny, nx]:
                        labels[ny, nx] = n
                        q.append((ny, nx))
    return labels, n


def main():
    src = Path(sys.argv[1])
    picks = [int(a) for a in sys.argv[2:]]
    OUT.mkdir(parents=True, exist_ok=True)

    native, (sx, sy, ox, oy, qx, qy) = downsample(Image.open(src))
    print(f"scale x={sx:.2f} y={sy:.2f}, offset ({ox:.1f},{oy:.1f}), "
          f"grid fit {qx:.2f}/{qy:.2f} (1.0 = every edge on the grid)")
    print(f"native size {native.shape[1]}x{native.shape[0]}")

    rgb = native[..., :3].reshape(-1, 3)
    cols, counts = np.unique(rgb, axis=0, return_counts=True)
    bg = cols[counts.argmax()]
    print("background #%02x%02x%02x" % tuple(bg),
          f"({counts.max() / len(rgb):.0%} of pixels), {len(cols)} colours in poster")
    fg = np.any(native[..., :3] != bg, axis=2) & (native[..., 3] > 0)
    rgba = native.copy()
    rgba[~fg, 3] = 0
    Image.fromarray(rgba).save(OUT / "poster-native.png")

    labels, n = components(fg)
    blobs = []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(labels == i)
        if len(ys) < 80:  # specks, text fragments
            continue
        blobs.append((i, xs.min(), ys.min(), xs.max() + 1, ys.max() + 1, len(ys)))
    blobs.sort(key=lambda b: (b[2] // 30, b[1]))  # reading order

    S = 6
    idx = Image.fromarray(native).convert("RGB").resize(
        (native.shape[1] * S, native.shape[0] * S), Image.NEAREST)
    d = ImageDraw.Draw(idx)
    for k, (i, x0, y0, x1, y1, _) in enumerate(blobs, 1):
        d.rectangle([x0 * S, y0 * S, x1 * S - 1, y1 * S - 1], outline=(255, 0, 80), width=2)
        d.rectangle([x0 * S, y0 * S - 14, x0 * S + 22, y0 * S], fill=(255, 0, 80))
        d.text((x0 * S + 3, y0 * S - 13), str(k), fill=(255, 255, 255))
        print(f"  #{k}: {x1 - x0}x{y1 - y0} px at ({x0},{y0})")
    idx.save(OUT / "index.png")
    print(f"{len(blobs)} figures; index sheet at {OUT / 'index.png'}")

    for k in picks:
        i, x0, y0, x1, y1, _ = blobs[k - 1]
        crop = rgba[y0:y1, x0:x1].copy()
        crop[labels[y0:y1, x0:x1] != i, 3] = 0  # drop bits of neighbouring figures
        tight = Image.fromarray(crop)
        tight.save(OUT / f"ref-{k}.png")
        w, h = tight.size
        if max(w, h) > CANVAS:
            print(f"  #{k} is {w}x{h}, larger than {CANVAS}; skipped the padded copy")
            continue
        canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
        canvas.paste(tight, ((CANVAS - w) // 2, CANVAS - h - (CANVAS - h) // 4))
        canvas.save(OUT / f"ref-{k}-{CANVAS}.png")
        print(f"  saved ref-{k}.png ({w}x{h}) and ref-{k}-{CANVAS}.png")


if __name__ == "__main__":
    main()
