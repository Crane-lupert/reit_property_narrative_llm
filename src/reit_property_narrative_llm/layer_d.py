"""Layer D — L/S decile tradability + cost-adjusted Sharpe + Gate K/L/M reconfirm.

PASS conditions (LAYER A LOCKED):
- Net Sharpe ≥ 0.30 at ≥ 1 horizon
- Gate K Phase 2 PASS / Gate L PASS / Gate M PASS / Walk-forward ≥ 3/5

Fail triggers: P2-K1/K2/K3/K4/K6.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

NET_SHARPE_LOCK_THRESHOLD = 0.30
NET_SHARPE_KILL_THRESHOLD = 0.20

COST_BID_ASK_BP = 30.0
COST_MARKET_IMPACT_BP = 4.0
COST_BORROW_ANNUAL_BP = 75.0
COST_HEDGE_SLEEVE_BP_ROUNDTRIP = 5.0

GATE_M_RATIO_MIN = 2.0


def _annualized_cost_bp(rebalances_per_year: float = 4.0) -> float:
    roundtrip_bp = COST_BID_ASK_BP + COST_MARKET_IMPACT_BP + COST_HEDGE_SLEEVE_BP_ROUNDTRIP
    return rebalances_per_year * roundtrip_bp + COST_BORROW_ANNUAL_BP


def net_sharpe(returns: pd.Series, horizon_days: int) -> float:
    r = returns.dropna()
    if len(r) < 4:
        return float("nan")
    mu = float(r.mean())
    sigma = float(r.std(ddof=1))
    if sigma == 0:
        return float("nan")
    periods_per_year = 252 / max(horizon_days, 1)
    mu_annual = mu * periods_per_year
    sigma_annual = sigma * np.sqrt(periods_per_year)
    cost_annual = _annualized_cost_bp() / 10_000.0
    return float((mu_annual - cost_annual) / sigma_annual)


def gate_m_cost_regime(gross_alpha_bp: float, annual_cost_bp: float | None = None) -> dict:
    cost = annual_cost_bp if annual_cost_bp is not None else _annualized_cost_bp()
    if cost <= 0:
        return {"ok": False, "trigger": "P2-K4", "ratio": None}
    ratio = gross_alpha_bp / cost
    ok = ratio >= GATE_M_RATIO_MIN
    return {
        "ok": ok,
        "ratio": ratio,
        "min_required": GATE_M_RATIO_MIN,
        "trigger": None if ok else "P2-K4",
    }


def phase_2_layer_d_decision(net_sharpes: dict[int, float]) -> dict:
    if not net_sharpes:
        return {"phase_2_pass": False, "trigger": "P2-K1", "max_net_sharpe": None}
    max_sh = max(net_sharpes.values())
    all_under_kill = all(s < NET_SHARPE_KILL_THRESHOLD for s in net_sharpes.values())
    pass_layer_d = max_sh >= NET_SHARPE_LOCK_THRESHOLD
    return {
        "phase_2_pass": pass_layer_d,
        "max_net_sharpe": max_sh,
        "lock_threshold": NET_SHARPE_LOCK_THRESHOLD,
        "kill_threshold": NET_SHARPE_KILL_THRESHOLD,
        "all_below_kill": all_under_kill,
        "trigger": "P2-K1" if all_under_kill else (None if pass_layer_d else "frozen-two-layer"),
    }


__all__ = [
    "COST_BID_ASK_BP",
    "COST_BORROW_ANNUAL_BP",
    "COST_HEDGE_SLEEVE_BP_ROUNDTRIP",
    "COST_MARKET_IMPACT_BP",
    "GATE_M_RATIO_MIN",
    "NET_SHARPE_KILL_THRESHOLD",
    "NET_SHARPE_LOCK_THRESHOLD",
    "gate_m_cost_regime",
    "net_sharpe",
    "phase_2_layer_d_decision",
]
