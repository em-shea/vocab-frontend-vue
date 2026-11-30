"""Swap the shared ink / paper shadow / paper colours in finished art (free, local).

    python recolour_shared.py            # the four pilots' picked art
    python recolour_shared.py --dry-run

Exact-colour swap, OLD -> NEW, in every PNG and GIF of each hero's palette,
sprite, idle, entrance and picked battle run, plus the side-by-side GIFs.
GIF frame timings are kept. Originals are copied to output/backup-<label>/
first, so the swap can be undone by copying them back.

27 Nov: brown-black ink and cream paper -> navy ink (--c-ink-deeper) and blush
paper, so pale faces separate from the site's cream panels.
"""
import argparse
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
LABEL = "pre-blush"
SWAP = {  # old -> new: ink, paper shadow, paper
    (42, 35, 24): (15, 18, 34),
    (201, 187, 156): (207, 174, 152),
    (246, 239, 220): (241, 220, 203),
}


def swap(a):
    """Recolour an RGBA array in place; return how many pixels changed."""
    n = 0
    for old, new in SWAP.items():
        m = (a[..., 0] == old[0]) & (a[..., 1] == old[1]) & (a[..., 2] == old[2])
        a[m, :3] = new
        n += int(m.sum())
    return n


def recolour_png(p):
    a = np.array(Image.open(p).convert("RGBA"))
    n = swap(a)
    if n:
        Image.fromarray(a).save(p)
    return n


def recolour_gif(p):
    im = Image.open(p)
    frames, ms, n = [], [], 0
    for i in range(im.n_frames):
        im.seek(i)
        a = np.array(im.convert("RGBA"))
        n += swap(a)
        frames.append(Image.fromarray(a))
        ms.append(im.info.get("duration", 100))
    if n:  # same writer as animate.save_gif, without its upscale
        conv = []
        for f in frames:
            q = f.convert("RGB").quantize(colors=255, method=Image.MEDIANCUT)
            q.paste(255, mask=f.getchannel("A").point(lambda v: 255 if v < 128 else 0))
            conv.append(q)
        conv[0].save(p, save_all=True, append_images=conv[1:], duration=ms, loop=0,
                     transparency=255, disposal=2)
    return n


def recolour_gpl(p):
    lines, n = [], 0
    for line in p.read_text().splitlines():
        parts = line.split(None, 3)
        if len(parts) >= 3 and all(x.isdigit() for x in parts[:3]):
            rgb = tuple(int(x) for x in parts[:3])
            if rgb in SWAP:
                r, g, b = SWAP[rgb]
                line = f"{r:3d} {g:3d} {b:3d}\t{parts[3] if len(parts) > 3 else ''}"
                n += 1
        lines.append(line)
    p.write_text("\n".join(lines) + "\n")
    return n


def targets(heroes):
    files = []
    for slug, h in heroes.items():
        if not (isinstance(h, dict) and "parts" in h):
            continue
        files += [OUT / "palette" / f"{slug}.png", OUT / "palette" / f"{slug}.gpl", HERE / h["sprite"]]
        dirs = [HERE / h["parts"]["idle"], OUT / "arrive" / slug]
        if h["battle"].get("pick"):
            dirs.append(HERE / h["battle"]["pick"])
        for d in dirs:
            # raw API frames and print sheets keep their own colours
            files += sorted(p for p in d.glob("*") if p.suffix in (".png", ".gif")
                            and not p.name.startswith("raw-") and "with-print" not in p.name)
    files += [OUT / "idle" / "pilot-idles-side-by-side.gif", OUT / "arrive" / "pilot-arrive-then-idle.gif"]
    return [f for f in files if f.exists()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    heroes = json.loads((HERE / "heroes.json").read_text())
    files = targets(heroes)
    backup = OUT / f"backup-{LABEL}"
    if a.dry_run:
        print("\n".join(str(f.relative_to(HERE)) for f in files))
        print(f"{len(files)} files; would back up to {backup.relative_to(HERE)}")
        return
    if backup.exists():
        raise SystemExit(f"{backup} exists: already recoloured? Restore or remove it first.")
    total = 0
    for f in files:
        dest = backup / f.relative_to(HERE)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dest)
        fn = {".png": recolour_png, ".gif": recolour_gif, ".gpl": recolour_gpl}[f.suffix]
        total += fn(f)
    print(f"{len(files)} files backed up to {backup.relative_to(HERE)}; {total} pixels/entries recoloured")


if __name__ == "__main__":
    main()
