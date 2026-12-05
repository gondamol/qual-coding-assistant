"""Smoke test of the Streamlit app with the keyword baseline (skipped without the app extra)."""

from __future__ import annotations

import pytest

from qual_coder.config import PROJECT_ROOT

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402


def test_app_codes_a_sample_offline(monkeypatch):
    monkeypatch.setenv("MOCK_LLM", "1")
    at = AppTest.from_file(str(PROJECT_ROOT / "app" / "streamlit_app.py"), default_timeout=60)
    at.run()
    assert not at.exception
    at.selectbox[0].set_value("FGD-03").run()
    at.button[0].click().run()
    assert not at.exception
    assert any("Theme summary" in m.value for m in at.markdown)


def test_live_mode_with_no_budget_falls_back_to_keywords(monkeypatch):
    monkeypatch.setenv("MOCK_LLM", "0")
    monkeypatch.setenv("DAILY_BUDGET_USD", "0")
    at = AppTest.from_file(str(PROJECT_ROOT / "app" / "streamlit_app.py"), default_timeout=60)
    at.run()
    assert not at.exception
    assert any("budget for live coding has been used" in i.value for i in at.info)
    assert "keyword baseline" in at.button[0].label
