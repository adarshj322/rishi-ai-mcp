# Public exam screen (A3) — status

Harness: `tools/public_exam_screen.py`. It scores a model on keyed
multiple-choice questions and reports per-item errors.

Status 2026-12-13: **not run — no keyed corpus in the repo.** The harness needs a
JSONL with `id`, `question`, `options` (A–D) and `answer`, populated from
BaziQA or CUET-PG. Those sources are not vendored because:

- BaziQA is a Chinese BaZi competition set (design analogue, not Vedic content).
- CUET-PG Jyotish keys are official but Sanskrit-medium; transcription errors
  silently corrupt the score, so they must be extracted carefully.

To run:

```bash
python tools/public_exam_screen.py --questions <your-keyed.jsonl>
```

A high score measures shastra recall, not chart interpretation or reading quality.
