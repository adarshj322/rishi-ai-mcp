# A3 public-exam screen — corpus and status

Harness: `tools/public_exam_screen.py`. It scores a model on keyed
multiple-choice questions and reports per-item errors. A high score measures
shastra recall, not chart interpretation or reading quality.

## BaziQA (ran)

- Corpus: `evals/zero-human/public_exam/baziqa_official.jsonl` — **200 questions**
  from contest8 2022–2026 with **official** answer keys only.
- Built by `tools/extract_baziqa.py` from
  [ChenJiangxi/BaziQA](https://github.com/ChenJiangxi/BaziQA) (MIT).
  Secondary-source years (2014, 2017, 2019–2021) are excluded so a repost key
  cannot silently corrupt the score.
- This is a **Chinese BaZi design analogue** (some cases are Zi Wei/Qi Men),
  not Vedic content. It tests the harness and gives a no-chart competence
  number; it licenses no Vedic claim.
- Run: `evals/zero-human/results/2026-12-13-baziqa-official/`.

## CUET Jyotish-Falit (not extracted)

- Papers 2022–2026 and final answer keys are public NTA PDFs
  (subject ACQP11, Sanskrit medium, 75 questions per paper).
- The 2026 key downloads cleanly (75 QIDs → correct option numbers).
- The paper text layer contains only option IDs: the Sanskrit/Devanagari
  stems are rendered as images. Faithful extraction needs OCR plus ID→option
  mapping, with spot-checks against the official PDFs. That work is left
  undone deliberately rather than shipping a guessed corpus.

To run:

```bash
python tools/public_exam_screen.py --questions <your-keyed.jsonl>
```
