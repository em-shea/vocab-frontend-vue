"""Draw a hero's head mask for idle.py --head (free, local).

    head_mask.py <sprite> --neck ROW [--pad 3] [--exclude MASK ...] --out mask.png

The head is the face's skin (the skin-coloured blob nearest the top of the
figure) plus everything connected to it above the neck row that stays within
`pad` columns of the face: hair, hat, ears. Below the neck row only the beard
follows, as far as pixels in the head's own dark colours stay joined to it
within the face's columns. Pixels in --exclude masks (weapons held beside the
head) are never part of the head.

Look at every mask before using it: an overlay sheet is the quickest check.
"""
import argparse
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image



def skinlike(c):
    r, g, b = (int(v) for v in c)
    return r > 150 and r >= g >= b and r - b > 25 and r - b < 120


def head_mask(img, neck, pad=5, exclude=None, skin_hex=None, beard=10):
    a = np.asarray(img.convert("RGBA"))
    h, w = a.shape[:2]
    op = a[..., 3] > 127
    if exclude is not None:
        op &= ~exclude
    rgb = [[tuple(int(v) for v in a[y, x, :3]) for x in range(w)] for y in range(h)]
    top = int(np.nonzero(op.any(1))[0][0])
    # face: skin pixels in the top part of the figure, the most common skin colour
    if skin_hex:
        sk = tuple(int(skin_hex.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    else:
        skin = Counter(rgb[y][x] for y in range(top, neck) for x in range(w) if op[y, x] and skinlike(rgb[y][x]))
        if not skin:
            raise SystemExit("no skin found above the neck row; pass --skin HEX")
        sk = skin.most_common(1)[0][0]
    face = [(x, y) for y in range(top, neck) for x in range(w) if op[y, x] and rgb[y][x] == sk]
    fy = min(y for _, y in face)
    face = {(x, y) for x, y in face if y < fy + 6}
    # the largest joined patch of that skin is the face; a raised fist beside it is not
    best, seen = [], set()
    for p in face:
        if p in seen:
            continue
        comp, st = [], [p]
        seen.add(p)
        while st:
            q = st.pop()
            comp.append(q)
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (q[0] + d[0], q[1] + d[1])
                if n in face and n not in seen:
                    seen.add(n)
                    st.append(n)
        if len(comp) > len(best):
            best = comp
    face = best
    x0, x1 = min(x for x, _ in face) - pad, max(x for x, _ in face) + pad
    m = np.zeros((h, w), bool)
    stack = list(face)
    for p in stack:
        m[p[1], p[0]] = True
    while stack:
        x, y = stack.pop()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and top <= ny < neck and x0 <= nx <= x1 and op[ny, nx] and not m[ny, nx]:
                    m[ny, nx] = True
                    stack.append((nx, ny))
    # beard: the head's dark colours, joined to it, below the neck within the face's columns
    dark = Counter(rgb[y][x] for y in range(top, neck) for x in range(w) if m[y, x] and rgb[y][x] != sk)
    dark = {c for c in dark if sum(c) < 3 * 0x70}
    fx0, fx1 = x0 + pad - 1, x1 - pad + 1
    for y in range(neck, min(h, neck + beard)):
        row = [x for x in range(fx0, fx1 + 1) if op[y, x] and rgb[y][x] in dark and (m[y - 1, max(0, x - 1):x + 2]).any()]
        if len(row) < 2:  # a beard row is at least 2 px; a 1 px line is a chest outline or tattoo
            break
        for x in row:
            m[y, x] = True
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sprite")
    ap.add_argument("--neck", type=int, required=True, help="first row below the chin (the old neck cut)")
    ap.add_argument("--pad", type=int, default=5, help="columns hair may spread beyond the face")
    ap.add_argument("--exclude", nargs="*", default=[])
    ap.add_argument("--beard", type=int, default=10, help="most rows the beard may run below the neck row (0: no beard)")
    ap.add_argument("--skin", help="the face's colour, when it isn't a light skin tone (Li Kui: 765752)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    img = Image.open(a.sprite).convert("RGBA")
    ex = None
    for p in a.exclude:
        e = np.asarray(Image.open(p).convert("RGBA"))[..., 3] > 0
        ex = e if ex is None else ex | e
    m = head_mask(img, a.neck, a.pad, ex, a.skin, a.beard)
    out = np.zeros_like(np.asarray(img))
    out[m] = np.asarray(img)[m]
    Image.fromarray(out).save(a.out)
    print(f"{Path(a.out).name}: {int(m.sum())} px")


if __name__ == "__main__":
    main()
