# Example sentences

Three example sentences for each of the 5,003 HSK words, shown under "Example sentences" (tap to open) on the sentences page, profile word cards and review page, and one per word in the daily email. They replace the YellowBridge and Baidu Translate links (Emily, 2026-11-28).

- `examples.jsonl` is the source of truth: word, pinyin, HSK level, three `{zh, pinyin, en}`.
- `build.py` writes `src/data/examples/examples-{simplified,traditional}-NN.json` (16 shards per set, keyed `characters|pinyin`; traditional converted with OpenCC `s2t`) and, with `--backend=PATH`, the email's copy in the backend repo (`src/layer/python/data/example_sentences.json`).

## How they were made (2026-11-28)

1. **Writing:** Claude Haiku, 21 batches of 250 words (batch files not kept; `build.py --merge` rebuilt `examples.jsonl` from them), following `brief.md`: headword in every sentence, level-appropriate vocabulary, length by level (12 / 18 / 26 characters), varied everyday sentences, pinyin and English.
2. **Automatic checks** (`check.py`): exactly three per word; headword present; length; ends in 。！？; no Latin letters in the Chinese; characters outside the word's HSK level (and below) limited per sentence; pinyin matches the characters (pypinyin, tones ignored); no repeats within a word. Every batch passed with 0 problems.
3. **Sample review:** Claude Sonnet read 120 random words (360 sentences, `review-sample.jsonl`) as an editor. It flagged 14 (3.9%): mostly unnatural collocations on abstract HSK 5–6 words, three wrong senses, one mistranslation; no pinyin errors. All 14 were replaced with its fixes (`review-findings.jsonl`).
4. English converted to American spelling where mechanical (color, favorite, mom, on vacation…).
5. **Full review (2026-11-29):** Claude Sonnet read the other 4,883 words (14,649 sentences) in 21 batches against an editor's brief: flag only what a native editor would change. It flagged 671 (4.6%): mostly unnatural collocations, then wrong senses (often the headword only inside a longer word), pinyin (word joining, wrong readings such as 只 zhī), mistranslations and a few content issues. Every fix passed the same checks as `check.py`; all were applied (`review-full-findings.jsonl`). Political and military words (党, 主权, 镇压, 侵略…) keep neutral, textbook sentences.

6. **Second full review (2026-12-25):** Emily found "If the puppy does something wrong, don't hit it" under 揍, so Claude Sonnet reread all 15,009 sentences in 20 batches looking first for strange meanings (cruel, bleak, illogical, empty), then collocation, sense, translation and near-duplicates. A separate Sonnet pass checked every replacement. With British spellings and a few pinyin slips, 1,101 sentences changed, 762 of them with new Chinese (`review-2-findings.jsonl`, old and new side by side). `…分之…` now has real fractions, so `check.py` ignores the dots in a pattern headword. Fixes avoid drinking, smoking, politics, religion and famous people unless the word needs them.

The second review also turned up 42 entries that were wrong or missed the main meaning (井 "warn", 粉色 "white; erotic", 熨 as yù). Corrected 2026-12-26 the same way (`scripts/word-fixes.json`). 对 and 等 are each listed twice with the same reading, and both entries share one set of sentences, so that set now covers both senses.

The first full review also found four wrong dictionary entries: 尽量 (HSK 5) as jìn liàng "to the full", 扛 as gāng, 馋 glossed "slander" (that is 谗), 兴隆 as the county. Corrected 2026-11-29 in `scripts/word-fixes.json`, applied to `examples.jsonl` and `cn-definitions/definitions.jsonl`; both builds also list these words under their old pinyin, so words already sent with the old entry still find their sentences and Chinese definition. The word records themselves are fixed by `scripts/fix_word_entries.py` in the backend repo.

Fix any sentence by editing `examples.jsonl` and running:

```
pip install opencc-python-reimplemented pypinyin
python3 scripts/examples/check.py scripts/examples/examples.jsonl
python3 scripts/examples/build.py --backend=../../vocab
node scripts/build-cjk-tiers.mjs   # new characters need a font subset
```

