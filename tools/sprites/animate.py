"""Subtle idle animation for one sprite with /animate-pixminimax, saved as a 4x GIF.

    python animate.py output/style-v2-run2/guan-sheng-08.png \
        --pose "standing upright, glaive held vertically in his left hand"

Cost (API spec): 64x64 at 4 frames = 1 generation. All four caption fields are
sent so the model doesn't caption the image itself (which can refuse and fail).
Outputs go to output/idle/<run>-<name>/: the frames, a strip, and idle-4x.gif.
"""
import argparse
import json
from pathlib import Path

from PIL import Image

import pixellab as pl

HERE = Path(__file__).resolve().parent
OUT = HERE / "output" / "idle"
SCALE = 4

MOTION = ("subtle idle breathing loop: chest and shoulders rise and fall by one pixel, "
          "beard and scarf ties sway very slightly, feet stay planted, glaive held still")
SUBJECT = "a bearded Chinese general in indigo lamellar armour with orange trim holding a crescent-bladed glaive"


def save_gif(frames, path, ms):
    big = [f.resize((f.width * SCALE, f.height * SCALE), Image.NEAREST) for f in frames]
    # GIF has 1-bit alpha; keep the transparency by reserving a palette index.
    conv = []
    for f in big:
        alpha = f.getchannel("A")
        p = f.convert("RGB").quantize(colors=255, method=Image.MEDIANCUT)
        p.paste(255, mask=alpha.point(lambda a: 255 if a < 128 else 0))
        conv.append(p)
    conv[0].save(path, save_all=True, append_images=conv[1:], duration=ms, loop=0,
                 transparency=255, disposal=2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--pose", required=True, help="the pose the sprite is already in")
    ap.add_argument("--frames", type=int, default=4)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--ms", type=int, default=220, help="GIF frame duration")
    a = ap.parse_args()

    src = Path(a.image)
    d = OUT / f"{src.parent.name}-{src.stem}"
    if d.exists() and any(d.glob("*.png")):
        raise SystemExit(f"{d} already has frames; not overwriting paid results")
    est = 1
    so_far = pl.guard(est)
    print(f"animate-pixminimax {a.frames} frames: est. {est} generation "
          f"(running total {so_far} -> {so_far + est})")

    first = Image.open(src).convert("RGBA")
    body = {
        "first_frame": pl.b64image(first),
        "description": MOTION,
        "frame_count": a.frames,
        "no_background": True,
        "direction": "south",
        "view": "side",
        "subject_description": SUBJECT,
        "initial_pose": a.pose,
    }
    if a.seed is not None:
        body["seed"] = a.seed
    sub = pl.post("/animate-pixminimax", body)
    print(f"  job {sub['background_job_id']} usage={sub.get('usage')}")
    job = pl.poll(sub["background_job_id"], every=8)
    gens = pl.log_spend("animate-pixminimax", job.get("usage") or sub.get("usage"), f"src={src}")

    d.mkdir(parents=True, exist_ok=True)
    (d / "job.json").write_text(json.dumps(
        {k: v for k, v in job.items() if k != "last_response"} | {"last_response": {
            k: v for k, v in (job.get("last_response") or {}).items() if "image" not in k}}, indent=1))
    # images[0] is the input frame unchanged, then the generated frames.
    frames = [pl.decode_image(im) for im in job["last_response"]["images"]]
    for i, f in enumerate(frames):
        f.save(d / f"frame-{i}.png")
    strip = Image.new("RGBA", (sum(f.width for f in frames), max(f.height for f in frames)))
    x = 0
    for f in frames:
        strip.paste(f, (x, 0)); x += f.width
    strip.save(d / "strip.png")
    save_gif(frames, d / "idle-4x.gif", a.ms)
    print(f"  {len(frames)} frames ({frames[0].size}) -> {d}; charged {gens} generations")
    print(f"session spend: {pl.spent_so_far()} generations")


if __name__ == "__main__":
    main()
