"""Round-1 side views and tiger. Usage: run_make.py lin-chong-side|wu-yong-side|tiger <try>"""
import sys, json, datetime, io, urllib.request
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import pixellab as pl
K = Path(__file__).resolve().parent
PAL = json.load(open(K / "palettes.json"))
job, tr = sys.argv[1], sys.argv[2]
STYLE = []
for n in ["lin-chong-64", "wu-yong-64", "marshal-hong-64"]:
    c = Image.new("RGBA", (96, 96)); c.alpha_composite(Image.open(K / "inputs" / f"{n}.png").convert("RGBA"), (16, 32)); STYLE.append(pl.b64image(c))
d = K / "results" / job / tr; d.mkdir(parents=True, exist_ok=False)
def fetch(u): return Image.open(io.BytesIO(urllib.request.urlopen(u).read()))
def log(call, gens):
    with open(K / "results" / "log.md", "a") as f:
        f.write(f"| {datetime.date.today()} | {job} | try {tr} | {call} | {gens} |\n")
if job == "tiger":
    sub = pl.post("/create-1-direction-object", {"description": "Chinese tiger crouched low, ready to spring, snarling with open jaws, "
        "facing left, side view. Slanted fierce eyes, white forehead and brow, golden coat, bold black stripes, long tail raised behind. "
        "No rock, no background. Body about 75 px wide. Simple low-detail pixel art like the style images: flat colours, few shades, "
        "chunky dark outline, bold simple stripes, not realistic.", "view": "sidescroller", "style_images": STYLE,
        "target_palette": {"colors": PAL["tiger"], "name": "tiger"}})
else:
    hero = job.replace("-side", "")
    desc = {"lin-chong": "Lin Chong, Song dynasty arms instructor with a long spear held upright",
            "wu-yong": "Wu Yong, Song dynasty scholar strategist in a long robe holding a feather fan at his chest"}[hero]
    sub = pl.post("/create-character-v3", {"description": desc, "view": "side", "n_directions": 4, "no_background": True,
        "reference_image": pl.b64image(Image.open(K / "inputs" / f"{hero}-64.png").convert("RGBA"))})
(d / "submit.json").write_text(json.dumps({k: v for k, v in sub.items()}, indent=1, default=str))
res = pl.poll(sub["background_job_id"], every=8, timeout=1500)
gens = pl.log_spend(job, res.get("usage") or sub.get("usage"), f"sprite-actions {job} try {tr}")
log("create-1-direction-object 96" if job == "tiger" else "create-character-v3 reference, 4 dirs", gens)
(d / "job.json").write_text(json.dumps({k: v for k, v in res.items() if k != "last_response"}, indent=1, default=str))
oid = sub.get("object_id") or sub.get("character_id") or (res.get("last_response") or {}).get("character_id")
info = pl.get(("/objects/" if job == "tiger" else "/characters/") + str(oid))
(d / "info.json").write_text(json.dumps(info, indent=1, default=str)[:200000])
print(job, tr, "charged", gens, "id", oid, "status", info.get("status"))
