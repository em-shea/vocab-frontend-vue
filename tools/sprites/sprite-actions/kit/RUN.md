# PixelLab run: opening sequence and walk test

For Claude Code on Emily's laptop, with the PixelLab MCP server connected.

## Before spending anything
1. Check the PixelLab balance and tell Emily how many generations are left.
2. **Emily approved this on 2026-12-22: about 24 generations for round 1, hard stop at 74 in total including redos.** If at least 74 are left, go ahead without asking again. If fewer are left, stop and ask her. Never buy credits or change the plan.
3. After each call, write the real charge from its receipt in `results/log.md`. If a call costs more than listed here, stop and ask.
4. List existing characters first. If Marshal Hong, the abbot, Lin Chong or Wu Yong already exist from earlier rounds, reuse them.

## Rules for every call
- Pass the character's list from `palettes.json` as `palette`.
- Input pictures are 64x64 (`inputs/*-64.png`). Ground is row 59 or 60, wherever the input sprite stands (first row 0).
- Daytime colors. No shadow, dust, smoke or background. Body stays centered; the scene moves it.
- Do not use animate mode `v3`: its price isn't stated in the docs. Use `pixminimax` (1 per 4- or 8-frame clip).
- Set `keep_first_frame` to false.
- Save raw frames, unedited, as `results/<job>/<try>/00.png, 01.png ...`

## Round 1 (about 24)

| Job | Tool | Input | Tries | Cost |
|---|---|---|---|---|
| hong-hurt | animate_character, pixminimax, 8 frames | marshal-hong-64 as custom start frame, east | 3 | 3 |
| abbot-hurt | same | the-abbot-64, east (mirrored afterwards) | 3 | 3 |
| hong-startled | pixminimax, 4 frames | marshal-hong-64, east | 2 | 2 |
| tiger | create_1_direction_object, size 96, sidescroller | - | 1 | 10 |
| lin-chong-side | create_character v3 from reference | lin-chong-64 | 1 | 1 |
| wu-yong-side | same | wu-yong-64 | 1 | 1 |
| lin-chong-walk | pixminimax, 8 frames, east | the side view just made | 2 | 2 |
| wu-yong-walk | same | the side view just made | 2 | 2 |

**Stop after each side view** and check it: same outfit, same weapon, same colors. A wrong side view makes a wrong walk.

### Wording
- **hurt:** "hit by a blast from the front, thrown backward off his feet through the air with arms and legs flung forward, lands flat on his back, ends lying still on the ground, head at the left, feet at the right." Hong: "hat stays on." Abbot: "white horsetail whisk stays in his hand."
- **startled:** "jolts back in fright, shoulders up, both hands raised in front of his chest, leaning away, holds that pose." Feet stay planted.
- **tiger:** "Chinese tiger crouched low, ready to spring, snarling with open jaws, facing left, side view. Slanted fierce eyes, white forehead and brow, golden coat, bold black stripes, long tail raised behind. No rock, no background." Body about 75 px wide.
- **walk:** "walking to the right at a steady pace, side view, clear steps: legs cross and each foot lifts." Lin Chong: "long spear held upright, does not change shape or length." Wu Yong: "long robe sways, shoes show below the hem at each step, feather fan held at his chest."

## Round 2, only where round 1 fails (never past 74 in total)
- **Lying pose wrong:** create_character_state "lying flat on his back on the ground, eyes closed" with `use_color_palette_from_reference` (10 each), then 2 more hurt tries with that picture as the end frame (2).
- **Startled wrong:** 2 more tries (2).
- **Tiger wrong:** 1 more (10).
- **Side view wrong:** 2 more tries per hero (1 each).
- **Walk shuffles:** 1 more pixminimax try (1), then one skeleton-v3 walk (2-4) per hero.

## Clean-up
`python3 finish.py results/hong-hurt/1 inputs/marshal-hong-48.png hong-hurt.png --ground last`
Abbot: add `--mirror`. Walks: `--ground each --size 48` (use 64 if it says the body is bigger than the canvas). Then Emily's pass in Aseprite.

Send the whole `results` folder back to the sprite chat.
