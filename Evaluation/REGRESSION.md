# Regression: baseline vs prompt_v2

| Metric | Baseline | Candidate | Change |
|---|---|---|---|
| id_based_context_precision | 0.578 | 0.578 | +0.000 |
| id_based_context_recall | 0.656 | 0.656 | +0.000 |
| faithfulness | 0.885 | 0.755 | -0.130 ⚠️ |
| answer_relevancy | 0.846 | 0.863 | +0.017 |
| correct refusal decisions | 17/18 | 15/18 | -2 |
| avg answer length (chars) | 295 | 1010 | |

## Questions that got worse (faithfulness drop > 0.2, or refusal changed)

- q01 (fact): faithfulness 1.00 -> 0.50
- q03 (fact): faithfulness 1.00 -> 0.50
- q04 (fact): faithfulness 1.00 -> 0.22
- q06 (fact): faithfulness 0.50 -> 0.20
- q09 (multi_page): faithfulness 1.00 -> 0.50
- q11 (multi_page): refused True -> False
- q12 (multi_page): faithfulness 1.00 -> 0.79
- q16 (unanswerable): refused True -> False
- q17 (unanswerable): refused True -> False
- q18 (unanswerable): refused True -> False
