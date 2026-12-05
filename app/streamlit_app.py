"""Streamlit app: paste a transcript, see it scrubbed, coded and summarised.

    uv sync --extra app
    uv run streamlit run app/streamlit_app.py

MOCK_LLM=1 (default): the keyword baseline codes the text (no model, no cost).
MOCK_LLM=0: Claude codes it (CODER_MODEL, default claude-haiku-5-5 here), within
DAILY_BUDGET_USD (default 1.00) shared by all visitors and MAX_RUNS_PER_SESSION (default 10).
"""

from __future__ import annotations

import os

import pandas as pd
import streamlit as st

try:
    for _k, _v in st.secrets.items():
        if isinstance(_v, str | int | float | bool):
            os.environ.setdefault(_k, str(_v))
except (FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
    pass
os.environ.setdefault("CODER_MODEL", "claude-haiku-5-5")

from qual_coder.coder import KeywordCoder, ModelCoder  # noqa: E402
from qual_coder.config import PROJECT_ROOT, Settings  # noqa: E402
from qual_coder.daily_budget import DailyBudget  # noqa: E402
from qual_coder.themes import codings_csv, summary_markdown  # noqa: E402
from qual_coder.transcripts import load_codebook, parse  # noqa: E402

MAX_CHARS = 12000
WORST_CASE_USD = 0.05  # one transcript of up to 12,000 characters, coded by Haiku

st.set_page_config(page_title="Qualitative coding assistant", layout="wide")
settings = Settings.from_env()
live = not settings.mock_llm
codebook = load_codebook(settings.codebook_path)
daily = DailyBudget(
    PROJECT_ROOT / "data" / "usage.json", float(os.getenv("DAILY_BUDGET_USD", "1.00"))
)
per_session = int(os.getenv("MAX_RUNS_PER_SESSION", "10"))
st.session_state.setdefault("runs", 0)
samples = {
    p.stem: p.read_text() for p in sorted((PROJECT_ROOT / "data" / "transcripts").glob("*.txt"))
}

st.title("Qualitative coding assistant")
st.caption(
    "Codes focus group and interview transcripts in English, Kiswahili and Sheng against a "
    "codebook. Names, places and phone numbers are removed before any model sees the text, and "
    "every code must come with a quote found word for word in the transcript. "
    "[Code and evaluation](https://github.com/gondamol/qual-coding-assistant)"
)

try_tab, results_tab, codebook_tab = st.tabs(["Code a transcript", "Evaluation", "Codebook"])

with try_tab:
    pick = st.selectbox("Start from a synthetic sample, or paste your own", ["", *samples])
    text = st.text_area(
        "Transcript (lines like `MOD: question` and `P1: answer`)",
        value=samples.get(pick, ""),
        height=260,
        max_chars=MAX_CHARS,
    )
    st.caption(
        "Please do not paste real participants' data into a public demo, even though it is "
        "scrubbed first: use synthetic or published text."
    )
    can_live = live and st.session_state["runs"] < per_session and daily.allow(WORST_CASE_USD)
    label = f"Code with {settings.coder_model}" if can_live else "Code with the keyword baseline"
    if live and not can_live:
        st.info(
            "Today's budget for live coding has been used, so the keyword baseline (no model) "
            "will code this. Results are much weaker on indirect speech."
        )
    if st.button(label, type="primary") and text.strip():
        t = parse(text, "PASTED")
        if not t.segments:
            st.warning("No participant turns found. Use lines like `P1: ...`.")
        else:
            if can_live:
                from qual_coder.llm import Claude

                coder = ModelCoder(
                    codebook,
                    Claude(settings.coder_model, settings.effort),
                    settings.batch_size,
                    WORST_CASE_USD * 2,
                )
            else:
                coder = KeywordCoder(codebook)
            with st.spinner("Scrubbing and coding..."):
                try:
                    coded = coder.code(t.segments)
                except Exception as e:  # model unavailable: bad key, outage, rate limit
                    st.warning(
                        f"The live model could not be reached ({type(e).__name__}), so the "
                        "keyword baseline coded this instead."
                    )
                    coder = KeywordCoder(codebook)
                    coded = coder.code(t.segments)
            stats = getattr(coder, "stats", None)
            if stats and isinstance(coder, ModelCoder):
                daily.record(stats.cost_usd)
                st.session_state["runs"] += 1
            by_id = {c.segment_id: c for c in coded}
            rows = [
                {
                    "segment": s.id.rsplit("-", 1)[1],
                    "speaker": s.speaker,
                    "text sent to the coder (scrubbed)": s.text,
                    "codes": ", ".join(a.code for a in by_id[s.id].codes),
                    "quotes": " | ".join(f"{a.code}: “{a.quote}”" for a in by_id[s.id].codes),
                }
                for s in t.segments
            ]
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
            removed = [(k, v) for s in t.segments for k, v in s.scrubbed_items]
            st.caption(
                f"{len(t.segments)} segments · {sum(len(c.codes) for c in coded)} codes · "
                f"{len(removed)} identifying details removed"
                + (f" · ${stats.cost_usd:.4f}" if stats else " · keyword baseline, no model")
            )
            dropped = [(c.segment_id, a, why) for c in coded for a, why in c.dropped]
            if dropped:
                with st.expander(f"{len(dropped)} code(s) removed by the quote check"):
                    for sid, a, why in dropped:
                        st.markdown(f"- {sid} `{a.code}`: “{a.quote}” ({why})")
            types = {t.id: t.meta.get("type", "")}
            st.markdown(summary_markdown(codebook, t.segments, coded, types))
            st.download_button(
                "Download codings (CSV)", codings_csv(t.segments, coded, types), "codings.csv"
            )

with results_tab:
    for name in ("results.md", "pii_results.md"):
        path = PROJECT_ROOT / "evals" / name
        if path.exists():
            st.markdown(path.read_text())

with codebook_tab:
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "code": c.id,
                    "label": c.label,
                    "definition": c.definition,
                    "use when": c.use_when,
                    "not when": c.not_when,
                }
                for c in codebook.codes
            ]
        ),
        width="stretch",
        hide_index=True,
    )

with st.sidebar:
    st.markdown(f"**Coder:** {settings.coder_model if live else 'keyword baseline (MOCK_LLM=1)'}")
    if live:
        st.markdown(f"Your live runs left: **{per_session - st.session_state['runs']}**")
    st.caption("Synthetic study data. All people and places in the samples are invented.")
