# Evaluation results

Generated 20261205T185525Z by `evals/run_evals.py`, split **dev**: 26 participant segments from synthetic transcripts, 35 gold codes, prompt v1, batch size 8, effort `low`.

## Identifying details (scrubber, before any model call)

2 of 3 planted details removed.

| Kind | Planted | Still in text |
|---|---|---|
| facility | 1 | 0 |
| name | 1 | 1 |
| phone | 1 | 0 |

Missed: `Nyaboke` (KII-01-01)

## Agreement with the gold standard

| Coder | Micro F1 | Precision | Recall | Mean kappa | No-code segments left uncoded | Quotes failing the check | Cost | Time |
|---|---|---|---|---|---|---|---|---|
| Keyword baseline (no model) | 0.75 | 0.78 | 0.71 | 0.60 | 2/3 | 0 of 32 | $0.000 | 0 s |

## By language (micro F1)

| Coder | English | Kiswahili | Mixed / Sheng |
|---|---|---|---|
| Keyword baseline (no model) | 0.86 | 0.00 | 0.71 |

## Per code (F1 / kappa)

| Code | Gold count | Keyword baseline (no model) |
|---|---|---|
| stigma | 1 | 0.00 / 0.00 |
| health_worker | 6 | 0.91 / 0.88 |
| transport | 0 | – / 1.00 |
| childcare | 4 | 0.67 / 0.63 |
| school | 2 | 0.67 / 0.63 |
| money | 3 | 0.86 / 0.84 |
| family_support | 6 | 0.86 / 0.81 |
| mental_health | 3 | 0.40 / 0.34 |
| service_info | 5 | 0.57 / 0.52 |
| peer_mentor | 5 | 0.80 / 0.75 |
