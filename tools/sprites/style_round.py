"""Style round 1: six scenes, one shared recipe (pixflux, 1 generation each).

    python style_round.py --round 1      # -> output/style-rounds/r1/<scene>.png
"""
import argparse, json
from pathlib import Path
from PIL import Image
import pixellab as pl

HERE = Path(__file__).resolve().parent
STYLE = ("side view 2D game background, simple flat pixel art like a retro side-scroller, buildings and trees as simple flat graphic shapes with few colours and no fine texture, "
         "everything seen flat-on from the side like stage flats, buildings drawn as flat front elevations with no side walls visible, no deep perspective, clean chunky shapes and little noise or dithering, "
         "bright misty airy atmosphere, a pale sky and soft haze filling much of the frame, distant hills as flat "
         "layered silhouettes fading paler with distance like ink-wash painting, low rounded hills, no sharp peaks, "
         "cool grey-green tones with one warm vermilion accent, a level walkable ground strip running straight "
         "across the bottom fifth of the image close to the camera, Song dynasty China, no people, no text")
NEG = "3d, isometric, perspective, receding street, vanishing point, side walls, tall mountains, cars, vehicles, modern objects, glass windows, perspective street, fine detail, intricate texture, sharp peaks, jagged mountains, people, characters, text, watermark, ui, blurry, photo, noise, heavy dithering, black outlines, modern"
SCENES = {
 "forest-path": "a level stone-paved mountain road through forest on Dragon Tiger Mountain, the trees are all one kind: old pines with twisting trunks and flat layered pads of needles, simple flat shapes, mossy rocks, low rounded forested hills far behind in mist",
 "longhu-temple": "the Shangqing Daoist temple complex on Dragon Tiger Mountain: tiers of halls with vermilion pillars and walls, dark grey tiled roofs with gently upturned eaves, a red-walled courtyard climbing a low rounded green hill, pines between the halls, stone steps, layered misty hills behind",
 "kaifeng-street": "a Northern Song Kaifeng street seen straight from the front as one flat row of two-storey wooden shop fronts side by side along the bottom, cloth awnings, hanging banners, lanterns, grimy walls, weeping willow trees between the shops, a flat plain, low hills far away",
 "sealed-hall": "a forbidden Daoist hall seen straight from the front as a flat front elevation: vermilion pillars, vermilion double doors crossed with yellowed paper seal strips, a grey tiled roof with gently upturned eaves, low stone steps, simple flat old pines on either side, low rounded hills far behind",
 "river-cliff": "a level path along the top of low rounded red sandstone hills above a slow green river at Dragon Tiger Mountain, rounded red rock hills topped with simple flat pines, a bamboo raft, low rounded hills far behind in mist",
 "night-stars": "night over the temple on Dragon Tiger Mountain, a deep blue starry sky with many twinkling stars, dark silhouettes of temple roofs with upturned eaves and pines along the bottom, low rounded hills, a few warm lantern lights",
}

def run(name, seed, outdir):
    so_far = pl.guard(1)
    body = {"description": f"{SCENES[name]}, {STYLE}", "negative_description": NEG,
            "image_size": {"width": 320, "height": 180},
            "color_image": pl.b64image(Image.open(HERE / "output/palette/story-light.png").convert("RGB")),
            "outline": "lineless", "shading": "medium shading", "detail": "medium detail",
            "view": "side", "no_background": False, "seed": seed}
    init = HERE / "output/style-rounds" / f"layout-{name}.png"
    if init.exists():
        body["init_image"] = pl.b64image(Image.open(init).convert("RGB")); body["init_image_strength"] = 40
    res = pl.post("/create-image-pixflux", body)
    gens = pl.log_spend("create-image-pixflux", res.get("usage"), f"style-round scene={name} seed={seed}")
    pl.decode_image(res["image"]).save(outdir / f"{name}.png")
    print(f"{name}: account used {so_far} -> charged {gens}")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--round", default="1"); ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("scenes", nargs="*")
    a = ap.parse_args(); out = HERE / "output/style-rounds" / f"r{a.round}"; out.mkdir(parents=True, exist_ok=True)
    (out / "recipe.json").write_text(json.dumps({"style": STYLE, "negative": NEG, "scenes": SCENES}, indent=1))
    for n in a.scenes or SCENES: run(n, a.seed, out)

if __name__ == "__main__":
    main()
