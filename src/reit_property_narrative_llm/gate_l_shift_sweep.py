"""Gate L — lookahead shift sweep (Pitfall 2 lock).

Sweep alpha at shifts 1 → 180 trading days. PASS: min ratio within horizon
≥ 0.50. Fail → P2-K3 frozen-two-layer.
"""
from __future__ import annotations

import pandas as pd

SHIFT_DAYS_MAX = 180
SHIFT_SWEEP_RATIO_MIN = 0.50


def shift_sweep(events: pd.DataFrame, shifted_alphas: dict[int, float]) -> pd.DataFrame:
    if not shifted_alphas:
        return pd.DataFrame(columns=["shift_days", "alpha", "ratio"])
    baseline = float(shifted_alphas[min(shifted_alphas)])
    rows = []
    for d, a in sorted(shifted_alphas.items()):
        ratio = (a / baseline) if baseline != 0 else float("nan")
        rows.append({"shift_days": int(d), "alpha": float(a), "ratio": float(ratio)})
    return pd.DataFrame(rows)


def gate_l_decision(sweep: pd.DataFrame, ratio_min: float = SHIFT_SWEEP_RATIO_MIN) -> dict:
    within = sweep[sweep["shift_days"] <= SHIFT_DAYS_MAX]
    if len(within) == 0:
        return {"ok": False, "trigger": "P2-K3", "min_ratio_in_horizon": None}
    min_ratio = float(within["ratio"].min())
    ok = min_ratio >= ratio_min
    return {
        "ok": ok,
        "min_ratio_in_horizon": min_ratio,
        "ratio_min_required": ratio_min,
        "trigger": None if ok else "P2-K3",
    }


__all__ = [
    "SHIFT_DAYS_MAX",
    "SHIFT_SWEEP_RATIO_MIN",
    "gate_l_decision",
    "shift_sweep",
]
