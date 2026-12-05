"""Settings from environment variables (and .env if present)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# USD per million tokens: input, output, cache read, cache write (5-minute).
PRICES = {
    "claude-opus-5-5": (4.00, 20.00, 0.20, 5.00),
    "claude-sonnet-5-5": (2.00, 10.00, 0.10, 2.50),
    "claude-haiku-5-5": (0.10, 0.50, 0.01, 0.125),
}


@dataclass(frozen=True)
class Settings:
    coder_model: str
    effort: str
    mock_llm: bool
    batch_size: int
    run_budget_usd: float
    db_path: Path
    codebook_path: Path

    @classmethod
    def from_env(cls) -> Settings:
        load_dotenv(PROJECT_ROOT / ".env")
        return cls(
            coder_model=os.getenv("CODER_MODEL", "claude-opus-5-5"),
            effort=os.getenv("LLM_EFFORT", "low"),
            mock_llm=os.getenv("MOCK_LLM", "1") == "1",
            batch_size=int(os.getenv("BATCH_SIZE", "8")),
            run_budget_usd=float(os.getenv("RUN_BUDGET_USD", "3.00")),
            db_path=PROJECT_ROOT / os.getenv("QUAL_DB_PATH", "data/qual.duckdb"),
            codebook_path=PROJECT_ROOT / os.getenv("CODEBOOK", "codebook.yaml"),
        )


def cost_usd(model: str, inp: int, out: int, cache_read: int = 0, cache_write: int = 0) -> float:
    p_in, p_out, p_cr, p_cw = PRICES.get(model, PRICES["claude-opus-5-5"])
    return (inp * p_in + out * p_out + cache_read * p_cr + cache_write * p_cw) / 1e6
