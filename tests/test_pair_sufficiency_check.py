"""TDD-first: pair_sufficiency_check — P0-K1 + P0-K1b gates.

Critical-path module. Tests drive implementation, NOT vice versa.

Locks under test:
- P0-K1: (REIT, property-type shift event ≥ 10pp) pair ≥ 200
- P0-K1b: (REIT, observable CAR) tuple ≥ 1500
- F6 Lock A: dedup-by-default per (cik, fiscal_quarter, property_type_pair)
- F6 Lock A: `pre_dedup_raw_for_audit` key 분리 의무
- F6 Lock B: unique count cross-check vs raw count
- Recovery path: 10pp → 5pp threshold relaxation → 8→4 property aggregation
"""
from __future__ import annotations

import pandas as pd

from reit_property_narrative_llm.pair_sufficiency_check import (
    PAIR_MIN_COUNT,
    TUPLE_MIN_COUNT,
    SHIFT_THRESHOLD_DEFAULT_PP,
    SHIFT_THRESHOLD_RELAXED_PP,
    aggregate_property_types_8_to_4,
    count_observable_car_tuples,
    count_shift_event_pairs,
    p0_k1_check,
    p0_k1b_check,
    pair_sufficiency_full,
)


def _synthetic_shift_panel() -> pd.DataFrame:
    """Construct a small panel: (cik, fiscal_quarter, property_type, exposure)."""
    rows = []
    # 5 REITs × 4 quarters × 2 property_types, with shifts of 12pp at q2
    for cik in ["0000001", "0000002", "0000003", "0000004", "0000005"]:
        for q_idx, q in enumerate(["2020Q1", "2020Q2", "2020Q3", "2020Q4"]):
            for ptype in ["office", "industrial"]:
                # at q2, exposure shifts +12pp for office, -12pp for industrial
                base = 0.50 if ptype == "office" else 0.50
                if q == "2020Q2" and ptype == "office":
                    base = 0.62
                if q == "2020Q2" and ptype == "industrial":
                    base = 0.38
                rows.append(dict(cik=cik, fiscal_quarter=q, property_type=ptype, exposure=base))
    return pd.DataFrame(rows)


def test_count_shift_event_pairs_default_threshold():
    panel = _synthetic_shift_panel()
    n = count_shift_event_pairs(panel, threshold_pp=SHIFT_THRESHOLD_DEFAULT_PP)
    # 5 REITs × 2 property_types × 2 transitions ≥ 10pp at q1→q2 and q2→q3 = 20
    assert n >= 5


def test_count_shift_event_pairs_dedup_by_default():
    """F6 Lock A: dedup per (cik, fiscal_quarter, property_type_pair) — adding
    duplicate rows must NOT increase the pair count."""
    panel = _synthetic_shift_panel()
    n_clean = count_shift_event_pairs(panel)
    duped = pd.concat([panel, panel.iloc[:10]], ignore_index=True)
    n_duped = count_shift_event_pairs(duped)
    assert n_clean == n_duped


def test_p0_k1_check_pass():
    """200 distinct (cik, quarter) pairs synthesised → PASS."""
    rows = []
    for i in range(250):
        rows.append(dict(
            cik=f"{i:07d}",
            fiscal_quarter="2020Q2",
            property_type="office",
            exposure_prev=0.40,
            exposure_curr=0.55,  # 15pp shift
        ))
    pair_df = pd.DataFrame(rows)
    res = p0_k1_check(pair_count=len(pair_df), min_count=PAIR_MIN_COUNT)
    assert res["ok"] is True
    assert res["pair_count"] == 250
    assert res["trigger"] is None


def test_p0_k1_check_fail_triggers_recovery():
    """100 pairs < 200 → ok=False + trigger='P0-K1'."""
    res = p0_k1_check(pair_count=100, min_count=PAIR_MIN_COUNT)
    assert res["ok"] is False
    assert res["trigger"] == "P0-K1"


def test_count_observable_car_tuples_basic():
    """Tuples = (cik, filing_date, horizon) ∩ trading-day CRSP coverage."""
    rows = []
    for i in range(50):
        for hor in [30, 60, 90]:
            rows.append(dict(
                cik=f"{i:07d}",
                filing_date="2020-03-15",
                horizon=hor,
                car=0.0012 * hor,
            ))
    tuples = pd.DataFrame(rows)
    n = count_observable_car_tuples(tuples)
    assert n == 150


def test_p0_k1b_check_fail_triggers_recovery():
    res = p0_k1b_check(tuple_count=1000, min_count=TUPLE_MIN_COUNT)
    assert res["ok"] is False
    assert res["trigger"] == "P0-K1b"


def test_aggregate_property_types_8_to_4():
    """Recovery path: 8-class → 4-class aggregation."""
    s = pd.Series([
        "office", "industrial", "retail", "apartment",
        "healthcare", "data center", "hotel", "self-storage",
    ])
    out = aggregate_property_types_8_to_4(s)
    expected = ["office", "industrial", "retail", "residential",
                "retail", "industrial", "retail", "industrial"]
    assert list(out) == expected


def test_pair_sufficiency_full_pass_path():
    pair_count = 250
    tuple_count = 1600
    res = pair_sufficiency_full(pair_count=pair_count, tuple_count=tuple_count)
    assert res["pass"] is True
    assert res["p0_k1"]["ok"] is True
    assert res["p0_k1b"]["ok"] is True


def test_pair_sufficiency_full_fail_path():
    res = pair_sufficiency_full(pair_count=150, tuple_count=900)
    assert res["pass"] is False
    # Both kills fire; the trigger list contains both
    assert "P0-K1" in res["triggers"]
    assert "P0-K1b" in res["triggers"]


def test_pre_dedup_raw_for_audit_separation():
    """F6 Lock A: `pre_dedup_raw_for_audit` MUST be exposed separately."""
    panel = _synthetic_shift_panel()
    duped = pd.concat([panel, panel], ignore_index=True)
    n_pair, audit = count_shift_event_pairs(duped, return_audit=True)
    assert "pre_dedup_raw_for_audit" in audit
    assert audit["pre_dedup_raw_for_audit"] >= audit["post_dedup_unique"]
    assert audit["post_dedup_unique"] == n_pair


def test_lock_b_cross_check_diff_factor():
    """F6 Lock B: if raw / unique ≥ 2 → cross-check warning flag."""
    panel = _synthetic_shift_panel()
    duped = pd.concat([panel] * 3, ignore_index=True)  # 3x duplication
    _, audit = count_shift_event_pairs(duped, return_audit=True)
    ratio = audit["pre_dedup_raw_for_audit"] / max(audit["post_dedup_unique"], 1)
    assert audit["lock_b_dedup_ratio"] == ratio
    assert audit["lock_b_cross_check_warning"] is (ratio >= 2.0)
