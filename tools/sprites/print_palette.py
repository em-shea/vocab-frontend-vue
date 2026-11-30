"""Extract a 15-colour sprite palette from a woodblock print.

    python print_palette.py input/guan-sheng.png [--out output/palette/guan-sheng]

Method:
  1. Work in CIE Lab (D65). Downsample the print so the scan's grain doesn't dominate.
  2. Paper = the most common light colour; ink = the darkest low-chroma colour.
  3. Drop pixels near paper or ink; group the rest into pigment families by hue
     angle (circular k-means on Lab hue, weighted by chroma), plus a "neutral"
     family for low-chroma greys. Keep the largest FAMILIES families.
  4. Each family gives a shadow / base / highlight step (median Lab of its dark,
     middle and light lightness bands).
  Result: ink + paper + paper-shadow + 4 families x 3 = 15 colours.

With --shared, ink, paper and paper shadow are the fixed SHARED colours instead
of the print's, so every hero shares them; the four pigment families still come
from the print. Chosen 27 Nov: ink is the site's --c-ink-deeper navy; paper is a
blush close to the faces in the prints, so pale faces stand off the cream panels.

Writes <out>.png (15x1, one pixel per colour), <out>.gpl (GIMP/Aseprite palette)
and <out>-preview.png (swatches, plus the print re-coloured with the palette).
"""
import argparse
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SHARED = {"ink": "#0F1222", "paper shadow": "#CFAE98", "paper": "#F1DCCB"}
FAMILIES = 4
WORK_SIZE = 480  # long side used for analysis
NEUTRAL_CHROMA = 9  # below this a pixel has no useful hue
NEAR = 14  # ΔE within which a pixel counts as paper or ink
INK_CHROMA = 6  # ink is near-grey; a dark pixel with more colour is pigment (navy)
MERGE_DEG = 20  # hue families closer than this are one pigment
HUE_REACH = 40  # --hues: how far from a named hue a pixel may be and still join it


# --- colour space -----------------------------------------------------------

def srgb_to_lab(rgb):
    c = rgb.astype(np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124564, 0.3575761, 0.1804375],
                  [0.2126729, 0.7151522, 0.0721750],
                  [0.0193339, 0.1191920, 0.9503041]])
    xyz = c @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 216 / 24389, np.cbrt(xyz), (24389 / 27 * xyz + 16) / 116)
    return np.stack([116 * f[..., 1] - 16,
                     500 * (f[..., 0] - f[..., 1]),
                     200 * (f[..., 1] - f[..., 2])], axis=-1)


def lab_to_srgb(lab):
    lab = np.asarray(lab, dtype=np.float64)
    fy = (lab[..., 0] + 16) / 116
    fx = fy + lab[..., 1] / 500
    fz = fy - lab[..., 2] / 200
    f = np.stack([fx, fy, fz], axis=-1)
    xyz = np.where(f ** 3 > 216 / 24389, f ** 3, (116 * f - 16) / (24389 / 27))
    xyz *= np.array([0.95047, 1.0, 1.08883])
    m = np.array([[3.2404542, -1.5371385, -0.4985314],
                  [-0.9692660, 1.8760108, 0.0415560],
                  [0.0556434, -0.2040259, 1.0572252]])
    c = np.clip(xyz @ m.T, 0, 1)
    c = np.where(c > 0.0031308, 1.055 * c ** (1 / 2.4) - 0.055, 12.92 * c)
    return np.round(c * 255).astype(np.uint8)


def hexes(rgbs):
    return ["#%02x%02x%02x" % tuple(int(v) for v in c) for c in rgbs]


def shared_labs():
    """Ink, paper shadow and paper, in that order."""
    rgb = np.array([[[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in SHARED.values()]], dtype=np.uint8)
    return list(srgb_to_lab(rgb)[0])


# --- analysis ---------------------------------------------------------------

def load_lab(path):
    img = Image.open(path).convert("RGB")
    scale = WORK_SIZE / max(img.size)
    if scale < 1:
        img = img.resize((round(img.width * scale), round(img.height * scale)), Image.BOX)
    return img, srgb_to_lab(np.asarray(img)).reshape(-1, 3)


def mode_colour(lab, mask):
    """Median Lab of the most populated 4-unit Lab bin among masked pixels."""
    pts = lab[mask]
    bins = np.floor(pts / 4).astype(int)
    keys, inv, counts = np.unique(bins, axis=0, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    # Smooth by also counting the 26 neighbouring bins, so a grainy paper
    # doesn't split its votes across many bins.
    lookup = {tuple(k): c for k, c in zip(keys, counts)}
    offs = [(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)]
    smooth = np.array([sum(lookup.get((a + i, b + j, c + k), 0) for i, j, k in offs)
                       for a, b, c in keys])
    best = np.argmax(smooth)
    near = np.linalg.norm(bins - keys[best], axis=1) <= 1.8
    return np.median(pts[near], axis=0)


def circular_kmeans(hue, weight, k, restarts=12, iters=60, seed=0):
    """k-means on hue angle (radians). Returns labels and centre angles."""
    rng = np.random.default_rng(seed)
    best = None
    for _ in range(restarts):
        centres = rng.choice(hue, size=k, replace=False, p=weight / weight.sum())
        for _ in range(iters):
            d = np.abs(np.angle(np.exp(1j * (hue[:, None] - centres[None, :]))))
            labels = d.argmin(1)
            new = np.array([np.angle(np.sum(weight[labels == i] * np.exp(1j * hue[labels == i])))
                            if np.any(labels == i) else centres[i] for i in range(k)])
            if np.allclose(new, centres):
                break
            centres = new
        cost = np.sum(weight * d[np.arange(len(hue)), labels] ** 2)
        if best is None or cost < best[0]:
            best = (cost, labels, centres)
    return best[1], best[2]


def ramp(pts, vivid=True):
    """Shadow / base / highlight from a family's pixels, by lightness band.

    vivid: use only the more colourful half of the family, so stains and
    paper showing through don't dull the pigment.
    """
    if vivid:
        C = np.hypot(pts[:, 1], pts[:, 2])
        pts = pts[C >= np.median(C)]
    L = pts[:, 0]
    lo, mid_lo, mid_hi, hi = np.percentile(L, [18, 38, 62, 85])
    shadow = np.median(pts[L <= lo], axis=0)
    base = np.median(pts[(L >= mid_lo) & (L <= mid_hi)], axis=0)
    light = np.median(pts[L >= hi], axis=0)
    # Pixel-art ramps need visible steps; push them apart if the print is flat.
    if base[0] - shadow[0] < 10:
        shadow = shadow.copy(); shadow[0] = base[0] - 10
    if light[0] - base[0] < 10:
        light = light.copy(); light[0] = base[0] + 10
    return [shadow, base, light]


def extract(path, families=FAMILIES, shared=False, hues=None):
    img, lab = load_lab(path)
    L, a, b = lab.T
    C = np.hypot(a, b)

    # Paper is the lightest big area, not just the commonest light-ish one: a
    # print with a blue sky would otherwise read the sky as paper.
    paper = mode_colour(lab, (L > max(70, np.percentile(L, 85))) & (C < 35))
    # Ink is only the very darkest pixels: a wider cut swallows dark indigo.
    ink = np.median(lab[L <= np.percentile(L, 2)], axis=0)

    dpaper = np.linalg.norm(lab - paper, axis=1)
    dink = np.linalg.norm(lab - ink, axis=1)
    rest = (dpaper > NEAR) & ((dink > NEAR) | (C >= INK_CHROMA))

    chromatic = rest & (C >= NEUTRAL_CHROMA)
    neutral = rest & (C < NEUTRAL_CHROMA)
    hue = np.arctan2(b[chromatic], a[chromatic])
    if hues:
        # Families named by hand after a look at the print: every pixel with
        # any colour goes to the nearest named hue, within HUE_REACH degrees.
        tinted = rest & (C >= INK_CHROMA)
        th = np.arctan2(b[tinted], a[tinted])
        cs = np.radians(hues)
        d = np.abs(np.angle(np.exp(1j * (th[:, None] - cs[None, :]))))
        near = d.argmin(1)
        ok = d.min(1) <= np.radians(HUE_REACH)
        fams = [(f"hue {h:.0f}°", int((ok & (near == i)).sum()), ramp(lab[tinted][ok & (near == i)]))
                for i, h in enumerate(hues)]
        fams.sort(key=lambda f: f[2][1][0])
        return finish(img, paper, ink, fams, shared, rest)
    # Over-cluster, then merge clusters closer than MERGE_DEG: warm prints
    # otherwise spend every family on oranges a few degrees apart and lose
    # the small but distinct ones (indigo).
    k = families + 3
    labels, centres = circular_kmeans(hue, C[chromatic], k)
    centres = list(centres)
    members = [[i] for i in range(k)]
    while True:
        pairs = [(abs(np.angle(np.exp(1j * (centres[i] - centres[j])))), i, j)
                 for i in range(len(centres)) for j in range(i + 1, len(centres))]
        d, i, j = min(pairs)
        if np.degrees(d) >= MERGE_DEG:
            break
        members[i] += members.pop(j)
        centres.pop(j)
        m = np.isin(labels, members[i])
        centres[i] = np.angle(np.sum(C[chromatic][m] * np.exp(1j * hue[m])))
    groups = [lab[chromatic][np.isin(labels, ms)] for ms in members]
    names = [f"hue {np.degrees(c) % 360:.0f}°" for c in centres]
    if neutral.sum():
        groups.append(lab[neutral]); names.append("neutral")
    order = np.argsort([-len(g) for g in groups])[:families]
    fams = [(names[i], len(groups[i]), ramp(groups[i], vivid=names[i] != "neutral")) for i in order]
    # Order families dark-to-light by base lightness so the strip reads well.
    fams.sort(key=lambda f: f[2][1][0])
    return finish(img, paper, ink, fams, shared, rest)


def finish(img, paper, ink, fams, shared, rest):
    paper_shadow = paper.copy(); paper_shadow[0] -= 14
    if shared:
        ink, paper_shadow, paper = shared_labs()
    labs = [ink, paper_shadow, paper] + [c for _, _, r in fams for c in r]
    names_out = ["ink", "paper shadow", "paper"] + [
        f"{n} {step}" for n, _, _ in fams for step in ("shadow", "base", "highlight")]
    return img, np.array(labs), names_out, fams, rest.mean()


# --- outputs ----------------------------------------------------------------

def write_outputs(img, labs, names, fams, out, title):
    out.parent.mkdir(parents=True, exist_ok=True)
    rgb = lab_to_srgb(labs)

    strip = Image.fromarray(rgb[None, :, :], "RGB")
    strip.save(out.with_suffix(".png"))

    with open(out.with_suffix(".gpl"), "w") as f:
        f.write(f"GIMP Palette\nName: {title}\nColumns: 3\n#\n")
        for (r, g, b_), n in zip(rgb, names):
            f.write(f"{r:3d} {g:3d} {b_:3d}\t{n}\n")

    # Preview: the print, the print snapped to the palette, and labelled swatches.
    lab_img = srgb_to_lab(np.asarray(img)).reshape(-1, 3)
    nearest = np.argmin(np.linalg.norm(lab_img[:, None] - labs[None], axis=2), axis=1)
    snapped = Image.fromarray(rgb[nearest].reshape(img.height, img.width, 3), "RGB")
    sw, pad = 40, 12
    panel_w = 3 * sw + 200
    W = img.width * 2 + panel_w + pad * 4
    H = max(img.height, 5 * (sw + 6) + 20) + pad * 2 + 20
    sheet = Image.new("RGB", (W, H), (245, 243, 238))
    d = ImageDraw.Draw(sheet)
    sheet.paste(img, (pad, pad + 20)); d.text((pad, pad), "print", fill=(0, 0, 0))
    x2 = img.width + pad * 2
    sheet.paste(snapped, (x2, pad + 20)); d.text((x2, pad), "snapped to palette", fill=(0, 0, 0))
    x3 = x2 + img.width + pad
    rows = [("ink / paper", [0, 1, 2])] + [
        (n, [3 + 3 * i, 4 + 3 * i, 5 + 3 * i]) for i, (n, _, _) in enumerate(fams)]
    for r, (label, idx) in enumerate(rows):
        y = pad + 20 + r * (sw + 6)
        for j, k in enumerate(idx):
            d.rectangle([x3 + j * sw, y, x3 + (j + 1) * sw - 1, y + sw - 1], fill=tuple(rgb[k]))
        d.text((x3 + 3 * sw + 8, y + 4), label, fill=(0, 0, 0))
        d.text((x3 + 3 * sw + 8, y + 18), " ".join(hexes(rgb[idx])), fill=(90, 90, 90))
    sheet.save(out.parent / (out.name + "-preview.png"))
    return hexes(rgb)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("print_image")
    ap.add_argument("--out", help="output path stem (default output/palette/<name>)")
    ap.add_argument("--families", type=int, default=FAMILIES)
    ap.add_argument("--shared", action="store_true", help="ink and paper from the site tokens")
    ap.add_argument("--hues", type=float, nargs="+",
                    help="name the families' hues (degrees) instead of finding them, e.g. 290 35 75 120")
    args = ap.parse_args()
    src = Path(args.print_image)
    out = Path(args.out) if args.out else Path(__file__).parent / "output" / "palette" / src.stem
    img, labs, names, fams, frac = extract(src, args.families, args.shared, args.hues)
    hx = write_outputs(img, labs, names, fams, out, src.stem)
    print(f"{len(hx)} colours ({frac:.0%} of pixels were pigment, not paper/ink)")
    for h, n in zip(hx, names):
        print(f"  {h}  {n}")
    for n, count, _ in fams:
        print(f"  family {n}: {count} px")
    print(f"wrote {out}.png, {out}.gpl, {out}-preview.png")


if __name__ == "__main__":
    main()
