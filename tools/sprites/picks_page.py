"""Build a phone-friendly picks page for a batch of hero sprites.

    python picks_page.py input/picks-batch-03.json   # -> output/picks/batch-03/page.html
    python picks_page.py spec.json --root ~/proj/tools/sprites   # run from another folder (e.g. the sprite skill)

The page is published as a claude.ai Artifact with the `db` capability. Each
hero gets one or more sections:

  tiles    candidate images to tap (any number), e.g. the sprite base rounds.
           Saved as {picks: [...]}; round 1 tiles are plain numbers, later
           rounds are "<prefix><n>" ("2-11"). A "<name>b.png" next to a
           candidate replaces it on the page and is labelled "fixed".
           "item" names a tile in its zoom label (default "candidate"; "frame" for stills).
  runs     animated candidates, one tile per run folder (its battle-4x.gif, or
           "file", e.g. idle-4x.gif for the idle state from idle.py),
           picked like tiles: {"runs": [{"dir": "output/battle/<run>", "key": "1"}]}.
  options  written choices, one pick, e.g. battle-move ideas. Saved as
           {choice: <1-based number>}. "show_sprite": true puts the hero's
           chosen sprite (heroes.json "sprite") beside the options.

Each hero starts with their card text (descriptors, story, quote) from
input/hero-text-*.md, found by the hero's "cn" display name; "show_text": false
in the spec turns it off.

Once a sprite base is picked (the "picks" collection), it shows under the
print, so it's in view while choosing the battle move.

Every sprite has a magnifier button (zoom.js / zoom.css) that opens it
full-screen at whole-pixel zoom levels.

Every section has a note box ("note") and a fold-out of notes already dealt
with ("history": [{text, addressed}]). Claude reads and answers them with the
ArtifactData tool: move a handled note into history and clear "note". Each
section saves to its own collection (section "collection", default its id),
one document per hero slug.

Spec (JSON):
  {"name": "batch-03", "title": "Batch 3 Sprites", "heading": "...", "lede": "...",
   "heroes": [{"slug": "zhu-gui", "rank": 92, "cn": "旱地忽律朱贵",
     "sections": [
       {"id": "idle", "collection": "picks", "kind": "tiles", "title": "Sprite base",
        "folded": true, "suggest": ["2-9"],
        "rounds": [{"label": "Round 2", "dir": "output/zhu-gui-2", "prefix": "2-"},
                   {"label": "Round 1", "dir": "output/zhu-gui-1", "prefix": "", "folded": true}]},
       {"id": "battle", "kind": "options", "title": "Battle move", "recommend": 1,
        "options": [{"text": "...", "why": "..."}]}]}]}
The hero's name comes from heroes.json and the print from input/<slug>.png.
"""
import argparse
import base64
import html
import io
import json
import re
from pathlib import Path

from PIL import Image

ASSETS = Path(__file__).resolve().parent  # picks_page.css/.js and zoom.css/.js sit beside this script
HERE = ASSETS  # the sprite project: heroes.json, input/, output/ (--root changes it)
TILE_BG = "#E9E1CF"


def data_uri(img, fmt="PNG", **kw):
    buf = io.BytesIO()
    img.save(buf, fmt, **kw)
    mime = "image/png" if fmt == "PNG" else "image/jpeg"
    return f"data:{mime};base64,{base64.b64encode(buf.getvalue()).decode()}"


def esc(s):
    return html.escape(str(s), quote=True)


def zoom_btn(width):
    """Magnifier beside a sprite; zoom.js opens it full-screen. width is the sprite's own pixel width."""
    return f'<button type="button" class="zoom" data-w="{width}" aria-label="Zoom in on this sprite"></button>'


def tiles_section(hero, sec):
    rounds_html = []
    for rnd in sec["rounds"]:
        d = HERE / rnd["dir"]
        tiles = []
        for p in sorted(d.glob(f"{hero['slug']}-[0-9][0-9].png")):
            n = int(p.stem[-2:])
            key = f"{rnd.get('prefix', '')}{n}"
            fixed = p.with_name(p.stem + "b.png")
            src = fixed if fixed.exists() else p
            im = Image.open(src).convert("RGBA")
            bb = im.getbbox()
            hgt = bb[3] - bb[1] if bb else 0
            big = im.resize((im.width * 4, im.height * 4), Image.NEAREST)
            sug = " sug" if key in sec.get("suggest", []) else ""
            label = key + (" fixed" if src == fixed else "")
            tiles.append(
                f'<div class="tw"><button type="button" class="tile{sug}" data-v="{esc(key)}" aria-pressed="false">'
                f'<img src="{data_uri(big)}" alt="{esc(hero["name"])} {esc(sec.get("item", "candidate"))} {esc(key)}">'
                f'<span class="cap"><b>{esc(label)}</b><span>{hgt}px</span></span></button>{zoom_btn(im.width)}</div>')
        grid = f'<div class="grid">{"".join(tiles)}</div>'
        if rnd.get("folded"):
            rounds_html.append(f'<details class="fold"><summary>{esc(rnd["label"])} (older versions)</summary>{grid}</details>')
        else:
            title = f'<h4 class="run">{esc(rnd["label"])}</h4>' if len(sec["rounds"]) > 1 else ""
            rounds_html.append(title + grid)
    return "".join(rounds_html)


def runs_section(hero, sec):
    """Animated candidates: each run folder's battle-4x.gif, tapped like tiles."""
    tiles = []
    for run in sec["runs"]:
        gif = HERE / run["dir"] / run.get("file", "battle-4x.gif")
        if not gif.exists():
            continue
        key = str(run["key"])
        uri = "data:image/gif;base64," + base64.b64encode(gif.read_bytes()).decode()
        sug = " sug" if key in sec.get("suggest", []) else ""
        with Image.open(gif) as g:
            w = g.width // 4
        tiles.append(
            f'<div class="tw"><button type="button" class="tile anim{sug}" data-v="{esc(key)}" aria-pressed="false">'
            f'<img src="{uri}" alt="{esc(hero["name"])} battle move run {esc(key)}">'
            f'<span class="cap"><b>{esc(run.get("label", key))}</b></span></button>{zoom_btn(w)}</div>')
    if not tiles:
        return '<p class="sub">Still generating.</p>'
    return f'<div class="grid">{"".join(tiles)}</div>'


def options_section(hero, sec):
    items = []
    for i, opt in enumerate(sec["options"], 1):
        rec = i == sec.get("recommend")
        badge = '<span class="badge">Recommended</span> ' if rec else ""
        why = f'<span class="why">{esc(opt["why"])}</span>' if opt.get("why") else ""
        items.append(
            f'<button type="button" class="opt{" rec" if rec else ""}" data-v="{i}" aria-pressed="false">'
            f'<span class="dot" aria-hidden="true"></span><span class="otext">{badge}<b>{i}.</b> {esc(opt["text"])}{why}</span></button>')
    opts = f'<div class="opts" role="group">{"".join(items)}</div>'
    if sec.get("show_sprite") and hero.get("sprite"):
        im = Image.open(HERE / hero["sprite"]).convert("RGBA")
        big = im.resize((im.width * 4, im.height * 4), Image.NEAREST)
        ref = (f'<figure class="ref"><img src="{data_uri(big)}" alt="{esc(hero["name"])} sprite base">'
               f'<figcaption>Sprite base</figcaption>{zoom_btn(im.width)}</figure>')
        return f'<div class="withref">{ref}{opts}</div>'
    return opts


TEXT_FIELDS = [("Star", "Star"), ("Nickname", "Nickname"), ("Weapon", "Weapon"), ("Background", "Background"),
               ("Hometown", "Hometown"), ("Liangshan role", "Liangshan role"), ("Looks", "Looks"), ("Backstory", "Story")]


def hero_text(cn):
    """The hero's settled card text from input/hero-text-*.md, found by the "## ... <cn>" heading:
    [(label, value)] for TEXT_FIELDS, plus ("Quote", (chinese, english)). Source marks like [V ch. 11]
    and word counts are dropped; empty when the hero has no text yet."""
    txt = "\n".join(f.read_text() for f in sorted((HERE / "input").glob("hero-text-*.md")))
    m = re.search(r"\n## [^\n]*" + re.escape(cn) + r"[^\n]*\n(.*?)(?=\n## |\n---|\Z)", txt, re.S)
    if not m:
        return []
    clean = lambda v: re.sub(r"\s+", " ", re.sub(r"\s*\[[^\]]*\]|\s*\(Wikipedia\)", "", v)).strip(" ·")
    found, quote = {}, None
    lines = m.group(1).split("\n")
    for i, line in enumerate(lines):
        if not line.startswith("- **"):
            continue
        parts = re.split(r"\*\*([^*]+?):\*\*", line[2:])
        for label, val in zip(parts[1::2], parts[2::2]):
            key = next((k for k, _ in TEXT_FIELDS if label.startswith(k)), None)
            if key and key not in found:
                found[key] = clean(val)
            if label == "Quote":
                en = next((re.search(r"\*(.+?)\*", l).group(1) for l in lines[i + 1:i + 3] if re.search(r"^\s+(- )?\*", l)), "")
                quote = (clean(val), en)
    out = [(name, found[k]) for k, name in TEXT_FIELDS if k in found]
    return out + ([("Quote", quote)] if quote else [])


def text_html(hero):
    rows = []
    for label, val in hero_text(hero.get("cn", "")):
        if label == "Quote":
            val = f'<span class="zh">{esc(val[0])}</span>{f"<br><i>{esc(val[1])}</i>" if val[1] else ""}'
        else:
            val = esc(val)
        rows.append(f'<dt>{esc(label)}</dt><dd>{val}</dd>')
    if not rows:
        return '<div class="sec ctext"><h3 class="sh">Card text</h3><p class="sub">No settled card text yet.</p></div>'
    return f'<div class="sec ctext"><h3 class="sh">Card text</h3><dl>{"".join(rows)}</dl></div>'


def section_html(hero, sec):
    coll = sec.get("collection", sec["id"])
    kind = sec["kind"]
    body = {"tiles": tiles_section, "runs": runs_section, "options": options_section}[kind](hero, sec)
    kind = "tiles" if kind == "runs" else kind  # runs are picked like tiles
    intro = f'<p class="sub">{esc(sec["intro"])}</p>' if sec.get("intro") else ""
    nid = f'note-{sec["id"]}-{hero["slug"]}'
    inner = (f'{intro}{body}'
             f'<label class="nl" for="{nid}">New note for Claude <span>{esc(sec.get("note_hint", "local fixes or new generations"))}</span></label>'
             f'<textarea id="{nid}" rows="2"></textarea><p class="st" aria-live="polite"></p>'
             f'<details class="fold hist" hidden><summary>Earlier notes (addressed)</summary><ul></ul></details>')
    attrs = f'class="sec" data-coll="{esc(coll)}" data-kind="{kind}" data-slug="{esc(hero["slug"])}"'
    if sec.get("folded"):
        return (f'<details {attrs}><summary class="sh">{esc(sec["title"])} <span class="chosen"></span></summary>'
                f'<div class="secbody">{inner}</div></details>')
    return f'<div {attrs}><h3 class="sh">{esc(sec["title"])} <span class="chosen"></span></h3>{inner}</div>'


def build(spec):
    heroes_cfg = json.loads((HERE / "heroes.json").read_text())
    blocks, nav = [], []
    for hero in spec["heroes"]:
        slug = hero["slug"]
        hero["name"] = heroes_cfg[slug]["name"]
        hero["sprite"] = heroes_cfg[slug].get("sprite")
        prpath = HERE / "input" / f"{slug}.png"
        if prpath.exists():
            pr = Image.open(prpath).convert("RGB")
            pr.thumbnail((660, 970))  # big enough to zoom into; shown about 140 px wide
            side = (f'<div class="pw"><img class="print" src="{data_uri(pr, "JPEG", quality=80)}" alt="{esc(hero["name"])} woodblock print">'
                    f'<button type="button" class="zoom" data-smooth="1" data-w="{pr.width // 8}" '
                    f'data-label="{esc(hero["name"])} · woodblock print" aria-label="Zoom in on the print"></button></div>')
        else:
            side = f'<div class="print noprint"><p>No woodblock print.</p><p>{esc(hero.get("ref_note", ""))}</p></div>'
        # filled by picks_page.js with the hero's picked sprite base, to refer to when choosing the battle move
        side = (f'<div class="side">{side}<figure class="base" data-slug="{esc(slug)}" hidden>'
                f'<figcaption>Sprite base</figcaption><div class="bimgs"></div></figure></div>')
        secs = (text_html(hero) if spec.get("show_text", True) else "") + "".join(section_html(hero, s) for s in hero["sections"])
        rank = f'<span class="rank">{hero["rank"]}</span> ' if hero.get("rank") else ""
        cn = f' <span class="cn">{esc(hero["cn"])}</span>' if hero.get("cn") else ""
        blocks.append(
            f'<section class="hero" id="{esc(slug)}"><h2>{rank}{esc(hero["name"])}{cn}</h2>'
            f'<div class="row">{side}<div class="secs">{secs}</div></div></section>')
        nav.append(f'<a href="#{esc(slug)}">{esc(hero["name"])}</a>')
    css = (ASSETS / "picks_page.css").read_text() + (ASSETS / "zoom.css").read_text()
    js = (ASSETS / "picks_page.js").read_text() + (ASSETS / "zoom.js").read_text()
    return (f'<title>{esc(spec["title"])}</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n'
            f'<style>{css}</style>\n<main><h1>{esc(spec.get("heading", spec["title"]))}</h1>'
            f'<p class="lede">{spec.get("lede", "")}</p><p class="banner" id="conn">Connecting…</p>'
            f'<nav aria-label="Heroes">{"".join(nav)}</nav>{"".join(blocks)}</main>\n<script>{js}</script>\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--root", help="sprite project folder (heroes.json, input/, output/); default: this script's folder")
    a = ap.parse_args()
    global HERE
    if a.root:
        HERE = Path(a.root).resolve()
    spec = json.loads(Path(a.spec).read_text())
    out = HERE / "output" / "picks" / spec["name"]
    out.mkdir(parents=True, exist_ok=True)
    (out / "page.html").write_text(build(spec))
    print(out / "page.html")


if __name__ == "__main__":
    main()
