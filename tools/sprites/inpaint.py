"""Repaint one masked part of several battle frames with inpaint-image-pro-flash.

    python inpaint.py output/battle/wu-yong-pixminimax-1 --frames 8 9 10 11 12 13 \
        --x0 41 --rows 30 57 --palette wu-yong \
        --description "his right arm: a wide navy sleeve with a gold cuff trim, a hand showing at the cuff"

The frames go up together as one grid (3 across), so the new part matches from
frame to frame and the call is priced once by the grid's size. The mask is every
opaque pixel right of --x0 in --rows, grown by --grow pixels so a hand can be
drawn past the old edge. Sources are read from <run>/pre-edit/ (copied there
first if missing); the model fills empty space with white, which is made
transparent before snapping; the snapped results are written back over <run>/frame-NN.png,
and only masked pixels change. The raw grid is kept as <run>/inpaint-N-raw.png.
"""
import argparse
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

import pixellab as pl
from edit import find_image, snap

SIZE = 64
ACROSS = 3


def mask_for(img, x0, rows, grow, empty_to=None):
    a = np.asarray(img)[..., 3] > 0
    m = np.zeros_like(a)
    m[rows[0]:rows[1], x0:] = a[rows[0]:rows[1], x0:]
    for _ in range(grow):
        g = m.copy()
        g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        m = g
    m[:, :x0] = False
    if empty_to:  # room for a sleeve to hang into: empty pixels only, never the robe
        m[rows[0]:empty_to, x0:] |= ~a[rows[0]:empty_to, x0:]
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--frames", type=int, nargs="+", required=True)
    ap.add_argument("--x0", type=int, required=True)
    ap.add_argument("--rows", type=int, nargs=2, required=True)
    ap.add_argument("--grow", type=int, default=3)
    ap.add_argument("--empty-to", type=int, help="also mask the empty pixels right of --x0 down to this row")
    ap.add_argument("--palette", required=True)
    ap.add_argument("--description", required=True)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--from-raw", type=int, help="re-apply <run>/inpaint-N-raw.png; no call, no spend")
    a = ap.parse_args()
    run = Path(a.run)
    keep = run / "pre-edit"
    keep.mkdir(exist_ok=True)
    across = min(ACROSS, len(a.frames))
    down = -(-len(a.frames) // across)
    grid = Image.new("RGBA", (SIZE * across, SIZE * down))
    gmask = Image.new("RGB", grid.size)
    masks = []
    for i, n in enumerate(a.frames):
        src = keep / f"frame-{n:02d}.png"
        if not src.exists():
            shutil.copy(run / f"frame-{n:02d}.png", src)
        im = Image.open(src).convert("RGBA")
        m = mask_for(im, a.x0, a.rows, a.grow, a.empty_to)
        masks.append(m)
        at = (SIZE * (i % across), SIZE * (i // across))
        grid.paste(im, at)
        gmask.paste(Image.fromarray((m * 255).astype(np.uint8)).convert("RGB"), at)
    grid.save(run / "inpaint-grid.png")
    gmask.save(run / "inpaint-mask.png")
    cost = pl.get(f"/pro-flash/cost?operation=inpaint&width={grid.width}&height={grid.height}&n_directions=1")
    est = cost["total"]
    if a.from_raw:
        apply(run, keep, a, masks, grid, Image.open(run / f"inpaint-{a.from_raw}-raw.png").convert("RGBA"))
        return
    if a.dry_run:
        print(f"dry run: grid {grid.size}, est. {est} generations; grid and mask saved in {run}")
        return
    so_far = pl.guard(est)
    print(f"inpaint-image-pro-flash: est. {est} generations (running total {so_far} -> {so_far + est})")
    body = {"image": pl.b64image(grid), "mask_image": pl.b64image(gmask), "description": a.description,
            "output_method": "Modify current layer"}
    if a.seed is not None:
        body["seed"] = a.seed
    sub = pl.post("/inpaint-image-pro-flash", body)
    job = pl.poll(sub["background_job_id"])
    gens = pl.log_spend("inpaint-image-pro-flash", job.get("usage") or sub.get("usage"), f"run={run} frames={a.frames}")
    out = find_image(job.get("last_response"))
    if out is None:
        raise SystemExit("no image in the response")
    n = 1
    while (run / f"inpaint-{n}-raw.png").exists():
        n += 1
    raw = pl.decode_image(out).convert("RGBA")
    raw.save(run / f"inpaint-{n}-raw.png")
    apply(run, keep, a, masks, grid, raw)
    print(f"  charged {gens} generations")
    print(f"session spend: {pl.spent_so_far()} generations")


def apply(run, keep, a, masks, grid, raw):
    if raw.size != grid.size:
        raise SystemExit(f"got {raw.size}, sent {grid.size}; raw kept, frames untouched")
    r = np.asarray(raw).copy()
    r[(r[..., :3] >= 240).all(-1), 3] = 0
    fixed = np.asarray(snap(Image.fromarray(r), a.palette))
    across = grid.width // SIZE
    for i, fr in enumerate(a.frames):
        x, y = SIZE * (i % across), SIZE * (i // across)
        old = np.asarray(Image.open(keep / f"frame-{fr:02d}.png").convert("RGBA")).copy()
        new = fixed[y:y + SIZE, x:x + SIZE]
        old[masks[i]] = new[masks[i]]
        Image.fromarray(old).save(run / f"frame-{fr:02d}.png")
    print(f"  {len(a.frames)} frames repainted")


if __name__ == "__main__":
    main()
