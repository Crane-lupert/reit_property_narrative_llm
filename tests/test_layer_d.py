"""Layer D tests — Net Sharpe + Gate M + Phase 2 decision."""
from __future__ import annotations

import pandas as pd

from reit_property_narrative_llm.layer_d import (
    NET_SHARPE_KILL_THRESHOLD,
    NET_SHARPE_LOCK_THRESHOLD,
    gate_m_cost_regime,
    net_sharpe,
    phase_2_layer_d_decision,
)


def test_net_sharpe_basic_positive():
    rng = pd.Series([0.005, 0.012, 0.008, -0.001, 0.015, 0.020, 0.010, 0.018])
    sh = net_sharpe(rng, horizon_days=60)
    assert sh != 0 and not pd.isna(sh)


def test_gate_m_pass():
    # gross alpha 300bp, cost ~215bp → ratio 1.4 fails, raise alpha to 600bp
    res_pass = gate_m_cost_regime(gross_alpha_bp=600.0)
    res_fail = gate_m_cost_regime(gross_alpha_bp=200.0)
    assert res_pass["ok"] is True
    assert res_pass["trigger"] is None
    assert res_fail["ok"] is False
    assert res_fail["trigger"] == "P2-K4"


def test_phase_2_decision_pass():
    sh = {30: 0.32, 60: 0.40, 90: 0.28}
    res = phase_2_layer_d_decision(sh)
    assert res["phase_2_pass"] is True
    assert res["max_net_sharpe"] == 0.40
    assert res["trigger"] is None


def test_phase_2_decision_kill_p2_k1():
    """All horizons under kill threshold → P2-K1."""
    sh = {30: 0.10, 60: 0.05, 90: -0.02}
    res = phase_2_layer_d_decision(sh)
    assert res["phase_2_pass"] is False
    assert res["all_below_kill"] is True
    assert res["trigger"] == "P2-K1"


def test_thresholds_match_lock():
    assert NET_SHARPE_LOCK_THRESHOLD == 0.30
    assert NET_SHARPE_KILL_THRESHOLD == 0.20
