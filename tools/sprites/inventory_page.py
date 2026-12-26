"""Build the sprite inventory page: every hero's idle pose and battle move by type,
so each new batch adds variety instead of a fifth overhead chop.

    python inventory_page.py     # -> output/inventory/page.html

Reads heroes.json "variety": {"idle", "battle", "move", "status"}; status is
"done" (sprite finished) or "recommended" (the pose and move recommended for the
next batch, not yet chosen). Tag each new hero when their picks are settled.
"""
import base64
import html
import io
import json
from collections import defaultdict
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
PER_WEEK = 2  # reward pace: hero sprites unlocked per week
CROWDED = 4   # a type with this many finished heroes gets flagged


def esc(s):
    return html.escape(str(s), quote=True)


def uri(im, fmt="PNG"):
    b = io.BytesIO()
    im.save(b, fmt, **({"quality": 80} if fmt == "JPEG" else {}))
    return f"data:image/{fmt.lower()};base64,{base64.b64encode(b.getvalue()).decode()}"


def bars(title, key, heroes):
    groups = defaultdict(lambda: {"done": [], "recommended": []})
    for h in heroes:
        groups[h["variety"][key]][h["variety"]["status"]].append(h["name"])
    rows = sorted(groups.items(), key=lambda kv: (-len(kv[1]["done"]), -len(kv[1]["recommended"]), kv[0]))
    top = max(len(g["done"]) + len(g["recommended"]) for _, g in rows)
    out = []
    for label, g in rows:
        d, r = len(g["done"]), len(g["recommended"])
        segs = "".join('<span class="u done"></span>' for _ in range(d)) + "".join('<span class="u rec"></span>' for _ in range(r))
        flag = '<span class="flag">crowded</span>' if d >= CROWDED else ""
        names = esc(", ".join(g["done"])) + (f' <span class="plus">+ {esc(", ".join(g["recommended"]))}</span>' if r else "")
        out.append(f'<div class="brow"><div class="bl"><b>{esc(label)}</b>{flag}</div>'
                   f'<div class="bar" style="--n:{top}" role="img" aria-label="{esc(label)}: {d} done, {r} recommended">{segs}</div>'
                   f'<div class="bn">{d}{f" <span>+{r}</span>" if r else ""}</div>'
                   f'<p class="names">{names}</p></div>')
    return f'<section class="panel"><h2>{esc(title)}</h2>{"".join(out)}</section>'


def card(h):
    v = h["variety"]
    if v["status"] == "done":
        im = Image.open(HERE / h["sprite"]).convert("RGBA")
        pic = (f'<div class="tw"><div class="tile"><img src="{uri(im.resize((im.width * 4, im.height * 4), Image.NEAREST))}" alt="{esc(h["name"])} sprite"></div>'
               f'<button type="button" class="zoom" data-w="{im.width}" data-label="{esc(h["name"])}"></button></div>')
    else:
        pr = Image.open(HERE / "input" / f'{h["slug"]}.png').convert("RGB")
        pr.thumbnail((200, 280))
        pic = f'<div class="tile print"><img src="{uri(pr, "JPEG")}" alt="{esc(h["name"])} woodblock print"></div>'
    return (f'<article class="card{" next" if v["status"] != "done" else ""}">{pic}<div class="meta"><h3>{esc(h["name"])}</h3>'
            f'<p><span class="k">Idle</span> {esc(v["idle"])}</p><p><span class="k">Battle</span> {esc(v["battle"])}</p>'
            f'<p class="mv">{esc(v["move"])}</p></div></article>')


def build():
    cfg = json.loads((HERE / "heroes.json").read_text())
    heroes = [dict(v, slug=k) for k, v in cfg.items() if isinstance(v, dict) and "variety" in v]
    done = [h for h in heroes if h["variety"]["status"] == "done"]
    nxt = [h for h in heroes if h["variety"]["status"] != "done"]
    weeks = len(done) / PER_WEEK
    css = (HERE / "inventory_page.css").read_text() + (HERE / "zoom.css").read_text()
    return f'''<title>Hero Sprite Inventory</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>{css}</style>
<main>
<header><h1>Hero sprite inventory</h1>
<p class="lede">Each finished hero’s idle pose and battle move, sorted by type, with the recommendations for the next batch added in outline. Use it to keep each batch from repeating the same kinds of move.</p></header>
<div class="stats">
<div class="stat"><b>{len(done)}</b><span>hero sprites finished</span></div>
<div class="stat"><b>{weeks:g}</b><span>weeks of rewards at {PER_WEEK} a week</span></div>
<div class="stat"><b>{len(nxt)}</b><span>recommended for batch 4 so far</span></div>
</div>
<p class="key"><span class="u done"></span> finished <span class="u rec"></span> recommended for batch 4 · <span class="flag">crowded</span> {CROWDED} or more finished; steer new heroes elsewhere</p>
<div class="two">{bars("Battle moves", "battle", heroes)}{bars("Idle poses", "idle", heroes)}</div>
<section class="panel"><h2>Finished</h2><div class="cards">{"".join(card(h) for h in done)}</div></section>
<section class="panel"><h2>Batch 4 recommendations</h2><p class="sub">Not chosen yet; pick on the batch 4 page.</p><div class="cards">{"".join(card(h) for h in nxt)}</div></section>
</main>
<script>{(HERE / "zoom.js").read_text()}</script>
'''


def main():
    out = HERE / "output" / "inventory"
    out.mkdir(parents=True, exist_ok=True)
    (out / "page.html").write_text(build())
    print(out / "page.html")


if __name__ == "__main__":
    main()
