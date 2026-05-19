"""Walk-forward 5-fold tests — P2-K6 gate."""
from __future__ import annotations

import numpy as np
import pandas as pd

from reit_property_narrative_llm.walk_forward import (
    WF_FOLDS_DEFAULT,
    WF_PASS_MIN,
    run_walk_forward,
    walk_forward_decision,
)


def _sharpe_const(value):
    def _fn(_panel, _horizon):
        return value
    return _fn


def _panel():
    rng = np.random.default_rng(0)
    dates = pd.date_range("2010-01-01", "2024-12-31", freq="60D")
    rows = []
    for d in dates:
        for _ in range(5):
            rows.append({"filing_date": d, "car": rng.normal(0.005, 0.02)})
    return pd.DataFrame(rows)


def test_walk_forward_runs_5_folds():
    res = run_walk_forward(_panel(), _sharpe_const(0.3))
    assert len(res) == len(WF_FOLDS_DEFAULT)


def test_walk_forward_decision_pass():
    res = run_walk_forward(_panel(), _sharpe_const(0.35))
    dec = walk_forward_decision(res)
    assert dec["ok"] is True
    assert dec["n_positive_folds"] == 5


def test_walk_forward_decision_fail_below_min():
    """Only 2/5 folds positive → P2-K6."""
    folds = pd.DataFrame([
        {"fold_idx": 0, "net_sharpe":  0.35, "positive": True},
        {"fold_idx": 1, "net_sharpe": -0.10, "positive": False},
        {"fold_idx": 2, "net_sharpe": -0.20, "positive": False},
        {"fold_idx": 3, "net_sharpe":  0.10, "positive": True},
        {"fold_idx": 4, "net_sharpe": -0.05, "positive": False},
    ])
    dec = walk_forward_decision(folds)
    assert dec["ok"] is False
    assert dec["trigger"] == "P2-K6"
    assert dec["pass_min"] == WF_PASS_MIN
