"""Escorts from scratch with create-character-v3 (2 generations at 64px). Usage: run_escort.py <name>"""
import sys, json, datetime, io, re, requests
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import pixellab as pl
K = Path(__file__).resolve().parent
BASE = ("chibi pixel art Song dynasty background extra, plain and forgettable, short stocky body with big head, "
        "blank face with no features, no beard, muted dull colours, standing facing the camera, ")
D = {"banner": "imperial escort in a plain dull red tunic and simple black cap carrying a tall pole with a small plain yellow banner",
     "parasol": "servant in a plain grey-blue robe and small black cap holding a tall yellow ceremonial parasol open above",
     "official-1": "minor court official in a plain green robe and black official's cap with short flat wings, hands folded",
     "official-2": "minor court official in a plain dull blue robe and black official's cap with short flat wings, hands folded",
     "official-3": "minor court official in a plain brown robe and black official's cap with short flat wings, hands folded"}
n = sys.argv[1]; d = K / "results" / "entourage" / "2" / n; d.mkdir(parents=True, exist_ok=True); assert not any(d.iterdir())
sub = pl.post("/create-character-v3", {"description": BASE + D[n], "image_size": {"width": 64, "height": 64},
      "view": "low top-down", "no_background": True, "outline": "single color black outline", "detail": "low detail"})
res = pl.poll(sub["background_job_id"], every=8, timeout=1500)
gens = pl.log_spend("create-character-v3", res.get("usage") or sub.get("usage"), f"sprite-actions escort {n}")
open(K / "results/log.md", "a").write(f"| {datetime.date.today()} | escort-{n} | 1 | create-character-v3 from scratch 64 | {gens} |\n")
cid = sub.get("character_id") or (res.get("last_response") or {}).get("character_id")
info = json.dumps(pl.get(f"/characters/{cid}"), default=str); (d / "info.json").write_text(info)
for i, k in enumerate(["south", "east", "west", "north"]):
    u = re.findall(r'https?://[^"]+/%s\.png[^"]*' % k, info)
    if u: Image.open(io.BytesIO(requests.get(u[0], headers={"User-Agent": "Mozilla/5.0"}).content)).save(d / f"{i:02d}-{k}.png")
print(n, "charged", gens)
