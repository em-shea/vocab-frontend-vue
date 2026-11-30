"""Style test: generate Guan Sheng with PixelLab, forced to the print's palette.

    python generate.py style    --refs 3 7 12 15 --out style-v2-run2  # generate-with-style-v2 (async, 16 at 64px)
    python generate.py style    --set women --out hu-sanniang-1     # a body-type set from refs_sets.json
    python generate.py style    --hero hu-sanniang --dry-run         # description, set and palette from heroes.json
    python generate.py bitforge --ref 7 --seed 1   # create-image-bitforge (sync, 1 image)

Inputs: output/refs/ref-<n>-64.png (crop_refs.py) and output/palette/guan-sheng.png
(print_palette.py). Outputs go to output/<endpoint>/. Each call's `usage` is
appended to output/spend.jsonl.
"""
import argparse
import json
from pathlib import Path

from PIL import Image

import pixellab as pl

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
SIZE = 64
# Style-v2's output canvas is the style images' size, and it draws the figure
# to fill most of it whatever the prompt says (Hu Sanniang: 61 of 64 px). A
# 48 px canvas costs the same 10 generations and gives 25 candidates.
CANVAS = 48
TARGET = (36, 46)  # px figure height that sits beside the poster's 31-41 px figures

DESCRIPTION = ("Chinese general in lamellar armour with indigo panels and bright orange fringe and trim "
               "clearly visible against the indigo, dark headscarf, long beard, holding a huge "
               "crescent-bladed glaive (guandao) upright, blank face, no black outline")
POSE = ("full body, facing the viewer, standing still in a relaxed stance, feet planted, arms low, "
        "weapons at rest, not fighting or casting")
STYLE_WORDS = ("small chunky pixel art figure about 40 pixels tall, the same size as the reference "
               "figures, 5 heads tall, no black outline: "
               "edges are a darker shade of the local colour, blank face with no eyes or mouth, "
               "flat solid colour areas with one shadow step, no dithering, no checker or "
               "texture patterns on armour or cloth")


def palette_hexes(name="guan-sheng"):
    strip = Image.open(OUT / "palette" / f"{name}.png").convert("RGB")
    return ["#%02x%02x%02x" % strip.getpixel((x, 0)) for x in range(strip.width)]


def palette_image(name="guan-sheng"):
    """The 15x1 strip blown up to 8x8 blocks, so the colour image isn't a sliver."""
    strip = Image.open(OUT / "palette" / f"{name}.png").convert("RGB")
    return strip.resize((strip.width * 8, 8), Image.NEAREST)


def ref_image(n, size=SIZE):
    """The tight crop from crop_refs.py, centred on a size x size canvas the way crop_refs places it."""
    tight = Image.open(OUT / "refs" / f"ref-{n}.png").convert("RGBA")
    w, h = tight.size
    if max(w, h) > size:
        raise SystemExit(f"ref {n} is {w}x{h}, too big for a {size} px canvas")
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.paste(tight, ((size - w) // 2, size - h - (size - h) // 4))
    return canvas


def strip_base64(node):
    if isinstance(node, dict):
        return {k: ("<base64>" if k == "base64" else strip_base64(v)) for k, v in node.items()}
    if isinstance(node, list):
        return [strip_base64(v) for v in node]
    return node


def figure_height(img):
    rows = [y for y in range(img.height) if any(img.getpixel((x, y))[3] > 127 for x in range(img.width))]
    return rows[-1] - rows[0] + 1 if rows else 0


def run_style(refs, seed, out, description=DESCRIPTION, palette="guan-sheng", title="Guan Sheng",
              dry_run=False, canvas=CANVAS, pose=POSE):
    d = OUT / out
    if d.exists() and any(d.glob("*.png")):
        raise SystemExit(f"{d} already has images; pick a new --out so paid results aren't overwritten")
    est = 10  # MCP docs: 10 generations per call at 48 px (25 candidates) and 64 px (16)
    if canvas not in (48, 64):
        raise SystemExit("only 48 and 64 px canvases have a documented price of 10")
    body = {
        "style_images": [{"image": pl.b64image(ref_image(n, canvas)), "width": canvas, "height": canvas}
                         for n in refs],
        "description": f"{description}, {pose}",
        "style_description": STYLE_WORDS,
        "no_background": True,
        "target_palette": {"colors": palette_hexes(palette), "name": f"{title} woodblock print"},
    }
    if dry_run:
        print(json.dumps({**body, "style_images": [f"output/refs/ref-{n}.png on {canvas} px" for n in refs]}, indent=1))
        print(f"dry run: nothing sent. A real run costs {est} generations "
              f"(session total so far {pl.spent_so_far()}).")
        return
    so_far = pl.guard(est)
    print(f"generate-with-style-v2: est. {est} generations (running total {so_far} -> {so_far + est})")
    if seed is not None:
        body["seed"] = seed
    d.mkdir(parents=True, exist_ok=True)
    (d / "request.json").write_text(json.dumps(strip_base64(body), indent=1))
    sub = pl.post("/generate-with-style-v2", body)
    print(f"  job {sub['background_job_id']} usage={sub.get('usage')}")
    job = pl.poll(sub["background_job_id"])
    usage = job.get("usage") or sub.get("usage")
    gens = pl.log_spend("generate-with-style-v2", usage, f"refs={refs} out={out}")
    (d / "job.json").write_text(json.dumps(strip_base64(job), indent=1))
    # last_response has `images` and `quantized_images`; with target_palette
    # set they come back identical, so keep the quantized ones only if not.
    lr = job["last_response"]
    imgs = lr["images"]
    for i, im in enumerate(imgs, 1):
        pl.decode_image(im).save(d / f"{palette}-{i:02d}.png")
    for i, (im, q) in enumerate(zip(imgs, lr.get("quantized_images") or []), 1):
        if q["base64"] != im["base64"]:
            pl.decode_image(q).save(d / f"{palette}-{i:02d}-quantized.png")
    print(f"  saved {len(imgs)} images to {d}; charged {gens} generations")
    lo, hi = TARGET
    heights = {p.name: figure_height(Image.open(p).convert("RGBA")) for p in sorted(d.glob(f"{palette}-[0-9][0-9].png"))}
    fit = [n for n, h in heights.items() if lo <= h <= hi]
    print(f"  figure heights {min(heights.values())}-{max(heights.values())} px; "
          f"{len(fit)}/{len(heights)} within {lo}-{hi}: {', '.join(fit) or 'none'}")


def run_bitforge(ref, seed, strength):
    est = 1  # undocumented; standard endpoints are 1. Checked against usage below.
    so_far = pl.guard(est)
    print(f"bitforge seed {seed}: est. ~{est} generation (running total {so_far} -> ~{so_far + est})")
    body = {
        "description": DESCRIPTION,
        "negative_description": "black outline, eyes, mouth, facial features, background",
        "image_size": {"width": SIZE, "height": SIZE},
        "style_image": pl.b64image(ref_image(ref)),
        "style_strength": strength,
        "color_image": pl.b64image(palette_image()),
        "outline": "lineless",
        "shading": "basic shading",
        "detail": "medium detail",
        "view": "side",
        "direction": "south-east",
        "no_background": True,
        "seed": seed,
    }
    res = pl.post("/create-image-bitforge", body)
    gens = pl.log_spend("create-image-bitforge", res.get("usage"), f"ref={ref} seed={seed} strength={strength}")
    d = OUT / "bitforge"
    d.mkdir(parents=True, exist_ok=True)
    pl.decode_image(res["image"]).save(d / f"guan-sheng-s{seed}.png")
    print(f"  saved {d / f'guan-sheng-s{seed}.png'}; charged {gens} generations (usage={res.get('usage')})")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("style")
    refs = s.add_mutually_exclusive_group(required=True)
    refs.add_argument("--refs", type=int, nargs="+")
    refs.add_argument("--set", help="body-type set name from refs_sets.json")
    refs.add_argument("--hero", help="hero slug from heroes.json: its set, description and palette")
    s.add_argument("--dry-run", action="store_true", help="print the request; send nothing")
    s.add_argument("--seed", type=int)
    s.add_argument("--canvas", type=int, default=CANVAS, help="style image size, which sets the output size")
    s.add_argument("--out", help="folder under output/ (must be new or empty); default style-v2, or <hero>-1")
    b = sub.add_parser("bitforge")
    b.add_argument("--ref", type=int, required=True)
    b.add_argument("--seed", type=int, required=True)
    b.add_argument("--strength", type=int, default=60)
    a = ap.parse_args()
    if a.cmd == "style":
        kw = {}
        if a.hero:
            heroes = json.loads((HERE / "heroes.json").read_text())
            if a.hero not in heroes:
                raise SystemExit(f"no hero {a.hero!r} in heroes.json")
            h = heroes[a.hero]
            a.set = h["set"]
            # palette_file: a palette strip other than the hero's own (Wu Song v2 adds a tiger orange).
            kw = {"description": h["description"], "palette": h.get("palette_file", a.hero), "title": h["name"],
                  "pose": h.get("pose", POSE)}
            a.out = a.out or f"{a.hero}-1"
        a.out = a.out or "style-v2"
        if a.set:
            sets = json.loads((HERE / "refs_sets.json").read_text())
            if a.set not in sets:
                raise SystemExit(f"no set {a.set!r}; have {[k for k in sets if not k.startswith('_')]}")
            a.refs = sets[a.set]
        run_style(a.refs[:4], a.seed, a.out, dry_run=a.dry_run, canvas=a.canvas, **kw)
    else:
        run_bitforge(a.ref, a.seed, a.strength)
    print(f"session spend: {pl.spent_so_far()} generations")


if __name__ == "__main__":
    main()
