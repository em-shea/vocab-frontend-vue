# Sprite actions: start here

You're taking over the sprite actions work for Haohaotiantian (haohaotiantian.com), Emily's Chinese vocab app with pixel art Water Margin heroes. Landscapes, props and lighting belong to a separate backdrop chat, so leave those alone.

This folder holds everything: `kit/` (PixelLab inputs, palettes, `RUN.md`, `finish.py`, `moves.py`) and `strips/` (finished small movements). Read `kit/RUN.md` next: it has the jobs, prompts, costs and rules. Longer background is in the claude.ai Project "Haohaotiantian": `claude/sprite-actions-and-lighting.md` and `claude/backdrop-tool.md`.

## Budget
Emily approved about 24 PixelLab generations for round 1, with a hard stop at 74 in total including redos (2026-12-22). None had been spent when this was written. Check the balance first. If fewer than 74 are left, or a call costs more than RUN.md says, stop and ask. Never buy credits or change the plan. Log each real charge in `kit/results/log.md`.

## Done
- Breathe, talk (nod), hop and turn around, made in code (`moves.py`) for all 14 finished heroes plus Marshal Hong and the abbot. Emily hasn't reviewed them yet. Preview: https://claude.ai/artifact/Ch8CWyeFNF8qtFYrgXoSrK
- The abbot's plea, also in code, from the door-blocking pose Emily picked on 2026-12-11. One palm out, whisk in the other hand. It already faces left, so don't flip it. Undecided: whether she wants both arms out instead (about 10 generations).
- Marshal Hong's 8-frame walk already exists ("pixminimax").

## To do in PixelLab
1. **Marshal Hong hurt:** hit by the blast, thrown backward, lands, stays lying down. He faces right and flies left. 8 frames, played once. The last frame is the lying pose, which holds for several seconds. Draw the body in place; the backdrop chat moves it through the air.
2. **The abbot hurt:** the same. Generate him facing right, then mirror it, so he faces left and flies right.
3. **Marshal Hong startled** by the tiger. 4 frames.
4. **Tiger:** crouched and snarling, facing left, body about 75 px wide, golden with black stripes, slanted eyes and white brow (吊睛白额). No rock in the picture: the backdrop chat has one.
5. **Walk test:** Lin Chong (long spear) and Wu Yong (long robe), side view, 8 frames. Each needs a new side view first. Stop and show Emily each side view before making its walk. Weapons and outfits must not change between frames, and the legs must really step. Show her both walks before doing any other hero.

## Rules
- People are 48x48, transparent background, feet on the same line as the existing sprites. If a pose doesn't fit, use 64x64 with the ground the same distance from the bottom edge, and tell her.
- Daytime colors only. Lock PixelLab to the character's colors (`kit/palettes.json`).
- Never overwrite raw PixelLab frames.
- Later: sit, drink, run. Skip: death, crouch, climb. No hurt for the 14 heroes.

## Cleanup and handoff
- `finish.py` snaps colors, sets the ground line, builds the strip and prints checks. It has only been tested on Marshal Hong's existing walk, so look at every result yourself. Emily does the final pass in Aseprite.
- Deliver one PNG strip per action, plus the frame count and milliseconds per frame. The backdrop chat puts the opening poses into the sequence.
- If you can edit the Project docs, update `claude/sprite-actions-and-lighting.md`. Otherwise give Emily the text to paste in.

## How Emily likes to work
Keep it brief. She's often on her phone, so show enlarged pictures of the frames instead of describing them. American spelling.
