"""Escorts built from Marshal Hong's own sprite: recolored robe, blank face, plain cap or short-winged hat, props."""
from pathlib import Path
from PIL import Image, ImageDraw
K = Path(__file__).resolve().parent
H = lambda h: tuple(int(h[i:i+2], 16) for i in (1, 3, 5)) + (255,)
src = Image.open(K / "inputs/marshal-hong-64.png").convert("RGBA")
ROBE = [H("#3e1a4d"), H("#5b2a6e"), H("#7d4a8f")]
DARK = {H("#1a1a1f"), H("#2a2320"), H("#0f1222")}
SKIN = H("#cfae98")
OL = H("#0f1222")
RAMPS = {"red": ["#482a26", "#6d301b", "#9d674e"], "slate": ["#222d46", "#3a4156", "#505970"],
         "green": ["#34452f", "#566b3c", "#787d55"], "blue": ["#2f4a63", "#4d6f8c", "#6f7a8f"],
         "brown": ["#463a29", "#613823", "#7b6d53"]}
def base(ramp, wings):
    im = src.copy(); p = im.load(); r = [H(c) for c in RAMPS[ramp]]
    for y in range(64):
        for x in range(64):
            c = p[x, y]
            if not c[3]: continue
            if c in ROBE: p[x, y] = r[ROBE.index(c)]
            elif c == H("#6f9a7c"): p[x, y] = r[0]                    # belt
            elif c in (H("#a07a2c"), H("#c9a13b")): p[x, y] = r[0]
            elif c in DARK and 29 <= y <= 41 and 27 <= x <= 39: p[x, y] = SKIN   # beard -> blank face
            elif c == H("#f1dccb") and y < 32: p[x, y] = SKIN
            elif c in DARK and y <= 29 and not (wings[0] <= x <= wings[1]): p[x, y] = (0, 0, 0, 0)  # hat wings
            elif c[:3] == (0x6f, 0x9a, 0x7c) and y < 26: p[x, y] = r[1]
    return im
def pole(d, x, top, bot, col=H("#613823")):
    d.line([(x, top), (x, bot)], fill=OL); d.line([(x + 1, top), (x + 1, bot)], fill=col)
out = {}
im = base("red", (27, 39)); d = ImageDraw.Draw(im)
pole(d, 46, 10, 58); d.rectangle([48, 11, 57, 19], fill=OL); d.rectangle([48, 12, 56, 18], fill=H("#c99a4e")); d.line([(49, 18), (55, 18)], fill=H("#9d7c4c"))
out["banner"] = im
im = base("slate", (27, 39)); d = ImageDraw.Draw(im)
pole(d, 46, 8, 58); d.pieslice([30, 2, 62, 22], 180, 360, fill=OL); d.pieslice([31, 3, 61, 21], 180, 360, fill=H("#c99a4e"))
for x in (36, 41, 46, 51, 56): d.line([(46, 4), (x, 11)], fill=H("#9d7c4c"))
d.line([(31, 12), (61, 12)], fill=OL); out["parasol"] = im
for n, ramp in (("official-1", "green"), ("official-2", "blue"), ("official-3", "brown")):
    out[n] = base(ramp, (20, 46))
for n, im in out.items(): im.save(K / "results/entourage/4" / f"{n}.png")
S = 5; sh = Image.new("RGBA", (6 * 64 * S, 64 * S), (225, 220, 205, 255))
for i, im in enumerate([src] + list(out.values())):
    sh.alpha_composite(im.resize((64 * S, 64 * S), Image.NEAREST), (i * 64 * S, 0))
sh.convert("RGB").save(K / "results/previews/escorts-code-2.png")
