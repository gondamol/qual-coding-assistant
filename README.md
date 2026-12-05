# Qualitative coding assistant

[![CI](https://github.com/gondamol/qual-coding-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/gondamol/qual-coding-assistant/actions/workflows/ci.yml)

Codes focus group (FGD) and key informant interview (KII) transcripts in **English, Kiswahili and Sheng** against a codebook, the way a MEAL or research team codes in NVivo, but in minutes:

1. **Scrub first.** Names, villages, schools, clinics and phone numbers are replaced with `[NAME]`, `[PLACE]` and `[PHONE]` in code, before any text goes to a model.
2. **Code with quotes.** Claude applies the codebook to each participant turn. Every code must come with the participant's own words, and a check in code drops any code whose quote is not found word for word in the turn.
3. **Summarise from evidence.** A theme table (codes by group) with verified quotes, as a starting point for the analyst. No model writes the interpretation.

**[Case study](https://gondamol.github.io/projects/ai-applications/qual-coding-assistant/)** · [Evaluation results](evals/results.md) · [Scrubber results](evals/pii_results.md) · [Example theme summary](evals/sample_output/themes.md)

> **All transcripts are synthetic**, written by a model to a fixed design (below). All people, places and stories are invented.

## The problem

Qualitative data is where programme teams hear why things happen: why girls miss clinic visits, why referrals stall. But coding 20 transcripts by hand takes a trained person one to three weeks, so the analysis often comes too late for the decision. Transcripts in Kenya mix English, Kiswahili and Sheng in the same sentence. They are full of names and places, and they cannot be pasted into a chatbot.

## Evaluation

**The test set.** 156 participant turns from 12 synthetic transcripts: 6 FGDs with young mothers and 6 KIIs with a nurse, a community health promoter, mentors, a teacher and a parent. They are split into 26 development turns and **130 reported turns**. For each turn, the design fixed in code which codes it must express (0 to 3, from a 10-code codebook), its language and whether to plant an identifying detail. Claude Sonnet 5.5 wrote each turn to that plan, and the plan is the gold standard.

To avoid a test that only rewards keyword matching, **half the coded turns are "indirect"**. The writer was told to convey the issue without any of the codebook's keywords, the way people hint at a problem ("my mother has her own work and the little one cannot stay alone" for childcare). The coders tested, Claude Opus 5.5 and Claude Haiku 5.5, are different models from the writer.

| Coder | Micro F1 | Mean kappa | Direct speech | Indirect speech | Cost for 130 turns |
|---|---|---|---|---|---|
| Keyword baseline (no model) | 0.45 | 0.37 | 0.77 | **0.14** | $0 |
| Claude Opus 5.5 | **0.93** | 0.92 | 0.93 | 0.93 | $0.28 |
| Claude Haiku 5.5 | 0.92 | 0.91 | 0.94 | 0.92 | **$0.014** |

By language, both models score between 0.90 and 0.95 on English, Kiswahili and mixed/Sheng turns. Only 1 code in about 190 per model was dropped by the quote check. Per-code results are in [evals/results.md](evals/results.md).

**What I take from it:**
- On this data, **Haiku is close to Opus at one twentieth of the cost** (about $0.0015 per 10-turn transcript), so the app uses Haiku by default.
- Keywords catch plain statements but almost nothing said indirectly, which is a large share of real speech.
- **The weakest code is "emotional wellbeing"** (F1 0.76 for Opus). All 9 disagreements are the model *adding* it, with quotes such as "nahisi si peke yangu" ("I feel I'm not alone"). Under the codebook these are arguably right: the writer expressed feelings it was not asked to. **So the gold standard itself is imperfect.** That is the main limit of a synthetic test, and the reason for the human check below.

### The scrubber (identifying details)

| Test | Removed | Notes |
|---|---|---|
| Planted in the 130 reported turns | 21 of 21 | after v2 rules (see below) |
| Held-out set 1 (60 new sentences) | 60 of 60 | **used to develop v3**: development data, not a fair test |
| **Held-out set 2 (60 new sentences, rules frozen)** | **58 of 60** | 28 of 30 names; all phones, schools, clinics, villages; no ordinary words masked |

How it got there, in order:
1. The first version (name list, cues such as "naitwa", "nurse", and institution patterns) removed **16 of 21** planted details in the reported turns.
2. I added rules for self-introductions and places after prepositions. Because that change was made after seeing those misses, I tested on new sentences: **only 31 of 60** were removed. Unseen names without a cue ("Anyona alisema...") slipped through.
3. Version 3 masks capitalised words that are not ordinary words. An ordinary word is one on a short common-word list, or one that people also write in lowercase in the same transcripts. At the start of a sentence, a word is masked only when the next words mark it as a person ("X alisema", "X ni rafiki yangu", "X told me").
4. Held-out set 2 was written after v3 was frozen: **58 of 60**. The two misses: "Atambo organised a meeting..." and "Chepkemoi na mimi tuko group moja...".

Rule-based scrubbing will always miss some names. That is why the policy in the app is: synthetic or published text only in the public demo, and for real data, run it locally with the session's attendance list (the scrubber uses it) and a person checks the scrubbed text before coding.

### Human check (open)

`evals/human_coding_sheet.csv` holds 40 reported turns, blind: the question and the scrubbed text only. A person codes them and `uv run python scripts/human_sheet.py score` compares that person with the gold standard and with both models. This turns the test into a real comparison with a human coder, and shows how noisy the synthetic gold is. **Not yet done.**

## How it works

```
transcript.txt ──► parse (MOD / P1 / KII turns, moderator question kept as context)
              ──► scrub (attendance list, name list, cues, institutions, capitalised-word rule)
              ──► batches of 8 turns from one transcript
              ──► Claude (codebook in a cached system prompt; JSON schema with the code ids as an enum)
              ──► quote check in code (each quote ≥ 3 words, found in its turn ignoring case and punctuation)
              ──► codings.csv · themes.md (counts by group + verified quotes) · dropped.csv
```

| Risk | Guardrail |
|---|---|
| Personal data reaching a model | Scrubbing in code before any call; attendance-list names always masked; measured on held-out text |
| Invented or translated "quotes" | Every quote must be found in its turn; failing codes are dropped and listed for review |
| Codes outside the codebook | The JSON schema restricts code ids to the codebook; the check rejects anything else |
| Model writing the findings | The theme summary is counts and verified quotes only; interpretation stays with the analyst |
| Instructions hidden in transcripts | The prompt treats transcript text as data; the model can only return codes and quotes |
| Cost | Run budget checked before each call; the public app has a daily cap and falls back to the keyword baseline |

## Run it

```bash
git clone https://github.com/gondamol/qual-coding-assistant.git && cd qual-coding-assistant
uv sync --extra app
uv run streamlit run app/streamlit_app.py           # keyword baseline, offline
uv run pytest                                       # 18 tests, offline

# with Claude (`ant auth login` or ANTHROPIC_API_KEY; MOCK_LLM=0)
MOCK_LLM=0 CODER_MODEL=claude-haiku-5-5 uv run python scripts/code_study.py data/transcripts out/
MOCK_LLM=0 uv run python evals/run_evals.py         # Opus + Haiku on 130 turns, about $0.30
uv run python evals/pii_holdout.py pii_holdout2.jsonl
```

To use your own study, edit `codebook.yaml` (definitions, "use when", "not when", keywords for the baseline) and put transcripts in a folder as plain text with `MOD:` and `P1:` lines and an optional `# attendance:` line.

## Limitations

- **Synthetic transcripts** are cleaner than real speech: no cross-talk, no transcription errors, one idea per turn. The gold standard is the writer's plan, and the writer sometimes expressed more than it was asked to.
- **Kiswahili and Sheng were written by a model** and have not been reviewed by a native speaker.
- **Scrubbing is rule-based**: 58 of 60 on fresh text means some names will get through on real data. A person should check scrubbed text before it leaves the organisation.
- Coding is per turn. Themes that build across a conversation need an analyst.

## Layout

```
codebook.yaml                    the codebook (10 codes)
src/qual_coder/                  transcripts + scrubber, coder + quote check, metrics, theme summary
scripts/generate_transcripts.py  the synthetic study and its gold standard (seed 2026)
scripts/generate_pii_holdout.py  held-out scrubber test sets
scripts/code_study.py            code a folder of transcripts
scripts/human_sheet.py           blind human coding sheet and its scoring
evals/                           evaluation runner and results
app/streamlit_app.py             the app
```

MIT licence. Built by [Nichodemus Amollo](https://gondamol.github.io).
