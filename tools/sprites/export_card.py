"""Export each hero's card art into the v2 app (free, local).

    python export_card.py hu-sanniang lu-zhishen wu-song li-kui

For each hero, from heroes.json:
  v2/src/assets/sprites/<hero>-idle-card.png   idle as a strip of 64px frames
  v2/src/assets/sprites/<hero>-battle.png      the picked battle run, one strip
  v2/src/assets/prints/heroes/<hero>.jpg       the print, 640px wide
and prints the HeroCard placement fields (frames, frameMs, bodyX, headroom,
feetRow) to paste into the hero object. They are also merged into
v2/src/assets/sprites/placement.json, which the collection page reads; a hero's
"card" entry in heroes.json overrides any of them (Song Jiang: bodyX 32).

The card steps through a strip at one fixed rate, so the idle's uneven timing
(320 / 80 / 400 ms) is written out as repeated frames at 80 ms (4 + 1 + 5).
Idle frames are 48px; they are staged on the 64px canvas exactly as battle.py
stages the sprite, so the battle's first and last frames line up with the idle.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
V2 = HERE.parents[1] / "v2" / "src" / "assets"
CANVAS = 64
IDLE_MS = [320, 80, 400]
TICK = 80  # ms per strip frame for the idle
BATTLE_MS = 70  # battle.py's GIF rate


def offset(sprite):
    """Where battle.stage puts a 48px sprite on the 64px canvas."""
    box = sprite.getbbox()
    return (CANVAS - sprite.width) // 2, CANVAS - 2 - box[3]


def strip(frames):
    out = Image.new("RGBA", (CANVAS * len(frames), CANVAS))
    for i, f in enumerate(frames):
        out.alpha_composite(f, (i * CANVAS, 0))
    return out


def export(slug, h):
    sprite = Image.open(HERE / h["sprite"]).convert("RGBA")
    ox, oy = offset(sprite)
    idle = []
    for k, ms in enumerate(IDLE_MS):
        f = Image.open(HERE / h["parts"]["idle"] / f"frame-{k}.png").convert("RGBA")
        c = Image.new("RGBA", (CANVAS, CANVAS))
        c.alpha_composite(f, (ox, oy))
        idle += [c] * (ms // TICK)
    ov = h["parts"].get("idle_overlay")
    if ov:
        # A generated loop supplies the columns left of `cols` (Song Jiang's banner
        # fluttering), each frame held `ticks`; repeat both loops until they line up.
        flut = [Image.open(p).convert("RGBA") for p in sorted((HERE / ov["run"]).glob("frame-*.png"))[:-1]]
        n = math.lcm(len(idle), len(flut) * ov["ticks"])
        out = []
        for k in range(n):
            f = idle[k % len(idle)].copy()
            f.paste(flut[(k // ov["ticks"]) % len(flut)].crop((0, 0, ov["cols"], CANVAS)), (0, 0))
            out.append(f)
        idle = out
    battle = [Image.open(p).convert("RGBA") for p in sorted((HERE / h["battle"]["pick"]).glob("frame-*.png"))]
    (V2 / "sprites").mkdir(exist_ok=True)
    strip(idle).save(V2 / "sprites" / f"{slug}-idle-card.png")
    strip(battle).save(V2 / "sprites" / f"{slug}-battle.png")
    pr = Image.open(HERE / "input" / f"{slug}.png").convert("RGB")
    pr.thumbnail((640, 2000))
    (V2 / "prints" / "heroes").mkdir(exist_ok=True)
    pr.save(V2 / "prints" / "heroes" / f"{slug}.jpg", quality=85)

    # Placement: centre on the body without the weapons (the rigid masks) or
    # anything held still, like Song Jiang's banner.
    a = np.asarray(sprite)[..., 3] > 127
    body = a.copy()
    for m in h["parts"].get("rigid", []) + ([h["parts"]["still"]] if "still" in h["parts"] else []):
        body &= ~(np.asarray(Image.open(HERE / m).convert("RGBA"))[..., 3] > 0)
    cols = np.nonzero(body.any(0))[0]
    rows = np.nonzero(a.any(1))[0]
    return {"frames": len(idle), "frameMs": TICK, "battleFrames": len(battle), "battleMs": BATTLE_MS,
            "bodyX": int(round((cols.min() + cols.max()) / 2)) + ox,
            "headroom": int(rows.min()) + oy, "feetRow": int(rows.max()) + oy}


def main():
    heroes = json.loads((HERE / "heroes.json").read_text())
    pf = V2 / "sprites" / "placement.json"
    place = json.loads(pf.read_text()) if pf.exists() else {"heroes": {}}
    for slug in sys.argv[1:]:
        fields = {**export(slug, heroes[slug]), **heroes[slug].get("card", {})}
        place["heroes"][slug] = fields
        print(slug, json.dumps(fields))
    pf.write_text(json.dumps(place, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
