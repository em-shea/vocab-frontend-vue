"""One HTML page of every battle run, each GIF beside the hero's print, for phones.

    python gallery.py   # -> output/gallery/index.html

Everything is embedded as data URIs (GIFs as they are, prints shrunk to JPEG),
so the page can be published as an Artifact and opened from a link. A run's
optional notes.txt is shown under it. Newest runs first within each hero; once a
hero's battle entry has a "pick", only that run and newer ones are shown.
"""
import base64
import html
import io
import json
from pathlib import Path

from PIL import Image

from contact_sheet import poster_bg

HERE = Path(__file__).resolve().parent
BATTLE = HERE / "output" / "battle"
OUT = HERE / "output" / "gallery" / "index.html"
ENGINES = {"pixminimax": "PixMiniMax", "v3": "Animate v3", "trimmed": "Trimmed"}


def data_uri(path):
    return "data:image/gif;base64," + base64.b64encode(path.read_bytes()).decode()


def print_uri(slug):
    im = Image.open(HERE / "input" / f"{slug}.png").convert("RGB")
    im.thumbnail((360, 520))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def runs_by_hero(heroes):
    """Runs per hero, numbered in the order they were made (by GIF time), newest first."""
    out = {}
    gifs = sorted((d / "battle-4x.gif" for d in BATTLE.iterdir() if (d / "battle-4x.gif").exists()),
                  key=lambda g: g.stat().st_mtime)
    for gif in gifs:
        d = gif.parent
        slug = next((s for s in heroes if d.name.startswith(s + "-")), None)
        if slug is None:
            continue
        engine = d.name[len(slug) + 1:].rsplit("-", 1)[0]
        notes = (d / "notes.txt").read_text().strip() if (d / "notes.txt").exists() else ""
        runs = out.setdefault(slug, [])
        runs.append((f"Run {len(runs) + 1} · {ENGINES.get(engine, engine)}", gif, notes))
    return {s: runs[::-1] for s, runs in out.items()}


def main():
    heroes = {k: v for k, v in json.loads((HERE / "heroes.json").read_text()).items()
              if isinstance(v, dict) and "battle" in v}
    stage = "#%02x%02x%02x" % poster_bg()
    sections = []
    for slug, runs in runs_by_hero(heroes).items():
        h = heroes[slug]
        pick = h["battle"].get("pick")
        if pick:  # the chosen run, plus any newer ones still to review
            since = (HERE / pick / "battle-4x.gif").stat().st_mtime
            runs = [r for r in runs if r[1].stat().st_mtime >= since]
        cards = "".join(
            f'<figure class="run"><img class="sprite" src="{data_uri(gif)}" alt="{html.escape(label)}" '
            f'width="256" height="256"><figcaption><b>{html.escape(label)}</b>'
            f'{"<span>" + html.escape(notes) + "</span>" if notes else ""}</figcaption></figure>'
            for label, gif, notes in runs)
        sections.append(
            f'<section class="hero"><header><h2>{html.escape(h["name"])}</h2>'
            f'<p>{html.escape(h["battle"]["motion"])}</p></header>'
            f'<div class="row"><figure class="print"><img src="{print_uri(slug)}" alt="Woodblock print of {html.escape(h["name"])}">'
            f'<figcaption>Kuniyoshi print</figcaption></figure>{cards}</div></section>')
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(TEMPLATE.replace("{{STAGE}}", stage).replace("{{SECTIONS}}", "\n".join(sections)))
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB)")


TEMPLATE = """<title>Haohaotiantian Battle Moves</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Shippori+Mincho:wght@600&family=IBM+Plex+Sans:wght@400;600&display=swap">
<style>
/* Layout: one column of heroes; in each, the print then the runs, wrapping on phones. */
:root {
  --ground: #FAF5EA; --panel: #FFFDF7; --ink: #1B2140; --muted: #5d6280;
  --rule: #e4dccb; --stage: {{STAGE}};
  --display: "Shippori Mincho", "Songti SC", Georgia, serif;
  --body: "IBM Plex Sans", system-ui, sans-serif;
}
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --ground: #12152a; --panel: #1b2038; --ink: #ece6d8; --muted: #a3a7c0; --rule: #2c3252; color-scheme: dark } }
:root[data-theme="dark"] {
  --ground: #12152a; --panel: #1b2038; --ink: #ece6d8; --muted: #a3a7c0; --rule: #2c3252; color-scheme: dark }
body { background: var(--ground); color: var(--ink); font: 15px/1.5 var(--body);
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px));
  padding-block: 20px 40px; }
main { max-width: 1100px; margin: 0 auto; display: grid; gap: 28px; }
h1 { font: 600 1.7rem/1.2 var(--display); margin: 0; text-wrap: balance; }
.lede { color: var(--muted); margin: 6px 0 0; max-width: 62ch; }
.hero { background: var(--panel); border: 1px solid var(--rule); border-radius: 6px; padding: 16px; display: grid; gap: 12px; }
.hero h2 { font: 600 1.3rem/1.2 var(--display); margin: 0; }
.hero header p { margin: 4px 0 0; color: var(--muted); font-size: .9rem; max-width: 70ch; }
.row { display: flex; flex-wrap: wrap; gap: 12px; align-items: flex-start; }
figure { margin: 0; display: grid; gap: 6px; min-width: 0; }
.print img { width: 150px; height: 256px; object-fit: cover; border-radius: 3px; }
.sprite { width: 256px; height: 256px; max-width: 100%; background: var(--stage);
  image-rendering: pixelated; border-radius: 3px; }
.run { width: 256px; max-width: 100%; }
figcaption { font-size: .82rem; color: var(--muted); display: grid; gap: 2px; }
figcaption b { color: var(--ink); font-weight: 600; }
@media (max-width: 440px) { .print img { width: 100px; height: 170px; } .run, .sprite { width: 100%; height: auto; } }
</style>
<main>
<div><h1>Battle moves</h1>
<p class="lede">Each hero's signature move from PixelLab, looping, beside the print it is drawn from. Moves start and end on the drawn sprite so they hand straight back to the idle.</p></div>
{{SECTIONS}}
</main>
"""

if __name__ == "__main__":
    main()
