# Evaluation results

Generated 20261205T194037Z by `evals/run_evals.py`, split **eval**: 130 participant segments from synthetic transcripts, 171 gold codes, prompt v1, batch size 8, effort `low`.

## Identifying details (scrubber, before any model call)

21 of 21 planted details removed.

| Kind | Planted | Still in text |
|---|---|---|
| facility | 1 | 0 |
| name | 14 | 0 |
| phone | 2 | 0 |
| school | 2 | 0 |
| village | 2 | 0 |

## Agreement with the gold standard

| Coder | Micro F1 | Precision | Recall | Mean kappa | No-code segments left uncoded | Quotes failing the check | Cost | Time |
|---|---|---|---|---|---|---|---|---|
| Keyword baseline (no model) | 0.45 | 0.65 | 0.34 | 0.37 | 16/17 | 0 of 89 | $0.000 | 0 s |

## By language (micro F1)

| Coder | English | Kiswahili | Mixed / Sheng |
|---|---|---|---|
| Keyword baseline (no model) | 0.45 | 0.44 | 0.45 |

## Direct vs indirect speech (micro F1, coded segments only)

Indirect turns were written without the codebook's keywords, the way people often hint at a problem. A keyword coder cannot see these; a model has to read the meaning.

| Coder | Direct | Indirect |
|---|---|---|
| Keyword baseline (no model) | 0.77 | 0.14 |

## Per code (F1 / kappa)

| Code | Gold count | Keyword baseline (no model) |
|---|---|---|
| stigma | 15 | 0.12 / 0.11 |
| health_worker | 17 | 0.33 / 0.28 |
| transport | 21 | 0.63 / 0.57 |
| childcare | 16 | 0.12 / 0.10 |
| school | 20 | 0.52 / 0.46 |
| money | 17 | 0.50 / 0.44 |
| family_support | 15 | 0.53 / 0.45 |
| mental_health | 14 | 0.60 / 0.57 |
| service_info | 22 | 0.24 / 0.21 |
| peer_mentor | 14 | 0.54 / 0.49 |
