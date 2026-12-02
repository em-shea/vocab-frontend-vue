# Notes for Claude

## Hero woodblock prints (Kuniyoshi's Suikoden)

- **Chosen print per hero:** `tools/suikoden/choices.json`, keyed by pinyin hero
  slug (Hu Sanniang is `hu-san`). A hero not listed has only one print, and that
  print is the choice. Change choices with `python3 tools/suikoden/pick.py`, which
  saves there.
- **All the print images** (102 images, 87 heroes) are in
  `v2/design/samples/suikoden/`, which is gitignored and exists only on Em's Mac.
  Read its `README.md`. If the folder is missing, rebuild it with
  `tools/suikoden/scrape.py` and `build.py`.
- Prints already used in the app are in `v2/src/assets/prints/heroes/`.
  Sprite-ready copies are in `tools/sprites/input/`.
