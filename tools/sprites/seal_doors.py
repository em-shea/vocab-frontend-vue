"""The locked hall doors that hide a hero before the reveal (free, local).

    python seal_doors.py   # -> v2/src/assets/sprites/hall-doors.png  (64x67, the two leaves)
                           #    v2/src/assets/sprites/hall-board.png  (64x21, the name board)
                           #    v2/src/assets/sprites/hall-lock.png   (22x11, the padlock)

From chapter 1 of the novel: the Hall of Subduing Demons (伏魔殿) has
「兩扇朱紅槅子」, two vermilion lattice doors (槅扇 / Song 格子門), locked with
an arm-thick lock (肐膊大鎖), under a lacquered name board; forcing them open
lets the 108 stars, the heroes, out into the world.

Three pieces, so the card can animate them apart: the name board, with
伏魔之殿 in 12 px pixel characters, lifts away (the characters come from
Fusion Pixel Font, 12 px, by TakWolf, under the SIL Open Font License; see
input/fonts/fusion-pixel/OFL.txt); the lock is a separate sprite
that breaks off and falls; the doors image splits down the middle so each
leaf slides aside. Stacked, board over doors, they make the
card's 63:88 shape (drawn 64 wide).

Each leaf is drawn from the user's photos of real 槅扇: a carved top panel, a
tall lattice (格心) with gold edging, a carved waist band holding an iron ring
by the seam, and a plain lower panel (裙板). The holes in the lattice are
transparent so the card can glow light through them. The lock is the
traditional Chinese spring padlock (簧片锁) in bronze: a horizontal body with
a long straight shackle through the two rings.

All three are aged with a fixed random seed: worn lacquer and gold, mud
splashed up the bottom of the doors, green verdigris on the bronze lock.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "v2" / "src" / "assets" / "sprites"
W = 64
BOARD_H, DOORS_H = 21, 67
INK = (15, 18, 34)
BEAM = (58, 26, 18)        # frame wood
LACQUER = (122, 34, 22)    # door face: deep, old red
LACQUER_DARK = (90, 25, 17)
LACQUER_LIGHT = (150, 48, 30)
BOARD = (84, 20, 14)       # the name board's deeper red
GOLD = (217, 169, 63)
GOLD_DARK = (150, 110, 40)
GOLD_LIGHT_TEXT = (242, 210, 122)
BRONZE = (150, 104, 52)
BRONZE_LIGHT = (198, 152, 84)
BRONZE_DARK = (92, 62, 34)
PATINA = (86, 146, 118)    # verdigris
PATINA_DARK = (56, 104, 84)
MUD = (72, 44, 30)
MUD_DARK = (50, 32, 24)
CLEAR = (0, 0, 0, 0)
FONT = HERE / "input" / "fonts" / "fusion-pixel" / "fusion-pixel-12px-monospaced-zh_hans.ttf"
SEED = 108

# One 6x6 tile of the lattice: a square grid with a diamond in each cell,
# 1 = bar, 0 = a hole. The field is 6k + 1 wide and tall so it closes evenly.
TILE = np.array([
    [1, 1, 1, 1, 1, 1],
    [1, 0, 0, 1, 0, 0],
    [1, 0, 1, 0, 1, 0],
    [1, 1, 0, 0, 0, 1],
    [1, 0, 1, 0, 1, 0],
    [1, 0, 0, 1, 0, 0],
])
RING_Y = 44  # the iron rings' centre row in the doors image; the lock hangs here


def panel(d, box, fill=LACQUER, edge=GOLD):
    """A sunk panel: gold edged, shaded inside along the top and left."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=fill, outline=edge)
    d.line([x0 + 1, y0 + 1, x1 - 1, y0 + 1], fill=LACQUER_DARK)
    d.line([x0 + 1, y0 + 1, x0 + 1, y1 - 1], fill=LACQUER_DARK)


def leaf(img, x0, x1, ring_x):
    d = ImageDraw.Draw(img)
    d.rectangle([x0, 1, x1, DOORS_H - 4], fill=LACQUER)
    d.line([x0, 1, x0, DOORS_H - 4], fill=LACQUER_LIGHT)      # lit left edge
    d.line([x1, 1, x1, DOORS_H - 4], fill=LACQUER_DARK)       # shaded right edge
    l, r = x0 + 4, x1 - 4
    panel(d, [l, 2, r, 5])
    top, bot = 8, 40  # lattice frame; the field inside is 31 rows (6 x 5 + 1)
    d.rectangle([l, top, r, bot], outline=GOLD)
    a = np.array(img)
    for y in range(top + 1, bot):
        for x in range(l + 1, r):
            if TILE[(y - top - 1) % 6, (x - l - 1) % 6]:
                a[y, x] = (LACQUER_LIGHT if (y - top) % 6 == 1 else LACQUER) + (255,)
            else:
                a[y, x] = CLEAR
    img.paste(Image.fromarray(a))
    d = ImageDraw.Draw(img)
    panel(d, [l, 42, r, 46])
    panel(d, [l, 49, r, DOORS_H - 7])
    d.rectangle([l + 3, 52, r - 3, DOORS_H - 10], outline=LACQUER_DARK)
    # The iron ring (门鼻) the lock's shackle passes through, by the seam.
    d.ellipse([ring_x - 2, RING_Y - 2, ring_x + 2, RING_Y + 2], outline=BRONZE_DARK)
    d.point([(ring_x - 1, RING_Y - 2), (ring_x - 2, RING_Y - 1)], fill=BRONZE_LIGHT)


def wear(img, rng, swaps):
    """Swap a share of each colour for a worn one: {colour: (worn, share)}."""
    a = np.array(img)
    rgb = a[..., :3]
    for colour, (worn, share) in swaps.items():
        hit = (rgb == colour).all(-1) & (a[..., 3] > 0) & (rng.random(a.shape[:2]) < share)
        a[hit, :3] = worn
    return Image.fromarray(a)


def mud(img, rng, depth=16):
    """Mud splashed up the bottom: blobs, thicker and denser towards the ground."""
    a = np.array(img)
    h, w = a.shape[:2]
    for _ in range(14):
        t = rng.random() ** 2.2                     # most splashes low down
        cy = h - 4 - int(t * depth)
        cx = int(rng.integers(1, w - 1))
        r = 1 if rng.random() < 0.7 else 2
        colour = MUD_DARK if t < 0.25 and rng.random() < 0.6 else MUD
        for y in range(cy - r + 1, cy + r):
            for x in range(cx - r + 1, cx + r):
                if 0 <= y < h and 0 <= x < w and a[y, x, 3] and abs(y - cy) + abs(x - cx) < r + 1:
                    a[y, x, :3] = colour
    # A solid band of grime along the very bottom of the leaves.
    for y in range(h - 6, h - 3):
        for x in range(w):
            if a[y, x, 3] and rng.random() < (y - (h - 7)) / 20:
                a[y, x, :3] = MUD_DARK
    return Image.fromarray(a)


def doors():
    img = Image.new("RGBA", (W, DOORS_H), BEAM)
    d = ImageDraw.Draw(img)
    d.line([0, 0, 0, DOORS_H - 1], fill=INK)
    d.line([W - 1, 0, W - 1, DOORS_H - 1], fill=INK)
    d.line([1, DOORS_H - 3, W - 2, DOORS_H - 3], fill=INK)   # threshold
    d.line([0, DOORS_H - 1, W - 1, DOORS_H - 1], fill=INK)
    leaf(img, 3, 31, 28)
    leaf(img, 32, 60, 35)
    ImageDraw.Draw(img).line([31, 1, 31, DOORS_H - 4], fill=INK)  # the seam
    rng = np.random.default_rng(SEED)
    img = wear(img, rng, {LACQUER: (LACQUER_DARK, 0.04), LACQUER_LIGHT: (LACQUER, 0.15),
                          GOLD: (GOLD_DARK, 0.2)})
    img = mud(img, rng)
    img.save(OUT / "hall-doors.png")


def board():
    """The lintel with the hall's name board; the card writes the name on it."""
    img = Image.new("RGBA", (W, BOARD_H), BEAM)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, BOARD_H - 1], outline=INK)
    d.line([1, 1, W - 2, 1], fill=LACQUER_DARK)
    d.rectangle([3, 2, 60, 19], fill=INK)                # board shadow and outline
    d.rectangle([4, 2, 59, 18], fill=GOLD_DARK)
    d.rectangle([5, 3, 58, 17], fill=BOARD)
    d.line([5, 3, 58, 3], fill=GOLD)                     # lit top edge of the gold frame
    # The name, in a 12 px pixel font drawn at its native size (no
    # antialiasing), one character every 13 px across the board's face.
    font = ImageFont.truetype(str(FONT), 12)
    text = Image.new("L", (W, BOARD_H), 0)
    t = ImageDraw.Draw(text)
    t.fontmode = "1"
    for i, ch in enumerate("伏魔之殿"):
        t.text((6 + i * 13, 4), ch, font=font, fill=255)
    d.line([1, BOARD_H - 1, W - 2, BOARD_H - 1], fill=INK)
    rng = np.random.default_rng(SEED + 1)
    img = wear(img, rng, {GOLD: (GOLD_DARK, 0.2), BOARD: ((70, 17, 12), 0.08), BEAM: ((44, 20, 14), 0.1)})
    # Weather: rain streaks run down from the board's top edge, grime gathers
    # in its lower corners, and the lacquer has faded in patches.
    a = np.array(img)
    streak = (48, 12, 9)
    faded = (112, 38, 26)
    face = (a[..., :3] == BOARD).all(-1)
    for _ in range(5):
        cx, cy = int(rng.integers(8, 56)), int(rng.integers(6, 16))
        for y in range(cy - 1, cy + 2):
            for x in range(cx - 2, cx + 3):
                if face[y, x] and rng.random() < 0.55:
                    a[y, x, :3] = faded
    for x in rng.choice(np.arange(6, 58), size=7, replace=False):
        for y in range(4, 4 + int(rng.integers(3, 9))):
            if rng.random() < 0.8:
                a[y, x, :3] = streak
    for cx, cy in ((6, 16), (57, 16)):
        for y in range(cy - 3, cy + 1):
            for x in range(cx - 3, cx + 4):
                if 5 <= x <= 58 and 4 <= y <= 17 and rng.random() < 0.45 - 0.08 * abs(x - cx):
                    a[y, x, :3] = streak
    img = Image.fromarray(a)
    img.paste(GOLD_LIGHT_TEXT, (0, 0), text)  # after the wear, so the name stays crisp
    img.save(OUT / "hall-board.png")


def lock():
    """A horizontal bronze spring padlock, a straight shackle along the top."""
    img = Image.new("RGBA", (22, 11), CLEAR)
    d = ImageDraw.Draw(img)
    d.rectangle([1, 0, 20, 2], fill=INK)                 # shackle bar, outlined
    d.line([2, 1, 19, 1], fill=BRONZE_LIGHT)
    d.rectangle([3, 3, 18, 10], fill=INK)                # body, outlined
    d.rectangle([4, 3, 17, 9], fill=BRONZE)
    d.line([4, 4, 17, 4], fill=BRONZE_LIGHT)
    d.line([4, 9, 17, 9], fill=BRONZE_DARK)
    d.rectangle([4, 4, 5, 9], fill=BRONZE_DARK)          # end cap, where the key goes in
    d.point([(5, 6)], fill=INK)
    for x in (9, 13):                                    # bands round the body
        d.line([x, 4, x, 8], fill=BRONZE_DARK)
    # Verdigris: a little in the lower corners at each end, where it builds up
    # on real bronze, and a fleck or two along the bottom edge between them.
    a = np.array(img)
    for x, y, colour in ((4, 8, PATINA), (4, 9, PATINA_DARK), (5, 9, PATINA),
                         (17, 8, PATINA), (17, 9, PATINA_DARK), (16, 9, PATINA),
                         (11, 9, PATINA), (8, 8, PATINA)):
        a[y, x, :3] = colour
    Image.fromarray(a).save(OUT / "hall-lock.png")


def main():
    doors()
    board()
    lock()
    old = OUT / "sealed-doors.png"
    if old.exists():
        old.unlink()  # replaced by the three pieces above
    print(f"wrote hall-doors.png ({W}x{DOORS_H}), hall-board.png ({W}x{BOARD_H}), hall-lock.png (22x11) in {OUT}")
    print(f"the lock's top row in the 88-row stack: {BOARD_H + RING_Y - 1}")


if __name__ == "__main__":
    main()
