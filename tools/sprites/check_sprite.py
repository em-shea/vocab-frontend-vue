"""Flag the problems Emily keeps catching, before she sees them (free, local).

    check_sprite.py output/hua-rong-1/hua-rong-20b.png
    check_sprite.py output/battle/hua-rong-pixminimax-2      # every frame-NN.png

- pale: opaque pixels close to the card colour #E9E1CF or lighter than it. They
  vanish on the card (Ruan Xiaoqi's ankle, Hua Rong's bow hand, white spots on
  Song Wan's and Zhu Gui's skin).
- specks: small islands of 1-3 pixels away from the figure (Ruan Xiaoqi's
  battle move). Trails and effects are bigger than this, so they aren't flagged.

Faces still need a look by eye: this can't tell a mouth from a beard.
"""
import sys
from pathlib import Path

from PIL import Image

CARD = (0xE9, 0xE1, 0xCF)
NEAR = 40  # RGB distance that reads as "the same as the card" at 4x
LUMA = lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def islands(im):
    w, h = im.size
    px = im.load()
    seen, out = set(), []
    for y in range(h):
        for x in range(w):
            if px[x, y][3] < 128 or (x, y) in seen:
                continue
            stack, comp = [(x, y)], []
            seen.add((x, y))
            while stack:
                cx, cy = stack.pop()
                comp.append((cx, cy))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen and px[nx, ny][3] >= 128:
                            seen.add((nx, ny))
                            stack.append((nx, ny))
            out.append(comp)
    return out


def check(path):
    im = Image.open(path).convert("RGBA")
    px = im.load()
    pale = {}
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            d = sum((p - q) ** 2 for p, q in zip((r, g, b), CARD)) ** 0.5
            if d < NEAR or LUMA((r, g, b)) > LUMA(CARD):
                pale.setdefault("%02x%02x%02x" % (r, g, b), []).append((x, y))
    specks = [c for c in islands(im) if len(c) <= 3]
    issues = []
    for hexc, pts in sorted(pale.items(), key=lambda kv: -len(kv[1])):
        issues.append(f"pale #{hexc} x{len(pts)} e.g. {pts[:4]}")
    if specks:
        issues.append(f"specks x{len(specks)} at {[c[0] for c in specks[:6]]}")
    return issues


def main():
    target = Path(sys.argv[1])
    files = sorted(target.glob("frame-*.png")) if target.is_dir() else [target]
    bad = 0
    for f in files:
        issues = check(f)
        if issues:
            bad += 1
            print(f.name)
            for i in issues:
                print("   ", i)
    print(f"{bad} of {len(files)} file(s) flagged")


if __name__ == "__main__":
    main()
