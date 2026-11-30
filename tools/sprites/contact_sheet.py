"""One PNG comparing my reference crops with each endpoint's output, all at 4x.

    python contact_sheet.py   # -> output/contact-sheet.png
    python contact_sheet.py --out contact-sheet-run2.png \
        --row "Run 2" output/style-v2-run2/guan-sheng-*.png --row "Run 1 picks" ...
    python contact_sheet.py --out contact-sheet-li-kui-1.png --print input/li-kui.png --row ...

--print puts the hero's woodblock print down the left side at the sheet's
height, so every candidate is judged against the art it should match.

Refuses to overwrite an existing sheet.
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
SCALE = 4
CELL = 64 * SCALE
GAP = 12
PER_ROW = 8
BG = (110, 125, 140)  # replaced by the poster's own background if crop_refs ran


def poster_bg():
    p = OUT / "refs" / "index.png"
    if not p.exists():
        return BG
    # The index sheet keeps the poster's background; its commonest colour is it.
    idx = Image.open(p).convert("RGB")
    colours = idx.getcolors(1 << 24)
    return max(colours)[1] if colours else BG


def row_images(paths):
    out = []
    for p in paths:
        im = Image.open(p).convert("RGBA")
        out.append((f"{p.parent.name}/{p.stem}", im.resize((im.width * SCALE, im.height * SCALE), Image.NEAREST)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="contact-sheet.png")
    ap.add_argument("--print", dest="print_path", help="woodblock print to show beside the sheet")
    ap.add_argument("--row", nargs="+", action="append", metavar=("TITLE", "PNG"),
                    help="a titled row of images; repeat for more rows")
    args = ap.parse_args()
    dest = OUT / args.out
    if dest.exists():
        raise SystemExit(f"{dest} exists; pass a new --out")
    bg = poster_bg()
    sections = [(r[0], [Path(p) for p in r[1:]]) for r in args.row] if args.row else [
        ("My crops (poster, native size)", sorted((OUT / "refs").glob("ref-*-64.png"))),
        ("generate-with-style-v2 (Pro, 3-4 style refs, palette forced)", sorted((OUT / "style-v2").glob("*.png"))),
        ("create-image-bitforge (1 style image, palette forced)", sorted((OUT / "bitforge").glob("*.png"))),
    ]
    sections = [(t, row_images(ps)) for t, ps in sections if ps]
    W = GAP + PER_ROW * (CELL + GAP)
    H = GAP
    for _, ims in sections:
        H += 28 + ((len(ims) + PER_ROW - 1) // PER_ROW) * (CELL + 18 + GAP)
    sheet = Image.new("RGB", (W, H), (244, 241, 234))
    d = ImageDraw.Draw(sheet)
    y = GAP
    for title, ims in sections:
        d.text((GAP, y + 6), title, fill=(20, 20, 20))
        y += 28
        for i, (name, im) in enumerate(ims):
            x = GAP + (i % PER_ROW) * (CELL + GAP)
            yy = y + (i // PER_ROW) * (CELL + 18 + GAP)
            d.rectangle([x, yy, x + CELL - 1, yy + CELL - 1], fill=bg)
            sheet.paste(im, (x + (CELL - im.width) // 2, yy + CELL - im.height), im)
            d.text((x, yy + CELL + 3), name, fill=(80, 80, 80))
        y += ((len(ims) + PER_ROW - 1) // PER_ROW) * (CELL + 18 + GAP)
    if args.print_path:
        pr = Image.open(args.print_path).convert("RGB")
        ph = H - 28 - GAP
        pr = pr.resize((round(pr.width * ph / pr.height), ph), Image.LANCZOS)
        full = Image.new("RGB", (GAP + pr.width + W, H), (244, 241, 234))
        ImageDraw.Draw(full).text((GAP, GAP + 6), f"Print: {Path(args.print_path).name}", fill=(20, 20, 20))
        full.paste(pr, (GAP, GAP + 28))
        full.paste(sheet, (GAP + pr.width, 0))
        sheet, W = full, full.width
    sheet.save(dest)
    print(f"wrote {dest} ({W}x{H})")


if __name__ == "__main__":
    main()
