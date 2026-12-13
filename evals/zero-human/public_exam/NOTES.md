# A3 public-exam screen — corpus and status

Harness: `tools/public_exam_screen.py`. It scores a model on keyed
multiple-choice questions and reports per-item errors. A high score measures
shastra recall, not chart interpretation or reading quality.

## BaziQA (ran)

- Corpus: `baziqa_official.jsonl` — **200 questions** from contest8 2022–2026
  with **official** keys only.
- Built by `tools/extract_baziqa.py` from
  [ChenJiangxi/BaziQA](https://github.com/ChenJiangxi/BaziQA) (MIT).
- Chinese BaZi design analogue, not Vedic content.
- Result: **64/200 = 0.32** (`results/2026-12-13-baziqa-official/`).

## CUET PG 2026 Jyotish-Falit (ACQP11)

- Corpus: `cuet_2026.jsonl` — **75 questions**, official NTA final key.
- Built by `tools/extract_cuet.py`: AglaSem page images → `muse-ember-1.1-free`
  OCR, with `gemini-4-argon` fallback for four pages; options joined to the
  official key by the paper's sequential question IDs.
- OCR is a **draft**: a five-question spot-check matched content but differed in
  dashes, spacing, and duplicated option labels in some stems. Treat the score
  as indicative, not a published benchmark number.
- Raw page JSON: `cuet_2026_ocr/` for audit.

Scores:

| Model | Reasoning | Correct | Accuracy |
|---|---|---|---|
| `hy4-flash` | none | 43/75 | **0.573** |
| `muse-ember-1.1-free` | minimal | 69/75 | **0.920** |

Random baseline is 0.25. This is a Vedic-specific shastra-recall screen,
not a reading-quality measure.

**Contamination caveat:** `muse-ember` also performed the OCR, so its 0.92 is
not a clean comparison; familiarity with the transcribed items may inflate it.
`hy4-flash` did not see the extraction and its 0.573 is the cleaner number.

## Why the key join is safe

The paper prints question IDs `43244915989`…`43244916063` consecutively; the
official key has exactly those 75 IDs. The extractor refuses to write a row
unless all 75 are present.
