from __future__ import annotations

from qual_coder.coder import KeywordCoder, quote_ok, verify
from qual_coder.config import PROJECT_ROOT
from qual_coder.metrics import score, summary
from qual_coder.transcripts import Segment, load_codebook, parse

CODEBOOK = load_codebook(PROJECT_ROOT / "codebook.yaml")

TRANSCRIPT = """\
# id: FGD-99
# attendance: Kerubo
MOD: What stops you from going to the clinic?
P1: Nauli ni mingi sana, na hakuna wa kumwangalia mtoto nikienda.
P2: Naitwa Kerubo. Nurse at Ndiru Health Centre shouted at me in front of everyone.
P3: Asante.
"""


def test_parse_scrubs_and_keeps_question():
    t = parse(TRANSCRIPT)
    assert [s.id for s in t.segments] == ["FGD-99-01", "FGD-99-02", "FGD-99-03"]
    assert t.segments[0].question == "What stops you from going to the clinic?"
    assert "Kerubo" not in t.segments[1].text and "Ndiru" not in t.segments[1].text


def test_quote_must_be_verbatim_and_long_enough():
    seg = "Nauli ni mingi sana, na hakuna wa kumwangalia mtoto."
    assert quote_ok("nauli ni mingi", seg)[0]  # case and punctuation ignored
    assert not quote_ok("transport is expensive", seg)[0]  # a translation is not a quote
    assert not quote_ok("nauli", seg)[0]  # too short


def test_verify_drops_bad_quotes_and_duplicates():
    seg = Segment("S1", "T", "P1", "", "Nauli ni mingi sana na hakuna wa kumwangalia mtoto")
    proposed = [
        {"code": "transport", "quote": "Nauli ni mingi"},
        {"code": "transport", "quote": "nauli ni mingi sana"},
        {"code": "childcare", "quote": "nobody to watch the baby"},
        {"code": "made_up", "quote": "hakuna wa kumwangalia"},
    ]
    out = verify(seg, proposed, set(CODEBOOK.ids))
    assert [a.code for a in out.codes] == ["transport"]
    assert {why for _, why in out.dropped} == {"quote not found in segment", "unknown code"}


def test_keyword_baseline():
    t = parse(TRANSCRIPT)
    coded = {
        c.segment_id: {a.code for a in c.codes} for c in KeywordCoder(CODEBOOK).code(t.segments)
    }
    assert "transport" in coded["FGD-99-01"] and "childcare" in coded["FGD-99-01"]
    assert coded["FGD-99-03"] == set()


def test_metrics_kappa_and_f1():
    gold = {"a": {"x"}, "b": set(), "c": {"x"}, "d": set()}
    pred = {"a": {"x"}, "b": {"x"}, "c": {"x"}, "d": set()}
    (s,) = score(pred, gold, ["x"])
    assert (s.tp, s.fp, s.fn, s.tn) == (2, 1, 0, 1)
    assert round(s.kappa, 3) == 0.5 and round(s.f1, 3) == 0.8
    assert round(summary([s])["micro_f1"], 3) == 0.8
