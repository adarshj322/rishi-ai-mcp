# A3 public-exam run — BaziQA official (2026-12-13)

**Model:** `hy4-flash` (`opencode-go`, reasoning `none`). **Corpus:** 200
official-key BaziQA contest8 questions (2022–2026).

| Metric | Value |
|---|---|
| Correct | **64/200** |
| Accuracy | **0.32** |
| Random baseline | 0.25 |
| Human champions | 0.43–0.78 |

Output tokens: 400 (reasoning off; 2 per answer).

## What this is and is not

- It is a **Chinese BaZi** competence screen with no chart context: questions
  are asked bare, without the birth chart the contest provides. The paper’s
  protocol gives the model the formatted chart first; this run did not.
- It therefore measures bare recall/guessing on BaZi items. It licenses **no**
  Vedic claim and no chart-reading claim.
- The earlier 0/200 was a harness artifact: reasoning models spent the whole
  token cap before answering. The screen now defaults to reasoning `none`.

## Boundary

This is a design-analogue result for the harness, not a Vedic competence
measurement. CUET Jyotish-Falit remains unextracted (Sanskrit image stems).
