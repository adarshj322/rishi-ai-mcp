# CUET 2026 OCR verification — 2026-12-13

Independent pass: `gemini-4-argon` over all 31 saved page images, compared to the
`muse-ember` corpus in `cuet_2026.jsonl`.

## Raw match

| Check | Exact match |
|---|---|
| Question stems | 40/75 |
| Option arrays | 61/75 |

Raw exact match understates fidelity: the two OCR passes use different but valid
Devanagari spellings (`:` vs `ः`, `क्रान्ति` vs `क्रांति`), line breaks, and
matching-list layouts.

## Normalised match

After collapsing whitespace and punctuation, dropping visarga/anusvara and
leading `(1)` labels, and accepting a 0.85 similarity:

| Check | Normalised match |
|---|---|
| Question stems | 65/75 | 
| Option arrays | 72/75 |

## Option-order audit

No option reordering was found.

- **Q5** — only difference is `षट्` vs `षड्`, both “six”.
- **Q36/Q37** — the full-page pass returned `1–4` instead of the text; a
  targeted re-read returned the four standard assertion–reason options,
  matching the corpus exactly.
- **Q44/Q45/Q66/Q67** — differences are leading `(1)` labels, not order.
- Everything else is orthography, not permutation.

The official key maps to the printed option order, so this audit is the one that
matters for score validity.

## Remaining stem differences

- Q64, Q65, Q74, Q75 and similar are matching-list questions. The corpus keeps
  both lists inline; the second pass put list II in parentheses. Same content,
  different layout.
- The rest are anusvara/visarga spellings and dashes.

## Conclusion

The corpus is **safe for indicative scoring**: option order and key mapping are
sound. The text remains orthographically noisy, so CUET scores should still be
reported as indicative, not as a published-benchmark number.
