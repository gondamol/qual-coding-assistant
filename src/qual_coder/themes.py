"""Theme summary: how often each code appears, by group, with verified quotes.

No model writes this summary. Counts come from the coded segments, and every quote shown is
one the quote check already found word for word in its (scrubbed) segment. An analyst writes
the interpretation; this gives them the evidence table to start from.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from io import StringIO

from .coder import CodedSegment
from .transcripts import Codebook, Segment


def group_of(transcript_type: str) -> str:
    return transcript_type.split(",")[0].strip() if transcript_type else "all"


def codings_csv(segments: list[Segment], coded: list[CodedSegment], types: dict[str, str]) -> str:
    by_id = {s.id: s for s in segments}
    buf = StringIO()
    w = csv.writer(buf)
    w.writerow(["segment_id", "transcript_id", "group", "speaker", "code", "quote", "segment_text"])
    for c in coded:
        s = by_id[c.segment_id]
        for a in c.codes:
            w.writerow(
                [
                    s.id,
                    s.transcript_id,
                    types.get(s.transcript_id, ""),
                    s.speaker,
                    a.code,
                    a.quote,
                    s.text,
                ]
            )
    return buf.getvalue()


def summary_markdown(
    codebook: Codebook,
    segments: list[Segment],
    coded: list[CodedSegment],
    types: dict[str, str],
    quotes_per_code: int = 3,
) -> str:
    by_id = {s.id: s for s in segments}
    groups = sorted({group_of(types.get(s.transcript_id, "")) for s in segments})
    n_by_group = defaultdict(int)
    for s in segments:
        n_by_group[group_of(types.get(s.transcript_id, ""))] += 1
    counts = defaultdict(lambda: defaultdict(int))
    quotes = defaultdict(list)
    for c in coded:
        g = group_of(types.get(by_id[c.segment_id].transcript_id, ""))
        for a in c.codes:
            counts[a.code][g] += 1
            quotes[a.code].append((c.segment_id, a.quote))
    lines = [
        "# Theme summary (draft for the analyst)",
        "",
        f"{len(segments)} participant segments. Counts are segments where the code was applied; "
        "every quote was checked word for word against its segment. Identifying details were "
        "replaced before coding.",
        "",
        "| Code | " + " | ".join(f"{g} (n={n_by_group[g]})" for g in groups) + " | Total |",
        "|---|" + "---|" * (len(groups) + 1),
    ]
    order = sorted(codebook.codes, key=lambda c: -sum(counts[c.id].values()))
    for code in order:
        row = [str(counts[code.id][g]) for g in groups]
        lines.append(
            f"| {code.label} | " + " | ".join(row) + f" | {sum(counts[code.id].values())} |"
        )
    lines += ["", "## Quotes by code", ""]
    for code in order:
        if not quotes[code.id]:
            continue
        lines += [f"### {code.label}", ""]
        lines += [f"- “{q}” ({sid})" for sid, q in quotes[code.id][:quotes_per_code]]
        lines.append("")
    return "\n".join(lines)
