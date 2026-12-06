# A4 stability re-check — 2026-12-01

8 A4-split items from the 2026-11-21 run; 5 trials per judge; same three
judges. Charts reconstructed at the run query date (2026-11-21).

| condition | mean pairwise | min pairwise | mean clauses | A4 passes | judge errors |
|---|---|---|---|---|---|
| max/xhigh (baseline, 3 trials) | 0.60 | 0.44 | 0.87 | 0/8 | 0 |
| default (5 trials) | 0.62 | 0.47 | 0.87 | 2/8 | 0 |
| minimal (5 trials) | 0.74 | 0.52 | 0.92 | 2/8 | 0 |

## Within-model agreement

| model | max/xhigh | default | minimal |
|---|---|---|---|
| deepseek-v4.1-flash | 0.75 | 0.75 | 0.78 |
| muse-spark-1.3-contributor | 0.92 | 0.75 | 0.80 |
| beam-contributor | n/a | 0.65 | 0.80 |

Pass = pairwise agreement >= 0.80 with zero judge errors.
The baseline is the same eight items from the original 3-trial max/xhigh run,
which used beam-free. That model was deprecated on 2026-12-06, so this
re-check uses its documented replacement, beam-contributor; its baseline
within-model cell is n/a because the two models are not interchangeable.
## Conclusion

Lowering reasoning effort helps but does not rescue A4: mean pairwise agreement
moves 0.60 → 0.62 → 0.74 from max/xhigh to default to minimal, and passes stay at
0/8 → 2/8 → 2/8. Every within-model cell is at or below ~0.80 even at minimal.

Decision rule applied: **A4 stays a diagnostic.** Do not tune it further; keep it
opt-in (`--judge-models`) and never treat its agreement as validity. The next
coverage step is dasha claims in the structured block.

Caveats: 8 items only; beam-free was replaced by beam-contributor mid-project;
pairwise agreement mixes within-model instability with genuine cross-family
disagreement, so a low number is not by itself evidence of a broken judge.
