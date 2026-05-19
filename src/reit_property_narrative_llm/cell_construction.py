"""Cell construction — Bonferroni-24 layout + F6 Lock A/B dedup audit.

Cell layout (launch audit §0.5):
- 4 property-type (office / industrial / retail / residential — aggregated 4-class)
- 2 narrative-tone direction (cautious = -2/-1, optimistic = +1/+2; neutral 0 excluded)
- 3 horizons (30 / 60 / 90 trading days)
- Total: 4 × 2 × 3 = 24 cells

B1 Lock E mitigation: tone ordinal (-2..+2) is the *source*; direction is derived
ONLY for the cell-layout test, NOT for the upstream signal contract.

F6 Lock A: dedup-by-default per (cik, fiscal_quarter, property_type, horizon,
tone_direction). `pre_dedup_raw_for_audit` separately exposed.

F6 Lock B: dedup ratio cross-check warning when raw / unique ≥ 2.

F1-1 lock-safe: per-cell minority n ≥ 20.
"""
from __future__ import annotations

from typing import Union

import numpy as np
import pandas as pd

PROPERTY_TYPES_4 = ("office", "industrial", "retail", "residential")
NARRATIVE_TONE_DIRECTIONS = ("cautious", "optimistic")
HORIZONS = (30, 60, 90)
BONFERRONI_CELLS = len(PROPERTY_TYPES_4) * len(NARRATIVE_TONE_DIRECTIONS) * len(HORIZONS)
CELL_MIN_OBS = 20


def assign_tone_direction(tone_ordinal: pd.Series) -> pd.Series:
    """5-class ordinal -2..+2 → direction ∈ {cautious, optimistic, NaN(neutral)}."""
    def _map(v):
        if pd.isna(v):
            return np.nan
        v_int = int(round(float(v)))
        if v_int <= -1:
            return "cautious"
        if v_int >= 1:
            return "optimistic"
        return np.nan
    return tone_ordinal.apply(_map)


def build_cell_panel(
    panel: pd.DataFrame,
    return_audit: bool = False,
) -> Union[pd.DataFrame, tuple[pd.DataFrame, dict]]:
    """Build (cik, fiscal_quarter, property_type, horizon, tone_direction, car)
    panel with dedup-by-default and audit dict.
    """
    work = panel.copy()
    work["tone_direction"] = assign_tone_direction(work["tone_ordinal"])
    work = work.dropna(subset=["tone_direction"])

    raw = int(len(work))
    key = ["cik", "fiscal_quarter", "property_type", "horizon", "tone_direction"]
    deduped = work.drop_duplicates(subset=key).reset_index(drop=True)
    unique = int(len(deduped))

    if not return_audit:
        return deduped
    ratio = raw / max(unique, 1)
    audit = {
        "pre_dedup_raw_for_audit": raw,
        "post_dedup_unique": unique,
        "lock_b_dedup_ratio": ratio,
        "lock_b_cross_check_warning": ratio >= 2.0,
    }
    return deduped, audit


def minority_n_check(cells: pd.DataFrame, min_obs: int = CELL_MIN_OBS) -> dict:
    """Verify every observed cell has ≥ min_obs observations."""
    key = ["property_type", "horizon", "tone_direction"]
    counts = cells.groupby(key, sort=False).size()
    min_n = int(counts.min()) if len(counts) > 0 else 0
    return {
        "ok": min_n >= min_obs,
        "min_cell_n": min_n,
        "n_cells_observed": int(len(counts)),
        "n_cells_target": BONFERRONI_CELLS,
        "per_cell_counts": counts.to_dict(),
    }


__all__ = [
    "BONFERRONI_CELLS",
    "CELL_MIN_OBS",
    "HORIZONS",
    "NARRATIVE_TONE_DIRECTIONS",
    "PROPERTY_TYPES_4",
    "assign_tone_direction",
    "build_cell_panel",
    "minority_n_check",
]
