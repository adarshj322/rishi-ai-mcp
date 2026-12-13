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
- OCR is **verified for option order**: an independent `gemini-4-argon` pass
  found no reordering; Q36/Q37 matched on targeted re-read. Text remains
  orthographically noisy (spelling, dashes, matching-list layout), so scores are
  indicative, not a published benchmark number. See `VERIFICATION.md`.
- Raw page JSON: `cuet_2026_ocr/` for audit.

Scores:

| Model | Reasoning | Correct | Accuracy |
|---|---|---|---|
| `hy4-flash` | none | 43/75 | **0.573** |
| `deepseek-v4.1-flash` | none | 49/75 | **0.653** |
| `deepseek-v4.1-flash` | minimal | 66/75 | **0.880** |
| `muse-ember-1.1-free` | minimal | 69/75 | **0.920** |

Random baseline is 0.25. This is a Vedic-specific shastra-recall screen,
not a reading-quality measure.

**Contamination caveat:** `muse-ember` also performed the OCR, so its 0.92 is
not a clean comparison; familiarity with the transcribed items may inflate it.
`hy4-flash` and `deepseek` did not see the extraction. The clean best is
`deepseek-v4.1-flash` at minimal effort: **0.880**.

**Effort matters:** `deepseek` rises 0.653 → 0.880 when reasoning is enabled;
512 tokens is not enough for its hidden reasoning, so the minimal run used 4096.

## Why the key join is safe

The paper prints question IDs `43244915989`…`43244916063` consecutively; the
official key has exactly those 75 IDs. The extractor refuses to write a row
unless all 75 are present.
