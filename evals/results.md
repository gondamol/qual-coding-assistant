# Evaluation results

Generated 20261205T191450Z by `evals/run_evals.py`, split **eval**: 130 participant segments from synthetic transcripts, 171 gold codes, prompt v1, batch size 8, effort `low`.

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
| claude-opus-5-5 | 0.93 | 0.88 | 0.99 | 0.92 | 16/17 | 1 of 193 | $0.275 | 82 s |
| claude-haiku-5-5 | 0.92 | 0.89 | 0.96 | 0.91 | 15/17 | 1 of 186 | $0.014 | 99 s |

## By language (micro F1)

| Coder | English | Kiswahili | Mixed / Sheng |
|---|---|---|---|
| Keyword baseline (no model) | 0.45 | 0.44 | 0.45 |
| claude-opus-5-5 | 0.93 | 0.93 | 0.94 |
| claude-haiku-5-5 | 0.95 | 0.90 | 0.91 |

## Direct vs indirect speech (micro F1, coded segments only)

Indirect turns were written without the codebook's keywords, the way people often hint at a problem. A keyword coder cannot see these; a model has to read the meaning.

| Coder | Direct | Indirect |
|---|---|---|
| Keyword baseline (no model) | 0.77 | 0.14 |
| claude-opus-5-5 | 0.93 | 0.93 |
| claude-haiku-5-5 | 0.94 | 0.92 |

## Per code (F1 / kappa)

| Code | Gold count | Keyword baseline (no model) | claude-opus-5-5 | claude-haiku-5-5 |
|---|---|---|---|---|
| stigma | 15 | 0.12 / 0.11 | 0.94 / 0.93 | 1.00 / 1.00 |
| health_worker | 17 | 0.33 / 0.28 | 0.97 / 0.97 | 0.97 / 0.97 |
| transport | 21 | 0.63 / 0.57 | 1.00 / 1.00 | 0.98 / 0.97 |
| childcare | 16 | 0.12 / 0.10 | 1.00 / 1.00 | 0.97 / 0.96 |
| school | 20 | 0.52 / 0.46 | 0.86 / 0.84 | 0.85 / 0.82 |
| money | 17 | 0.50 / 0.44 | 0.94 / 0.93 | 0.94 / 0.93 |
| family_support | 15 | 0.53 / 0.45 | 0.94 / 0.93 | 0.93 / 0.92 |
| mental_health | 14 | 0.60 / 0.57 | 0.76 / 0.72 | 0.72 / 0.67 |
| service_info | 22 | 0.24 / 0.21 | 0.98 / 0.97 | 0.96 / 0.95 |
| peer_mentor | 14 | 0.54 / 0.49 | 0.93 / 0.92 | 0.93 / 0.92 |
