"""Drop frames from a battle run (free, local).

    python trim.py li-kui-pixminimax-1 --drop 1 2 9 10
    python trim.py li-kui-pixminimax-1 --drop 1 2 7 8 9 10 11 --slow-end 5

Writes output/battle/<hero>-trimmed-N/ with the kept frames renumbered, a
strip, battle-4x.gif and source.json saying which run and frames it came from.
"""
import argparse
import json
from pathlib import Path

from PIL import Image

from animate import save_gif

HERE = Path(__file__).resolve().parent
BATTLE = HERE / "output" / "battle"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--drop", type=int, nargs="+", required=True)
    ap.add_argument("--ms", type=int, default=70)
    ap.add_argument("--slow-end", type=int, default=0, metavar="N",
                    help="ease out over the last N frames, holding the rest pose longest")
    a = ap.parse_args()
    src = BATTLE / a.run
    frames = sorted(src.glob("frame-*.png"))
    kept = [(i, Image.open(p).convert("RGBA")) for i, p in enumerate(frames) if i not in a.drop]
    hero = a.run.rsplit("-", 2)[0]
    n = 1
    while (BATTLE / f"{hero}-trimmed-{n}").exists():
        n += 1
    d = BATTLE / f"{hero}-trimmed-{n}"
    d.mkdir()
    for j, (_, im) in enumerate(kept):
        im.save(d / f"frame-{j:02d}.png")
    w = kept[0][1].width
    strip = Image.new("RGBA", (w * len(kept), w))
    for j, (_, im) in enumerate(kept):
        strip.paste(im, (j * w, 0))
    strip.save(d / "strip.png")
    ms = [a.ms] * len(kept)
    for k in range(1, a.slow_end + 1):  # 300 ms on the last frame, stepping down toward --ms
        ms[-k] = max(a.ms, 300 - (k - 1) * 50)
    save_gif([im for _, im in kept], d / "battle-4x.gif", ms)
    (d / "source.json").write_text(json.dumps({"run": a.run, "kept": [i for i, _ in kept], "ms": ms}))
    print(f"{len(frames)} -> {len(kept)} frames -> {d}")


if __name__ == "__main__":
    main()
