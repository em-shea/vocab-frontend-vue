"""Touch up one chosen sprite with edit-image-pixen (1 generation).

    python edit.py output/lu-zhishen-1/lu-zhishen-13-red.png --palette lu-zhishen \
        --description "add dense blue-grey tattoos over the bare chest and arm"

The model returns RGB colours of its own, so the result is snapped back to the
hero's palette (nearest colour in Lab). Writes <name>-edit-N.png (snapped) and
<name>-edit-N-raw.png beside the source, which is left alone.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

import pixellab as pl
from generate import palette_hexes, strip_base64
from print_palette import srgb_to_lab

EST = 1  # API spec: edit-image-pixen costs 1 generation


def snap(img, palette):
    """Every opaque pixel to the nearest palette colour in Lab."""
    a = np.asarray(img.convert("RGBA")).copy()
    cols = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in palette_hexes(palette)])
    op = a[..., 3] > 127
    d = ((srgb_to_lab(a[op][:, :3])[:, None] - srgb_to_lab(cols)[None]) ** 2).sum(-1)
    a[op, :3] = cols[d.argmin(1)]
    a[..., 3] = np.where(op, 255, 0)
    return Image.fromarray(a)


def find_image(node):
    if isinstance(node, dict):
        if "base64" in node:
            return node
        for v in node.values():
            if (hit := find_image(v)) is not None:
                return hit
    if isinstance(node, list):
        for v in node:
            if (hit := find_image(v)) is not None:
                return hit
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--description", required=True)
    ap.add_argument("--palette", required=True)
    ap.add_argument("--seed", type=int)
    a = ap.parse_args()
    src = Path(a.image)
    img = Image.open(src).convert("RGBA")
    if img.width % 4 or img.height % 4:
        raise SystemExit(f"{src} is {img.size}; sides must be multiples of 4 (pad, don't rescale)")
    n = 1
    while src.with_name(f"{src.stem}-edit-{n}.png").exists():
        n += 1
    so_far = pl.guard(EST)
    print(f"edit-image-pixen: est. {EST} generation (running total {so_far} -> {so_far + EST})")
    body = {"image": pl.b64image(img), "description": a.description, "no_background": True}
    if a.seed is not None:
        body["seed"] = a.seed
    sub = pl.post("/edit-image-pixen", body)
    job = pl.poll(sub["background_job_id"])
    gens = pl.log_spend("edit-image-pixen", job.get("usage") or sub.get("usage"), f"src={src} n={n}")
    out = find_image(job.get("last_response"))
    if out is None:
        src.with_name(f"{src.stem}-edit-{n}-job.json").write_text(json.dumps(strip_base64(job), indent=1))
        raise SystemExit("no image in the response; job saved beside the source")
    raw = pl.decode_image(out)
    raw.save(src.with_name(f"{src.stem}-edit-{n}-raw.png"))
    snap(raw, a.palette).save(src.with_name(f"{src.stem}-edit-{n}.png"))
    print(f"  saved {src.stem}-edit-{n}.png (+ -raw); {raw.size}; charged {gens} generations")
    print(f"session spend: {pl.spent_so_far()} generations")


if __name__ == "__main__":
    main()
