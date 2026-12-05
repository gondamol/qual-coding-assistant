"""Code a folder of transcripts and write the codings and a theme summary.

    MOCK_LLM=0 CODER_MODEL=claude-haiku-5-5 uv run python scripts/code_study.py data/transcripts out/
    uv run python scripts/code_study.py data/transcripts out/      # keyword baseline, free

Writes out/codings.csv (one row per code with its verified quote), out/themes.md and
out/dropped.csv (codes removed by the quote check, for review).
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

from qual_coder.coder import KeywordCoder, ModelCoder
from qual_coder.config import Settings
from qual_coder.themes import codings_csv, summary_markdown
from qual_coder.transcripts import load_codebook, load_transcripts


def main() -> int:
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    settings = Settings.from_env()
    codebook = load_codebook(settings.codebook_path)
    transcripts = load_transcripts(src)
    segments = [s for t in transcripts for s in t.segments]
    types = {t.id: t.meta.get("type", "") for t in transcripts}
    if settings.mock_llm:
        coder = KeywordCoder(codebook)
    else:
        from qual_coder.llm import Claude

        coder = ModelCoder(
            codebook,
            Claude(settings.coder_model, settings.effort),
            settings.batch_size,
            settings.run_budget_usd,
        )
    coded = coder.code(segments)
    out.mkdir(parents=True, exist_ok=True)
    (out / "codings.csv").write_text(codings_csv(segments, coded, types))
    (out / "themes.md").write_text(summary_markdown(codebook, segments, coded, types))
    with (out / "dropped.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["segment_id", "code", "quote", "reason"])
        for c in coded:
            for a, why in c.dropped:
                w.writerow([c.segment_id, a.code, a.quote, why])
    stats = getattr(coder, "stats", None)
    cost = f", ${stats.cost_usd:.3f}" if stats else ""
    print(f"{len(segments)} segments coded{cost}; wrote {out}/codings.csv, themes.md, dropped.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
