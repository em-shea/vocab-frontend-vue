"""Round-1 pixminimax jobs from RUN.md. Usage: run_anim.py <job> <try>
Raw frames -> results/<job>/<try>/00.png ...; charge -> results/log.md."""
import sys, json, datetime
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import pixellab as pl
K = Path(__file__).resolve().parent
HURT = ("hit by a blast from the front, thrown backward off his feet through the air with arms and legs "
        "flung forward, lands flat on his back, ends lying still on the ground, head at the left, feet at the right")
JOBS = {
 "hong-hurt": dict(inp="marshal-hong-64", n=8, desc=HURT + ". Hat stays on. Body stays centered in the frame.",
    subj="a Song dynasty court marshal in a purple robe and black official's hat", pose="standing upright facing right"),
 "abbot-hurt": dict(inp="the-abbot-64", n=8, desc=HURT + ". White horsetail whisk stays in his hand. Body stays centered in the frame.",
    subj="an old Daoist abbot in a blue robe holding a white horsetail whisk", pose="standing upright facing right"),
 "hong-startled": dict(inp="marshal-hong-64", n=4, desc="jolts back in fright, shoulders up, both hands raised in front of his chest, "
    "leaning away, holds that pose. Feet stay planted.",
    subj="a Song dynasty court marshal in a purple robe and black official's hat", pose="standing upright facing right"),
    "lin-chong-walk": dict(inp="../results/lin-chong-side/1/01-east", n=8, desc="walking to the right at a steady pace, side view, clear steps: legs cross and each foot lifts. Long spear held upright, does not change shape or length.",
    subj="Lin Chong, a Song dynasty arms instructor in blue armour and a tan cape holding a long spear", pose="standing in side view facing right, spear upright"),
 "wu-yong-walk": dict(inp="../results/wu-yong-side/1/01-east", n=8, desc="walking to the right at a steady pace, side view, clear steps: legs cross and each foot lifts. Long robe sways, shoes show below the hem at each step, feather fan held at his chest.",
    subj="Wu Yong, a Song dynasty scholar in a long dark blue robe holding a feather fan", pose="standing in side view facing right, fan at his chest"),
}
job, tr = sys.argv[1], sys.argv[2]; j = JOBS[job]
first = Image.open(K / "inputs" / f"{j['inp']}.png").convert("RGBA")
if job == "abbot-hurt" and first.getpixel((0, 0)) is not None:
    pass
sub = pl.post("/animate-pixminimax", {"first_frame": pl.b64image(first), "description": j["desc"],
    "frame_count": j["n"], "no_background": True, "direction": "east", "view": "side",
    "subject_description": j["subj"], "initial_pose": j["pose"]})
res = pl.poll(sub["background_job_id"], every=6)
gens = pl.log_spend("animate-pixminimax", res.get("usage") or sub.get("usage"), f"sprite-actions {job} try {tr}")
d = K / "results" / job / tr; d.mkdir(parents=True, exist_ok=False)
for i, im in enumerate(res["last_response"]["images"]):
    pl.decode_image(im).save(d / f"{i:02d}.png")
with open(K / "results" / "log.md", "a") as f:
    f.write(f"| {datetime.date.today()} | {job} | try {tr} | animate-pixminimax {j['n']} frames | {gens} |\n")
print(job, tr, "charged", gens)
