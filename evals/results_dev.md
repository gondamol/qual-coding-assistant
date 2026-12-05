# Evaluation results

Generated 20261205T190642Z by `evals/run_evals.py`, split **dev**: 26 participant segments from synthetic transcripts, 36 gold codes, prompt v1, batch size 8, effort `low`.

## Identifying details (scrubber, before any model call)

3 of 6 planted details removed.

| Kind | Planted | Still in text |
|---|---|---|
| name | 2 | 1 |
| phone | 1 | 0 |
| school | 1 | 0 |
| village | 2 | 2 |

Missed: `Kamagambo` (FGD-01-13), `Kamagambo` (KII-01-01), `Achola` (KII-01-09)

## Agreement with the gold standard

| Coder | Micro F1 | Precision | Recall | Mean kappa | No-code segments left uncoded | Quotes failing the check | Cost | Time |
|---|---|---|---|---|---|---|---|---|
| Keyword baseline (no model) | 0.46 | 0.65 | 0.36 | 0.30 | 3/3 | 0 of 20 | $0.000 | 0 s |
| claude-opus-5-5 | 0.97 | 0.95 | 1.00 | 0.95 | 3/3 | 0 of 38 | $0.060 | 16 s |
| claude-haiku-5-5 | 0.97 | 0.95 | 1.00 | 0.98 | 3/3 | 0 of 38 | $0.003 | 20 s |

## By language (micro F1)

| Coder | English | Kiswahili | Mixed / Sheng |
|---|---|---|---|
| Keyword baseline (no model) | 0.57 | 0.00 | 0.44 |
| claude-opus-5-5 | 1.00 | 1.00 | 0.95 |
| claude-haiku-5-5 | 1.00 | 1.00 | 0.95 |

## Direct vs indirect speech (micro F1, coded segments only)

Indirect turns were written without the codebook's keywords, the way people often hint at a problem. A keyword coder cannot see these; a model has to read the meaning.

| Coder | Direct | Indirect |
|---|---|---|
| Keyword baseline (no model) | 0.63 | 0.00 |
| claude-opus-5-5 | 1.00 | 0.92 |
| claude-haiku-5-5 | 0.98 | 0.96 |

## Per code (F1 / kappa)

| Code | Gold count | Keyword baseline (no model) | claude-opus-5-5 | claude-haiku-5-5 |
|---|---|---|---|---|
| stigma | 3 | 0.00 / 0.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| health_worker | 5 | 0.57 / 0.52 | 1.00 / 1.00 | 1.00 / 1.00 |
| transport | 1 | 0.00 / 0.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| childcare | 4 | 0.00 / 0.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| school | 6 | 0.92 / 0.90 | 0.92 / 0.90 | 0.92 / 0.90 |
| money | 5 | 0.33 / 0.29 | 1.00 / 1.00 | 1.00 / 1.00 |
| family_support | 1 | 0.00 / -0.07 | 0.67 / 0.65 | 1.00 / 1.00 |
| mental_health | 4 | 0.40 / 0.36 | 1.00 / 1.00 | 1.00 / 1.00 |
| service_info | 4 | 0.40 / 0.36 | 1.00 / 1.00 | 0.89 / 0.87 |
| peer_mentor | 3 | 0.67 / 0.62 | 1.00 / 1.00 | 1.00 / 1.00 |
