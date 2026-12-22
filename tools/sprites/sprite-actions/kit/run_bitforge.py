"""Escorts in Hong's style via bitforge style_image. Usage: run_bitforge.py <name>"""
import sys, datetime
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import pixellab as pl
K = Path(__file__).resolve().parent
BASE = ("pixel art chibi Song dynasty figure in exactly the same style, size and proportions as the style image: stocky body, "
        "wide robe, small feet, blank face with no eyes or mouth, no beard, standing facing the camera, plain background extra, ")
D = {"banner": "imperial escort in a plain dull red tunic and small black cap, holding a tall pole with a small yellow banner",
     "parasol": "servant in a plain grey-blue robe and small black cap, holding a tall yellow ceremonial parasol",
     "official-1": "minor official in a plain green robe and black official's hat with short wings, hands folded",
     "official-2": "minor official in a plain slate blue robe and black official's hat with short wings, hands folded",
     "official-3": "minor official in a plain brown robe and black official's hat with short wings, hands folded"}
n = sys.argv[1]; out = K / "results/entourage/3" / f"{n}.png"; assert not out.exists()
hong = Image.open(K / "inputs/marshal-hong-64.png").convert("RGBA")
res = pl.post("/create-image-bitforge", {"description": BASE + D[n], "image_size": {"width": 64, "height": 64},
    "style_image": pl.b64image(hong), "style_strength": 60, "no_background": True, "view": "side", "direction": "south",
    "outline": "single color black outline", "shading": "basic shading", "detail": "medium detail"})
gens = pl.log_spend("create-image-bitforge", res.get("usage"), f"sprite-actions escort {n} v3")
pl.decode_image(res["image"]).save(out)
open(K / "results/log.md", "a").write(f"| {datetime.date.today()} | escort-{n} | 2 | create-image-bitforge 64, Hong style | {gens} |\n")
print(n, "charged", gens)
