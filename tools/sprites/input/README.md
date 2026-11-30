# Sprite pipeline inputs (kept local, not committed)

Everything in this folder except this README is ignored by git. To rebuild it:

- `<hero>.png` (guan-sheng, hu-sanniang, li-kui, lu-zhishen, wu-song): the hero's
  Kuniyoshi woodblock print, copied from `v2/design/samples/suikoden/` (also local;
  see its README for the scraper in `tools/suikoden/`). Public domain.
- `poster.png`: the pixel-art poster the style references are cropped from
  (`crop_refs.py` writes `output/refs/`).
- `fonts/fusion-pixel/fusion-pixel-12px-monospaced-zh_hans.ttf`: Fusion Pixel Font
  by TakWolf, release 2026.10.25, SIL Open Font License, from
  https://github.com/TakWolf/fusion-pixel-font/releases (the 12px monospaced ttf
  zip; keep `OFL.txt` with it). `seal_doors.py` draws the hall's name with it.
- `clouds/`: cloud reference images from an abandoned reveal idea; not used.

`tools/sprites/output/` (also ignored) holds every generated and paid result,
logged in `output/spend.jsonl` and `output/jobs.jsonl`; keep a backup of it.
