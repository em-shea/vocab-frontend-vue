"""Temple doors for the reveal from PixelLab bitforge (paid, 1 generation each).

    python doors_gen.py --seeds 1 2 3 4   # -> output/doors/doors-s<seed>.png (64x88)

Starts from the hand-drawn doors (seal_doors.py writes sealed-doors.png), so
the seam stays in the middle and the card can still split the image into two
leaves, and holds the colours to that drawing's palette.
"""
import argparse
from pathlib import Path

from PIL import Image

import pixellab as pl

HERE = Path(__file__).resolve().parent
START = HERE.parents[1] / "v2" / "src" / "assets" / "sprites" / "sealed-doors.png"
OUT = HERE / "output" / "doors"
W, H = 64, 88
DESCRIPTION = ("closed ornate Chinese temple double doors, front view filling the frame, vermilion red "
               "lacquer with rows of round gold studs, a round gold boss with a gold ring handle on each "
               "door beside the centre seam, dark wooden frame and lintel, flat pixel art")


def colour_image(src):
    """The drawing's own colours as an 8px-block strip."""
    colours = sorted({c for _, c in src.getcolors(256)})
    strip = Image.new("RGB", (len(colours), 1))
    for x, c in enumerate(colours):
        strip.putpixel((x, 0), c)
    return strip.resize((len(colours) * 8, 8), Image.NEAREST)


def run(seed, start, strength):
    so_far = pl.guard(1)
    print(f"doors seed {seed}: 1 generation (running total {so_far} -> {so_far + 1})")
    body = {
        "description": DESCRIPTION,
        "negative_description": "paper, talisman, text, people, background scenery, blurry",
        "image_size": {"width": W, "height": H},
        "init_image": pl.b64image(start),
        "init_image_strength": strength,
        "color_image": pl.b64image(colour_image(start)),
        "outline": "single color black outline",
        "shading": "medium shading",
        "detail": "highly detailed",
        "view": "side",
        "no_background": False,
        "seed": seed,
    }
    res = pl.post("/create-image-bitforge", body)
    gens = pl.log_spend("create-image-bitforge", res.get("usage"), f"doors seed={seed} strength={strength}")
    pl.decode_image(res["image"]).save(OUT / f"doors-s{seed}.png")
    print(f"  saved {OUT / f'doors-s{seed}.png'}; charged {gens} generations")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", required=True)
    ap.add_argument("--strength", type=int, default=300, help="how closely to keep the starting image (1-999)")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for s in a.seeds:
        if (OUT / f"doors-s{s}.png").exists():
            raise SystemExit(f"doors-s{s}.png exists; pick new seeds so paid results aren't overwritten")
    start = Image.open(START).convert("RGB")
    for s in a.seeds:
        run(s, start, a.strength)


if __name__ == "__main__":
    main()
