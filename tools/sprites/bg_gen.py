"""Story-game backdrops from PixelLab bitforge (paid), at the sprites' pixel scale.

    python bg_gen.py forest --seeds 1 2    # -> output/backdrops/forest-s<seed>.png

A 320x180 stage keeps the 40 px sprites at about a quarter of its height, so
backdrop and figures share one pixel grid when both are scaled up together.
"""
import argparse
from pathlib import Path

from PIL import Image

import pixellab as pl

HERE = Path(__file__).resolve().parent
OUT = HERE / "output" / "backdrops"
W, H = 320, 180

SCENES = {
    "dusk-forest": {
        "description": (
            "side view 2D game background at dusk, everything in shades of deep blue, blue-grey and dark blue-green, "
            "no sunset colours, a dim pale blue sky with no sun, "
            "a dense old mountain forest on a high cliff: on the left a forest path along a rocky ledge close to the "
            "camera, crowded with many trees, gnarled pines with twisting trunks and flat layered pads of needles, "
            "clumps of round-crowned broadleaf trees and tall bamboo, like a Chinese landscape painting of Dragon Tiger "
            "Mountain; beyond the ledge a deep valley filled with mist and a sea of cloud, layers of dark blue "
            "mountain ridges far away fading into haze, more trees climbing the slopes on the right, "
            "in the style of a Song dynasty landscape painting and a Japanese woodblock print, flat pixel art, no people"),
        "negative": "sunset, orange, pink, purple, red sky, sun, people, characters, text, ui, blurry, photo, buildings",
        "palette": "story-dusk",
    },
    "dusk-path": {
        "description": (
            "side view 2D game background at dusk, everything in shades of deep blue, blue-grey and dark blue-green, "
            "no sunset colours, no sun, a flat rocky cliff-top path running straight across the bottom of the image "
            "from the left edge to the right edge close to the camera, perfectly level and horizontal like a platform game floor, the bottom fifth of the image is the path and the rock face below it, a forest along the path: many gnarled pines "
            "with twisting trunks and flat layered pads of needles and clumps of round-crowned broadleaf trees, "
            "like a Chinese landscape painting of Dragon Tiger Mountain, framing the left and right and standing "
            "behind the path, beyond the cliff a misty valley and layers of dark blue mountain ridges far away, "
            "flat pixel art, no people"),
        "negative": "sunset, orange, pink, purple, red sky, sun, people, characters, text, ui, blurry, photo, buildings",
        "palette": "story-dusk",
    },
    "twilight": {
        "description": (
            "side view 2D game background at twilight, a narrow stone and earth mountain path along the edge of a "
            "cliff running straight across the bottom of the image close to the camera, a few gnarled pine trees "
            "on the cliff edge framing the left and right, beyond the cliff a vast empty sweeping valley of mist, "
            "layers of dark blue-black mountain ridges far away fading into haze, a plum and dusky vermilion "
            "twilight sky glowing pale ochre at the horizon, a line of tiny geese far off, "
            "in the style of a Song dynasty landscape painting and a Japanese woodblock print, "
            "flat pixel art, no people"),
        "negative": "people, characters, text, logo, ui, blurry, photo, modern buildings, black outlines",
        "palette": "story-world", "strength": 80,
    },
    "forest": {
        "description": (
            "flat side view 2D platformer background, a rain-soaked mountain forest in Song dynasty China, "
            "a wide worn stone-paved path running straight across the bottom of the image from the left edge "
            "to the right edge, seen from the side, not going into the distance, "
            "standing beside the path in a row, large weathered moss-covered stone statues in profile like the "
            "Ming tombs sacred way: a big stone elephant standing on all fours, a stone camel, a stone lion, "
            "and a tall stone civil official in long robes holding a tablet, each on a low plinth, "
            "huge dark twisted trees, ferns, hanging vines and broad wet leaves, dense humid subtropical woods, "
            "heavy grey rain and low mist between the trunks, dim green-grey light, flat pixel art, no people"),
        "negative": "people, characters, text, logo, ui, blurry, photo, modern buildings",
        "colours": ["#0f1222", "#1b2140", "#22342e", "#2c4038", "#3a5a44", "#5c6b3a", "#7e9088",
                    "#4a4a52", "#6e6b6b", "#8a8578", "#b8b4af", "#9aa4ae", "#3e4257"],
    },
}


def colour_image(hexes):
    strip = Image.new("RGB", (len(hexes), 1))
    for x, h in enumerate(hexes):
        strip.putpixel((x, 0), tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)))
    return strip.resize((len(hexes) * 8, 8), Image.NEAREST)


def run(name, seed):
    sc = SCENES[name]
    so_far = pl.guard(1)
    print(f"{name} seed {seed}: account used {so_far}")
    body = {
        "description": sc["description"],
        "negative_description": sc["negative"],
        "image_size": {"width": W, "height": H},
        "color_image": pl.b64image(Image.open(HERE / "output/palette" / (sc["palette"] + ".png")).convert("RGB") if sc.get("palette") else colour_image(sc["colours"])),
        "outline": "lineless",
        "shading": "medium shading",
        "detail": "highly detailed",
        "view": "side",
        "no_background": False,
        "seed": seed,
    }
    if sc.get("init"):
        body["init_image"] = pl.b64image(Image.open(HERE / sc["init"]).convert("RGB"))
        body["init_image_strength"] = sc.get("strength", 300)
    res = pl.post("/create-image-pixflux", body)
    gens = pl.log_spend("create-image-pixflux", res.get("usage"), f"backdrop={name} seed={seed}")
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{name}-s{seed}.png"
    pl.decode_image(res["image"]).save(out)
    print(f"  saved {out}; charged {gens} generation(s)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene", choices=sorted(SCENES))
    ap.add_argument("--seeds", type=int, nargs="+", default=[1])
    a = ap.parse_args()
    for s in a.seeds:
        run(a.scene, s)


if __name__ == "__main__":
    main()
