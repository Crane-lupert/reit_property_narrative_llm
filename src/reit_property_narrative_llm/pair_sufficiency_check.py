"""Pair sufficiency check — P0-K1 + P0-K1b gates (TDD-first critical-path).

Locks:
- P0-K1: (REIT, property-type shift event ≥ 10pp) pair count ≥ 200
- P0-K1b: (REIT, observable CAR) tuple count ≥ 1500
- F6 Lock A: dedup-by-default per (cik, fiscal_quarter, property_type) +
  `pre_dedup_raw_for_audit` key separation
- F6 Lock B: dedup ratio cross-check warning when raw / unique ≥ 2
- Recovery path: 10pp → 5pp threshold relaxation, 8→4 property aggregation
"""
from __future__ import annotations

from typing import Union

import pandas as pd

PAIR_MIN_COUNT = 200
TUPLE_MIN_COUNT = 1500
SHIFT_THRESHOLD_DEFAULT_PP = 10.0  # 0.10 in fraction units
SHIFT_THRESHOLD_RELAXED_PP = 5.0


PROPERTY_TYPE_8_TO_4: dict[str, str] = {
    "office": "office",
    "industrial": "industrial",
    "retail": "retail",
    "apartment": "residential",
    "healthcare": "retail",
    "data center": "industrial",
    "hotel": "retail",
    "self-storage": "industrial",
}


def aggregate_property_types_8_to_4(s: pd.Series) -> pd.Series:
    """Map 8-class property_type → 4-class (recovery path P0-K1 round 2)."""
    return s.map(PROPERTY_TYPE_8_TO_4).fillna(s)


def _compute_q_over_q_shifts(panel: pd.DataFrame) -> pd.DataFrame:
    """Return (cik, fiscal_quarter, property_type, exposure_prev, exposure_curr,
    shift_pp) frame across consecutive fiscal_quarter rows."""
    sorted_p = panel.sort_values(["cik", "property_type", "fiscal_quarter"])
    sorted_p["exposure_prev"] = sorted_p.groupby(["cik", "property_type"])["exposure"].shift(1)
    sorted_p = sorted_p.dropna(subset=["exposure_prev"]).copy()
    sorted_p["shift_pp"] = (sorted_p["exposure"] - sorted_p["exposure_prev"]).abs() * 100.0
    sorted_p = sorted_p.rename(columns={"exposure": "exposure_curr"})
    return sorted_p


def count_shift_event_pairs(
    panel: pd.DataFrame,
    threshold_pp: float = SHIFT_THRESHOLD_DEFAULT_PP,
    return_audit: bool = False,
) -> Union[int, tuple[int, dict]]:
    """Count (cik, fiscal_quarter, property_type) tuples with |Δexposure| ≥ threshold.

    F6 Lock A: dedup BY DEFAULT per (cik, fiscal_quarter, property_type). The
    `pre_dedup_raw_for_audit` count is returned separately when `return_audit=True`.
    """
    shifts = _compute_q_over_q_shifts(panel)
    hits = shifts[shifts["shift_pp"] >= threshold_pp]
    key = ["cik", "fiscal_quarter", "property_type"]
    raw = int(len(hits))
    unique = int(hits.drop_duplicates(subset=key).shape[0])
    if not return_audit:
        return unique
    ratio = raw / max(unique, 1)
    audit = {
        "pre_dedup_raw_for_audit": raw,
        "post_dedup_unique": unique,
        "lock_b_dedup_ratio": ratio,
        "lock_b_cross_check_warning": ratio >= 2.0,
        "threshold_pp": threshold_pp,
    }
    return unique, audit


def count_observable_car_tuples(tuples_df: pd.DataFrame) -> int:
    """Count (cik, filing_date, horizon) observable-CAR tuples after dedup."""
    key = ["cik", "filing_date", "horizon"]
    return int(tuples_df.drop_duplicates(subset=key).shape[0])


def p0_k1_check(pair_count: int, min_count: int = PAIR_MIN_COUNT) -> dict:
    ok = pair_count >= min_count
    return {
        "ok": ok,
        "pair_count": int(pair_count),
        "min_required": int(min_count),
        "trigger": None if ok else "P0-K1",
    }


def p0_k1b_check(tuple_count: int, min_count: int = TUPLE_MIN_COUNT) -> dict:
    ok = tuple_count >= min_count
    return {
        "ok": ok,
        "tuple_count": int(tuple_count),
        "min_required": int(min_count),
        "trigger": None if ok else "P0-K1b",
    }


def pair_sufficiency_full(pair_count: int, tuple_count: int) -> dict:
    """Combined gate. `pass` False with both triggers if both fail."""
    k1 = p0_k1_check(pair_count)
    k1b = p0_k1b_check(tuple_count)
    triggers: list[str] = []
    if not k1["ok"]:
        triggers.append("P0-K1")
    if not k1b["ok"]:
        triggers.append("P0-K1b")
    return {
        "pass": (k1["ok"] and k1b["ok"]),
        "p0_k1": k1,
        "p0_k1b": k1b,
        "triggers": triggers,
    }


__all__ = [
    "PAIR_MIN_COUNT",
    "PROPERTY_TYPE_8_TO_4",
    "SHIFT_THRESHOLD_DEFAULT_PP",
    "SHIFT_THRESHOLD_RELAXED_PP",
    "TUPLE_MIN_COUNT",
    "aggregate_property_types_8_to_4",
    "count_observable_car_tuples",
    "count_shift_event_pairs",
    "p0_k1_check",
    "p0_k1b_check",
    "pair_sufficiency_full",
]
