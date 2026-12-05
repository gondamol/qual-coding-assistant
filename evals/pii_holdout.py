"""Score the scrubber on the held-out sentences (data/pii_holdout.jsonl) and count over-masking.

    uv run python evals/pii_holdout.py

Recall: a planted detail counts as removed when none of its identifying words remain.
Over-masking: words masked that were not planted (in the holdout) and, on the study
transcripts, the share of masks that hit no planted detail.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter

from qual_coder.config import PROJECT_ROOT
from qual_coder.pii import leaked, scrub, vocabulary_of

GENERIC = {
    "Health",
    "Centre",
    "Sub",
    "County",
    "Hospital",
    "Mixed",
    "Day",
    "School",
    "Girls",
    "High",
    "Primary",
    "Secondary",
    "Dispensary",
    "Clinic",
}


def identifying_parts(detail: str) -> list[str]:
    parts = [w for w in re.findall(r"[A-Z][a-z]+|\+?\d[\d ]+\d", detail) if w not in GENERIC]
    return parts or [detail]


def main() -> int:
    rows = [json.loads(line) for line in (PROJECT_ROOT / "data" / "pii_holdout.jsonl").open()]
    path = PROJECT_ROOT / "data" / (sys.argv[1] if len(sys.argv) > 1 else "pii_holdout.jsonl")
    rows = [json.loads(line) for line in path.open()]
    vocab = vocabulary_of([r["text"] for r in rows])  # the batch's own vocabulary
    by, missed, over, examples = Counter(), Counter(), 0, []
    for r in rows:
        s = scrub(r["text"], vocabulary=vocab)
        by[r["kind"]] += 1
        if leaked(s.text, identifying_parts(r["planted"])):
            missed[r["kind"]] += 1
            examples.append(s.text)
        planted_words = set(re.findall(r"\w+", r["planted"]))
        over += sum(1 for _, v in s.found if not set(re.findall(r"\w+", v)) & planted_words)
    total = len(rows)
    print(f"held-out: removed {total - sum(missed.values())} of {total}")
    for k in sorted(by):
        print(f"  {k:9} {by[k] - missed[k]}/{by[k]}")
    print(f"  other words masked: {over} across {total} sentences")
    for e in examples:
        print(f"  missed: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
