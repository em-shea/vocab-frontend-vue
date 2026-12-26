"""Muted, thinner escorts for Hong, recolored and edited from skill candidates (free).
Output: results/entourage/5/<name>.png"""
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent / "results/entourage/5"
O = str(ROOT / "output/escort-officials-1/escort-officials-%s.png")
A = str(ROOT / "output/escort-attendants-1/escort-attendants-%s.png")
RED = [(94,42,34), (158,73,53), (200,96,62)]
GRN = [(52,69,47), (86,107,60)]

def ramp(src, dst): return dict(zip(src, dst))

def build(name, path, cmap=None, region_maps=(), erase=(), keep=()):
    im = Image.open(path).convert("RGBA"); px = im.load()
    for y in range(48):
        for x in range(48):
            r, g, b, a = px[x, y]
            if not a: continue
            if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in erase) and (x, y) not in keep:
                px[x, y] = (0, 0, 0, 0); continue
            c = (r, g, b)
            for (x0, y0, x1, y1), m in region_maps:
                if x0 <= x <= x1 and y0 <= y <= y1 and c in m: c = m[c]; break
            else:
                if cmap and c in cmap: c = cmap[c]
            px[x, y] = (*c, 255)
    return im

def draw_edict(im):
    # yellow-wrapped edict box resting on the raised hand
    px = im.load()
    edge, fill, hi, tie = (120,88,34), (206,164,62), (232,200,118), (150,52,40)
    for y in range(17, 22):
        for x in range(10, 18):
            px[x, y] = (*(edge if y in (17, 21) or x in (10, 17) else fill), 255)
    for x in range(11, 17): px[x, 18] = (*hi, 255)
    for y in range(17, 22): px[13, y] = (*tie, 255)
    return im

jobs = {
 "clerk-green":  (O % "02", dict(cmap=ramp(GRN, [(50,56,48), (88,96,80)]))),
 "clerk-slate":  (O % "05", dict(cmap=ramp(RED, [(46,50,58), (70,76,86), (98,104,112)]))),
 "clerk-black":  (O % "06", dict(cmap=ramp(RED, [(34,32,34), (50,48,50), (70,67,68)]))),
 "runner-brown": (A % "03", dict(cmap=ramp(RED[:2], [(52,42,36), (84,70,58)]))),
 "runner-black": (A % "18", dict(erase=[(5,3,16,15)], keep={(14,y) for y in range(13,16)})),
 "parasol":      (A % "21", dict(region_maps=[((0,0,24,11), ramp([(232,196,126),(157,124,76),(233,223,196)],
                                                [(58,64,80),(36,40,52),(84,90,104)]))])),
 "edict":        (A % "08", dict(cmap=ramp(RED[:2], [(52,58,66), (82,90,98)]),
                                 erase=[(0,0,15,47)], keep={(x,y) for x in (14,15) for y in (21,22,23)})),
}
for name, (p, kw) in jobs.items():
    im = build(name, p, **kw)
    if name == "edict": draw_edict(im)
    im.save(OUT / f"{name}.png")
print("ok", len(jobs))

# --- Round 2 for the bearers and runners: long trousers, clerk skin tone, no cap flaps ---
SKIN = {(241,220,203): (207,174,152), (207,174,152): (178,144,124)}
TROUSER = (46,44,46)
def fix_bearer(name):
    p = OUT / f"{name}.png"; im = Image.open(p).convert("RGBA"); px = im.load()
    face = [x for x in range(48) if px[x,13][3] and px[x,13][:3] in SKIN]
    fx0, fx1 = min(face), max(face)
    for y in range(48):
        for x in range(48):
            r,g,b,a = px[x,y]
            if not a: continue
            c = (r,g,b)
            if 10 <= y <= 15 and c in {(26,26,31),(43,46,52)} and not (fx0-1 <= x <= fx1+1):
                px[x,y] = (0,0,0,0); continue
            if y >= 35 and c != (26,26,31) and x > 16:
                c = TROUSER
            c = SKIN.get(c, c)
            px[x,y] = (*c, 255)
    im.save(OUT / f"{name}-2.png")
for n in ["runner-brown","runner-black","parasol","edict"]: fix_bearer(n)
print("round 2 ok")
