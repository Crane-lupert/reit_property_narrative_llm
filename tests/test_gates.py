"""TDD-first: Gate K (sub-period) + Gate L (lookahead shift sweep).

Gate K (B2 Lock 5 first-class Phase 1.5):
- Sub-period boundaries 4종: 2014-01-01 / 2020-03-01 / 2022-01-01
- Sub-period sign reversal at 3 horizons (30/60/90d) — opposite sign at 1+ horizon
  OR Sharpe drop > 50% vs full sample → frozen-two-layer mechanical fire
- 특별 주의: COVID 2020 office-WFH sub-period 가 office property-type sign flip
  가능성 매우 큼

Gate L (shift sweep):
- shift 1 → 2×forward_horizon (180 trading days)
- ratio (shifted_alpha / unshifted_alpha) ≥ 0.5 PASS
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from reit_property_narrative_llm.gate_k_subperiod import (
    COVID_OFFICE_WFH_BOUND,
    SUBPERIOD_BOUNDS,
    assign_subperiod,
    p0_k8_preview,
    phase_1_5_gate_k_check,
)
from reit_property_narrative_llm.gate_l_shift_sweep import (
    SHIFT_SWEEP_RATIO_MIN,
    gate_l_decision,
    shift_sweep,
)


def test_subperiod_bounds_count_and_covid():
    assert len(SUBPERIOD_BOUNDS) == 3
    assert COVID_OFFICE_WFH_BOUND == "2020-03-01"
    assert COVID_OFFICE_WFH_BOUND in SUBPERIOD_BOUNDS


def test_assign_subperiod_4_buckets():
    dates = pd.Series(pd.to_datetime([
        "2012-06-01", "2017-08-01", "2021-06-01", "2023-09-01",
    ]))
    out = assign_subperiod(dates)
    assert list(out) == ["pre-2014", "2014-2020", "2020-2022", "2022-2024"]


def test_p0_k8_preview_balanced_distribution():
    """4 sub-periods with 25/25/25/25 share → PASS."""
    counts = {"pre-2014": 50, "2014-2020": 50, "2020-2022": 50, "2022-2024": 50}
    res = p0_k8_preview(counts)
    assert res["ok"] is True
    assert res["max_share"] == 0.25


def test_p0_k8_preview_concentration_fail():
    """Single sub-period > 70% concentration → P0-K8 fail."""
    counts = {"pre-2014": 5, "2014-2020": 800, "2020-2022": 50, "2022-2024": 50}
    res = p0_k8_preview(counts)
    assert res["ok"] is False
    assert res["trigger"] == "P0-K8"


def test_phase_1_5_sign_stable_pass():
    """All sub-periods same sign + Sharpe drop < 50% → PASS."""
    full_sample = pd.DataFrame([
        {"horizon": 30, "mean_car": 0.012, "sharpe": 0.60},
        {"horizon": 60, "mean_car": 0.018, "sharpe": 0.70},
        {"horizon": 90, "mean_car": 0.022, "sharpe": 0.80},
    ])
    sub_results = pd.DataFrame([
        {"subperiod": "pre-2014",  "horizon": 30, "mean_car": 0.010, "sharpe": 0.55},
        {"subperiod": "pre-2014",  "horizon": 60, "mean_car": 0.014, "sharpe": 0.50},
        {"subperiod": "pre-2014",  "horizon": 90, "mean_car": 0.020, "sharpe": 0.55},
        {"subperiod": "2014-2020", "horizon": 30, "mean_car": 0.013, "sharpe": 0.65},
        {"subperiod": "2014-2020", "horizon": 60, "mean_car": 0.020, "sharpe": 0.75},
        {"subperiod": "2014-2020", "horizon": 90, "mean_car": 0.024, "sharpe": 0.80},
        {"subperiod": "2020-2022", "horizon": 30, "mean_car": 0.009, "sharpe": 0.45},
        {"subperiod": "2020-2022", "horizon": 60, "mean_car": 0.018, "sharpe": 0.65},
        {"subperiod": "2020-2022", "horizon": 90, "mean_car": 0.020, "sharpe": 0.70},
        {"subperiod": "2022-2024", "horizon": 30, "mean_car": 0.011, "sharpe": 0.55},
        {"subperiod": "2022-2024", "horizon": 60, "mean_car": 0.017, "sharpe": 0.60},
        {"subperiod": "2022-2024", "horizon": 90, "mean_car": 0.021, "sharpe": 0.70},
    ])
    res = phase_1_5_gate_k_check(full_sample, sub_results)
    assert res["pass"] is True
    assert res["trigger"] is None


def test_phase_1_5_covid_sign_flip_fires_p15_k1():
    """COVID office-WFH sub-period 안 opposite sign at 1+ horizon → P1.5-K1 fire."""
    full_sample = pd.DataFrame([
        {"horizon": 30, "mean_car": 0.012, "sharpe": 0.60},
        {"horizon": 60, "mean_car": 0.018, "sharpe": 0.70},
        {"horizon": 90, "mean_car": 0.022, "sharpe": 0.80},
    ])
    sub_results = pd.DataFrame([
        {"subperiod": "pre-2014",  "horizon": 30, "mean_car": 0.013, "sharpe": 0.60},
        {"subperiod": "pre-2014",  "horizon": 60, "mean_car": 0.018, "sharpe": 0.65},
        {"subperiod": "pre-2014",  "horizon": 90, "mean_car": 0.020, "sharpe": 0.70},
        {"subperiod": "2014-2020", "horizon": 30, "mean_car": 0.012, "sharpe": 0.60},
        {"subperiod": "2014-2020", "horizon": 60, "mean_car": 0.020, "sharpe": 0.70},
        {"subperiod": "2014-2020", "horizon": 90, "mean_car": 0.024, "sharpe": 0.75},
        # 2020-2022 COVID flips sign at 30d horizon — P1.5-K1
        {"subperiod": "2020-2022", "horizon": 30, "mean_car": -0.011, "sharpe": -0.50},
        {"subperiod": "2020-2022", "horizon": 60, "mean_car":  0.015, "sharpe":  0.55},
        {"subperiod": "2020-2022", "horizon": 90, "mean_car":  0.020, "sharpe":  0.65},
        {"subperiod": "2022-2024", "horizon": 30, "mean_car": 0.010, "sharpe": 0.55},
        {"subperiod": "2022-2024", "horizon": 60, "mean_car": 0.017, "sharpe": 0.60},
        {"subperiod": "2022-2024", "horizon": 90, "mean_car": 0.021, "sharpe": 0.70},
    ])
    res = phase_1_5_gate_k_check(full_sample, sub_results)
    assert res["pass"] is False
    assert res["trigger"] == "P1.5-K1"
    # COVID office-WFH 보고 의무
    assert any(d.get("subperiod") == "2020-2022" for d in res["sign_reversals"])


def test_phase_1_5_sharpe_drop_50pct_fires():
    """Sub-period Sharpe drop > 50% vs full sample at 1+ horizon → P1.5-K1."""
    full_sample = pd.DataFrame([
        {"horizon": 30, "mean_car": 0.012, "sharpe": 0.80},
        {"horizon": 60, "mean_car": 0.018, "sharpe": 0.80},
        {"horizon": 90, "mean_car": 0.022, "sharpe": 0.80},
    ])
    sub_results = pd.DataFrame([
        {"subperiod": "pre-2014",  "horizon": 30, "mean_car": 0.011, "sharpe": 0.70},
        {"subperiod": "pre-2014",  "horizon": 60, "mean_car": 0.018, "sharpe": 0.75},
        {"subperiod": "pre-2014",  "horizon": 90, "mean_car": 0.020, "sharpe": 0.78},
        {"subperiod": "2014-2020", "horizon": 30, "mean_car": 0.013, "sharpe": 0.75},
        {"subperiod": "2014-2020", "horizon": 60, "mean_car": 0.020, "sharpe": 0.85},
        {"subperiod": "2014-2020", "horizon": 90, "mean_car": 0.024, "sharpe": 0.90},
        # Sharpe drops from 0.80 → 0.20 at 30d (75% drop) — P1.5-K1
        {"subperiod": "2020-2022", "horizon": 30, "mean_car": 0.002, "sharpe": 0.20},
        {"subperiod": "2020-2022", "horizon": 60, "mean_car": 0.015, "sharpe": 0.55},
        {"subperiod": "2020-2022", "horizon": 90, "mean_car": 0.020, "sharpe": 0.70},
        {"subperiod": "2022-2024", "horizon": 30, "mean_car": 0.010, "sharpe": 0.65},
        {"subperiod": "2022-2024", "horizon": 60, "mean_car": 0.017, "sharpe": 0.70},
        {"subperiod": "2022-2024", "horizon": 90, "mean_car": 0.021, "sharpe": 0.75},
    ])
    res = phase_1_5_gate_k_check(full_sample, sub_results)
    assert res["pass"] is False
    assert res["trigger"] == "P1.5-K1"


def test_shift_sweep_basic():
    """Shift 1, 30, 90, 180 trading day decay sweep on synthetic alpha."""
    rng = np.random.default_rng(0)
    rows = []
    for i in range(200):
        rows.append({"event_id": i, "lag_0": 0.012 + rng.normal(0, 0.005)})
    events = pd.DataFrame(rows)
    # Simulate forward-window alphas at each shift
    shifted_alphas = {
        1: 0.012,
        30: 0.011,
        90: 0.009,
        180: 0.007,
    }
    sweep = shift_sweep(events, shifted_alphas=shifted_alphas)
    assert set(sweep.columns) >= {"shift_days", "alpha", "ratio"}


def test_gate_l_decision_pass():
    sweep = pd.DataFrame([
        {"shift_days": 1,   "alpha": 0.012, "ratio": 1.00},
        {"shift_days": 30,  "alpha": 0.011, "ratio": 0.92},
        {"shift_days": 90,  "alpha": 0.009, "ratio": 0.75},
        {"shift_days": 180, "alpha": 0.007, "ratio": 0.58},
    ])
    res = gate_l_decision(sweep)
    assert res["ok"] is True
    assert res["min_ratio_in_horizon"] >= SHIFT_SWEEP_RATIO_MIN


def test_gate_l_decision_fail():
    sweep = pd.DataFrame([
        {"shift_days": 1,   "alpha": 0.012, "ratio": 1.00},
        {"shift_days": 30,  "alpha": 0.003, "ratio": 0.25},
        {"shift_days": 90,  "alpha": 0.001, "ratio": 0.08},
        {"shift_days": 180, "alpha": 0.000, "ratio": 0.00},
    ])
    res = gate_l_decision(sweep)
    assert res["ok"] is False
    assert res["trigger"] == "P2-K3"
