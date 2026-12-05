"""Evaluate coders against the gold standard, and the scrubber against the planted details.

    uv run python evals/run_evals.py                          # keyword baseline only, free
    MOCK_LLM=0 uv run python evals/run_evals.py               # + Opus 5.5 and Haiku 5.5 (~$0.70)
    MOCK_LLM=0 uv run python evals/run_evals.py --split dev   # dev split, for trying changes

Writes evals/results.md (or results_dev.md) and the raw codings to evals/runs/.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime

from qual_coder.coder import PROMPT_VERSION, KeywordCoder, ModelCoder
from qual_coder.config import PROJECT_ROOT, Settings
from qual_coder.metrics import score, summary
from qual_coder.pii import leaked
from qual_coder.transcripts import load_codebook, load_transcripts

MODELS = ["claude-opus-5-5", "claude-haiku-5-5"]
LANG = {"en": "English", "sw": "Kiswahili", "mixed": "Mixed / Sheng"}


def pct(x) -> str:
    return "–" if x is None else f"{x:.2f}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="eval", choices=["eval", "dev"])
    args = ap.parse_args()
    settings = Settings.from_env()
    codebook = load_codebook(settings.codebook_path)
    gold_rows = [json.loads(line) for line in (PROJECT_ROOT / "data" / "gold.jsonl").open()]
    gold_rows = [g for g in gold_rows if g["split"] == args.split]
    gold = {g["segment_id"]: set(g["codes"]) for g in gold_rows}
    meta = {g["segment_id"]: g for g in gold_rows}
    segments = [
        s
        for t in load_transcripts(PROJECT_ROOT / "data" / "transcripts")
        for s in t.segments
        if s.id in gold
    ]
    assert len(segments) == len(gold), "every gold segment must parse"

    # Scrubber: is any planted detail still in the text a model would see?
    planted = [g for g in gold_rows if g["planted_present"]]
    text_by_id = {s.id: s.text for s in segments}
    leaks = [g for g in planted if leaked(text_by_id[g["segment_id"]], [g["planted"]])]
    by_kind: dict[str, list[int]] = {}
    for g in planted:
        k = by_kind.setdefault(g["planted_kind"], [0, 0])
        k[0] += 1
        k[1] += g in leaks

    coders = {"Keyword baseline (no model)": KeywordCoder(codebook)}
    if not settings.mock_llm:
        from qual_coder.llm import Claude

        for m in MODELS:
            coders[m] = ModelCoder(codebook, Claude(m, settings.effort), settings.batch_size, 2.0)

    results, stamp = {}, datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    runs_dir = PROJECT_ROOT / "evals" / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    for name, coder in coders.items():
        coded = coder.code(segments)
        pred = {c.segment_id: {a.code for a in c.codes} for c in coded}
        scores = score(pred, gold, codebook.ids)
        langs = {}
        for lang in LANG:
            ids = {k for k in gold if meta[k]["language"] == lang}
            langs[lang] = summary(score(pred, {k: gold[k] for k in ids}, codebook.ids))
        styles = {}
        for st in ("direct", "indirect"):
            ids = {k for k in gold if meta[k]["style"] == st and gold[k]}
            styles[st] = summary(score(pred, {k: gold[k] for k in ids}, codebook.ids))
        none_ok = sum(1 for k, g in gold.items() if not g and not pred.get(k))
        dropped = sum(len(c.dropped) for c in coded)
        stats = getattr(coder, "stats", None)
        results[name] = {
            "overall": summary(scores),
            "per_code": scores,
            "by_language": langs,
            "by_style": styles,
            "no_code_segments": (none_ok, sum(1 for g in gold.values() if not g)),
            "quotes_dropped": dropped,
            "codes_kept": sum(len(c.codes) for c in coded),
            "cost": stats.cost_usd if stats else 0.0,
            "seconds": stats.seconds if stats else 0.0,
            "calls": stats.calls if stats else 0,
        }
        with (runs_dir / f"{stamp}_{args.split}_{name.split()[0]}.jsonl").open("w") as f:
            for c in coded:
                f.write(
                    json.dumps(
                        {
                            "segment_id": c.segment_id,
                            "gold": sorted(gold[c.segment_id]),
                            "codes": [{"code": a.code, "quote": a.quote} for a in c.codes],
                            "dropped": [
                                {"code": a.code, "quote": a.quote, "why": w} for a, w in c.dropped
                            ],
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )
        o = results[name]["overall"]
        print(
            f"{name:30} F1 {pct(o['micro_f1'])}  kappa {pct(o['mean_kappa'])}  "
            f"dropped {dropped}  ${results[name]['cost']:.3f}"
        )

    lines = [
        "# Evaluation results",
        "",
        f"Generated {stamp} by `evals/run_evals.py`, split **{args.split}**: "
        f"{len(segments)} participant segments from synthetic transcripts, "
        f"{sum(len(g) for g in gold.values())} gold codes, prompt {PROMPT_VERSION}, "
        f"batch size {settings.batch_size}, effort `{settings.effort}`.",
        "",
        "## Identifying details (scrubber, before any model call)",
        "",
        f"{len(planted) - len(leaks)} of {len(planted)} planted details removed.",
        "",
        "| Kind | Planted | Still in text |",
        "|---|---|---|",
    ]
    lines += [f"| {k} | {v[0]} | {v[1]} |" for k, v in sorted(by_kind.items())]
    if leaks:
        lines += [
            "",
            "Missed: " + ", ".join(f"`{g['planted']}` ({g['segment_id']})" for g in leaks),
        ]
    lines += [
        "",
        "## Agreement with the gold standard",
        "",
        "| Coder | Micro F1 | Precision | Recall | Mean kappa | No-code segments left uncoded | Quotes failing the check | Cost | Time |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for name, r in results.items():
        o = r["overall"]
        nc = r["no_code_segments"]
        lines.append(
            f"| {name} | {pct(o['micro_f1'])} | {pct(o['micro_precision'])} | {pct(o['micro_recall'])} "
            f"| {pct(o['mean_kappa'])} | {nc[0]}/{nc[1]} | {r['quotes_dropped']} of {r['quotes_dropped'] + r['codes_kept']} "
            f"| ${r['cost']:.3f} | {r['seconds']:.0f} s |"
        )
    lines += [
        "",
        "## By language (micro F1)",
        "",
        "| Coder | " + " | ".join(LANG.values()) + " |",
        "|---|" + "---|" * len(LANG),
    ]
    for name, r in results.items():
        lines.append(
            f"| {name} | " + " | ".join(pct(r["by_language"][k]["micro_f1"]) for k in LANG) + " |"
        )
    lines += [
        "",
        "## Direct vs indirect speech (micro F1, coded segments only)",
        "",
        "Indirect turns were written without the codebook's keywords, the way people often hint "
        "at a problem. A keyword coder cannot see these; a model has to read the meaning.",
        "",
        "| Coder | Direct | Indirect |",
        "|---|---|---|",
    ]
    for name, r in results.items():
        lines.append(
            f"| {name} | {pct(r['by_style']['direct']['micro_f1'])} | {pct(r['by_style']['indirect']['micro_f1'])} |"
        )
    lines += [
        "",
        "## Per code (F1 / kappa)",
        "",
        "| Code | Gold count | " + " | ".join(results) + " |",
        "|---|---|" + "---|" * len(results),
    ]
    for i, cid in enumerate(codebook.ids):
        n = sum(cid in g for g in gold.values())
        cells = [
            f"{pct(r['per_code'][i].f1)} / {pct(r['per_code'][i].kappa)}" for r in results.values()
        ]
        lines.append(f"| {cid} | {n} | " + " | ".join(cells) + " |")
    out = PROJECT_ROOT / "evals" / ("results.md" if args.split == "eval" else "results_dev.md")
    if settings.mock_llm:
        out = out.with_name(out.stem + "_mock.md")
    out.write_text("\n".join(lines) + "\n")
    print(f"wrote {out.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
