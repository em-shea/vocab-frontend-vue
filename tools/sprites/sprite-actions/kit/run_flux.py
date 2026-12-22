"""Pixflux tries. Usage: run_flux.py <name> <out-dir> <w> <h> <desc> [init.png strength]"""
import sys, json, datetime
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import pixellab as pl
K = Path(__file__).resolve().parent; PAL = json.load(open(K / "palettes.json"))
name, out, w, h, desc = sys.argv[1:6]; out = Path(out); out.mkdir(parents=True, exist_ok=True)
pal = PAL["tiger"] if "tiger" in name else PAL["marshal-hong"] + PAL["the-abbot"]
pi = Image.new("RGB", (len(pal), 1))
for i, c in enumerate(pal): pi.putpixel((i, 0), tuple(int(c[k:k+2], 16) for k in (1, 3, 5)))
body = {"description": desc, "image_size": {"width": int(w), "height": int(h)}, "outline": "single color black outline",
        "shading": "flat shading", "detail": "low detail", "view": "side", "no_background": True, "color_image": pl.b64image(pi)}
if len(sys.argv) > 6:
    body["init_image"] = pl.b64image(Image.open(sys.argv[6]).convert("RGB")); body["init_image_strength"] = int(sys.argv[7])
res = pl.post("/create-image-pixflux", body)
gens = pl.log_spend("create-image-pixflux", res.get("usage"), f"sprite-actions {name}")
f = out / f"{name}.png"; assert not f.exists(); pl.decode_image(res["image"]).save(f)
open(K / "results/log.md", "a").write(f"| {datetime.date.today()} | {name} | - | create-image-pixflux {w}x{h} | {gens} |\n")
print(name, "charged", gens)
