"""Resume / checkpoint helper for long LLM batch (Phase 1).

Stores per-(cik, fiscal_quarter, property) progress so 3h heartbeat
interruptions or process restarts don't reburn budget.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

CHECKPOINT_ROOT = Path("<internal>/reit_property_narrative_llm/data/checkpoints")


def _ensure_root() -> Path:
    CHECKPOINT_ROOT.mkdir(parents=True, exist_ok=True)
    return CHECKPOINT_ROOT


def save_checkpoint(name: str, df: pd.DataFrame) -> Path:
    _ensure_root()
    out = CHECKPOINT_ROOT / f"{name}.parquet"
    df.to_parquet(out, index=False)
    return out


def load_checkpoint(name: str) -> pd.DataFrame | None:
    p = CHECKPOINT_ROOT / f"{name}.parquet"
    if not p.exists():
        return None
    return pd.read_parquet(p)


def done_keys(name: str, key_cols: list[str]) -> set[tuple]:
    df = load_checkpoint(name)
    if df is None or df.empty:
        return set()
    return set(map(tuple, df[key_cols].itertuples(index=False, name=None)))


__all__ = [
    "CHECKPOINT_ROOT",
    "done_keys",
    "load_checkpoint",
    "save_checkpoint",
]
