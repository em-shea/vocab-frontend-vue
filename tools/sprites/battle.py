"""Signature battle move with PixelLab, starting and ending on the hero's sprite.

    python battle.py wu-song --engine pixminimax --dry-run
    python battle.py wu-song --engine v3 --frames 16

The sprite (48 px) is placed feet-down on a 64 px canvas so the move has room
above and to the sides, and is sent as both first and last frame, so the move
returns to the rest pose and the idle can carry on from it. The subject, pose
and motion come from the hero's "battle" entry in heroes.json; FACE is added
to the subject and motion of every move.

Engines (API spec and MCP docs, 26 Nov):
  pixminimax  /animate-pixminimax: 64 px at 8 / 16 frames = 1 / 2 generations.
              Takes subject, pose, view and facing as separate captions.
  v3          /animate-with-text-v3: cost scales with width x height x frames,
              64 x 64 x 16 = 1 generation. Action text only.

Neither forces a palette, so every frame is snapped back to the hero's palette.
Writes output/battle/<hero>-<engine>-N/: raw and snapped frames, a strip,
battle-4x.gif and job.json.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

import pixellab as pl
from animate import save_gif
from edit import find_image, snap
from generate import strip_base64

HERE = Path(__file__).resolve().parent
OUT = HERE / "output" / "battle"
CANVAS = 64
# Every move: PixMiniMax otherwise opens mouths and draws eyes (Lin Chong
# shouted, his mouth a patch of skin wobbling inside his beard).
FACE = "the face stays blank with no eyes, no mouth and no facial features, never speaking or shouting"


def cost(engine, frames):
    if engine == "pixminimax":  # 64 px: 4-8 frames = 1, 12-16 = 2
        return 1 if frames <= 8 else 2
    return -(-CANVAS * CANVAS * frames // 65536)  # v3: ceil(w*h*frames / 64*64*16)


def stage(sprite):
    """The sprite feet-down and centred on the bigger canvas."""
    img = Image.open(HERE / sprite).convert("RGBA")
    c = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    box = img.getbbox()
    c.alpha_composite(img, ((CANVAS - img.width) // 2, CANVAS - 2 - box[3]))
    return c


def images(node):
    """Every base64 image in a job's last_response, in order."""
    lr = node.get("last_response") or {}
    found = lr.get("images") or []
    return found if found else [x for x in [find_image(lr)] if x]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("hero")
    ap.add_argument("--engine", choices=["pixminimax", "v3"], required=True)
    ap.add_argument("--frames", type=int, default=16)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--move", default="battle", help="heroes.json key holding the recipe (e.g. idle_move)")
    a = ap.parse_args()
    hero = json.loads((HERE / "heroes.json").read_text())[a.hero]
    b = hero[a.move]
    first = stage(hero["sprite"])
    est = cost(a.engine, a.frames)
    if a.engine == "pixminimax":
        path = "/animate-pixminimax"
        body = {"first_frame": pl.b64image(first), "last_frame": pl.b64image(first),
                "description": f'{b["motion"]}; {FACE}', "frame_count": a.frames, "no_background": True,
                "direction": "south", "view": "side",
                "subject_description": f'{b["subject"]}, {FACE}', "initial_pose": b["pose"]}
    else:
        path = "/animate-with-text-v3"
        body = {"first_frame": pl.b64image(first), "last_frame": pl.b64image(first),
                "action": f'{b["motion"]}; {FACE}', "frame_count": a.frames, "no_background": True}
    if a.seed is not None:
        body["seed"] = a.seed
    if a.dry_run:
        shown = {k: ("<64x64 sprite>" if k in ("first_frame", "last_frame") else v) for k, v in body.items()}
        print(path, json.dumps(shown, indent=1))
        print(f"dry run: nothing sent. A real run costs about {est} generation(s) "
              f"(session total so far {pl.spent_so_far()}).")
        return
    stem = a.hero if a.move == "battle" else f"{a.hero}-{a.move.replace('_', '-')}"
    n = 1
    while (OUT / f"{stem}-{a.engine}-{n}").exists():
        n += 1
    d = OUT / f"{stem}-{a.engine}-{n}"
    so_far = pl.guard(est)
    print(f"{path} {a.frames} frames: est. {est} generation(s) (running total {so_far} -> {so_far + est})")
    sub = pl.post(path, body)
    job = pl.poll(sub["background_job_id"], every=8)
    gens = pl.log_spend(path.strip("/"), job.get("usage") or sub.get("usage"), f"hero={a.hero} out={d.name}")
    d.mkdir(parents=True)
    (d / "job.json").write_text(json.dumps(strip_base64(job), indent=1))
    raw = [pl.decode_image(im).convert("RGBA") for im in images(job)]
    # the sprite's own palette, or the move's if it brings a new colour (Song Jiang's banner)
    snapped = [snap(im, b.get("palette_file", hero.get("palette_file", a.hero))) for im in raw]
    for i, (r, s) in enumerate(zip(raw, snapped)):
        r.save(d / f"raw-{i:02d}.png")
        s.save(d / f"frame-{i:02d}.png")
    strip = Image.new("RGBA", (CANVAS * len(snapped), CANVAS))
    for i, s in enumerate(snapped):
        strip.paste(s, (i * CANVAS, 0))
    strip.save(d / "strip.png")
    save_gif(snapped, d / "battle-4x.gif", 70)
    print(f"  {len(raw)} frames -> {d}; charged {gens} generation(s)")
    print(f"session spend: {pl.spent_so_far()} generations")


if __name__ == "__main__":
    main()
