"""Rebuild heroes' idles from heroes.json "parts" (free, local).

    rebuild_idles.py lin-chong wu-yong ...      # or --all for every hero with parts

Each hero's parts give cut_rows, rigid / still / head masks, seam_legs and the
idle folder (output/idle/procedural-<name>); idle.py writes there. A "sway"
command (Wu Yong's fan) runs afterwards. The idle as it was before the first
rebuild is copied to output/idle/_previous/<folder>, so a rebuild can be undone.
"""
import json
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable


def rebuild(slug, h):
    pt = h["parts"]
    out = HERE / pt["idle"]
    keep = HERE / "output" / "idle" / "_previous" / out.name
    if out.exists() and not keep.exists():  # keep the first backup; later runs don't replace it
        shutil.copytree(out, keep)
    cmd = [PY, "idle.py", h["sprite"], "--cut-rows", *map(str, pt["cut_rows"]),
           "--name", out.name.removeprefix("procedural-")]
    if pt.get("rigid"):
        cmd += ["--rigid", *pt["rigid"]]
    if pt.get("still"):
        cmd += ["--still", pt["still"]]
    if pt.get("head"):
        cmd += ["--head", pt["head"]]
    if pt.get("seam_legs"):
        cmd += ["--seam-legs", *pt["seam_legs"]]
    r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
    print(slug, (r.stdout.strip() or r.stderr.strip()).splitlines()[-1])
    if pt.get("sway"):
        r = subprocess.run([PY, *shlex.split(pt["sway"])], cwd=HERE, capture_output=True, text=True)
        print("  sway:", (r.stdout.strip() or r.stderr.strip()).splitlines()[-1] if (r.stdout or r.stderr) else "done")


def main():
    heroes = json.loads((HERE / "heroes.json").read_text())
    slugs = [k for k, h in heroes.items() if isinstance(h, dict) and h.get("parts", {}).get("idle")] \
        if sys.argv[1:] == ["--all"] else sys.argv[1:]
    for slug in slugs:
        rebuild(slug, heroes[slug])


if __name__ == "__main__":
    main()
