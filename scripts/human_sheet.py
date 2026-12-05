"""Blind coding by a person, and its agreement with the gold standard and the models.

    uv run python scripts/human_sheet.py make     # writes evals/human_coding_sheet.csv (40 segments)
    # open the CSV, put 1 under every code that applies (leave others blank), save
    uv run python scripts/human_sheet.py score    # writes evals/human_results.md

The sheet shows only the question and the (scrubbed) segment: no gold codes, no model codes.
"""

from __future__ import annotations

import csv
import json
import random
import sys

from qual_coder.config import PROJECT_ROOT
from qual_coder.metrics import score, summary
from qual_coder.transcripts import load_codebook, load_transcripts

SHEET = PROJECT_ROOT / "evals" / "human_coding_sheet.csv"
N = 40


def make() -> None:
    codebook = load_codebook(PROJECT_ROOT / "codebook.yaml")
    gold = [json.loads(line) for line in (PROJECT_ROOT / "data" / "gold.jsonl").open()]
    eval_ids = sorted(g["segment_id"] for g in gold if g["split"] == "eval")
    pick = set(random.Random(40).sample(eval_ids, N))
    segs = [
        s
        for t in load_transcripts(PROJECT_ROOT / "data" / "transcripts")
        for s in t.segments
        if s.id in pick
    ]
    with SHEET.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["segment_id", "question", "segment", *codebook.ids])
        for s in sorted(segs, key=lambda s: random.Random(s.id).random()):
            w.writerow([s.id, s.question, s.text, *[""] * len(codebook.ids)])
    print(f"wrote {SHEET.relative_to(PROJECT_ROOT)}: {N} segments; codebook in codebook.yaml")


def latest_run(prefix: str) -> dict[str, set[str]]:
    runs = sorted((PROJECT_ROOT / "evals" / "runs").glob(f"*_eval_{prefix}*.jsonl"))
    if not runs:
        return {}
    return {
        r["segment_id"]: {c["code"] for c in r["codes"]} for r in map(json.loads, runs[-1].open())
    }


def score_sheet() -> None:
    codebook = load_codebook(PROJECT_ROOT / "codebook.yaml")
    rows = list(csv.DictReader(SHEET.open()))
    human = {
        r["segment_id"]: {c for c in codebook.ids if r[c].strip() in ("1", "x", "X")} for r in rows
    }
    if not any(human.values()):
        sys.exit("The sheet has no codes yet: put 1 under each code that applies.")
    gold = {
        g["segment_id"]: set(g["codes"])
        for g in map(json.loads, (PROJECT_ROOT / "data" / "gold.jsonl").open())
    }
    gold = {k: gold[k] for k in human}
    pairs = {"Person vs gold": (human, gold)}
    for name in ("claude-opus-5-5", "claude-haiku-5-5"):
        model = {k: v for k, v in latest_run(name).items() if k in human}
        if model:
            pairs[f"{name} vs gold (same segments)"] = (model, gold)
            pairs[f"{name} vs person"] = (model, human)
    lines = [
        "# A person's blind coding compared with the gold standard and the models",
        "",
        f"{len(human)} segments coded blind from evals/human_coding_sheet.csv.",
        "",
        "| Comparison | Micro F1 | Mean kappa |",
        "|---|---|---|",
    ]
    for name, (a, b) in pairs.items():
        s = summary(score(a, b, codebook.ids))
        lines.append(f"| {name} | {s['micro_f1']:.2f} | {s['mean_kappa']:.2f} |")
    out = PROJECT_ROOT / "evals" / "human_results.md"
    out.write_text("\n".join(lines) + "\n")
    print(out.read_text())


if __name__ == "__main__":
    {"make": make, "score": score_sheet}[sys.argv[1] if len(sys.argv) > 1 else "make"]()
