"""Layer A — Bonferroni-24 cell t-test + F-test heterogeneity (TDD-first).

Per-cell H_0: μ_CAR = 0. Statistic: one-sample t = mean / (std/sqrt(n)).
Bonferroni-24 critical |t|: t.ppf(1 - 0.05/(2*24), df).

Phase 1 PASS: ≥ 6 cells with |t| ≥ critical_t.

B2 Lock 6 warning: Phase 1 PASS 단독 success 선언 금지 — Phase 1.5 Gate K
+ Phase 2 Layer D 가 the test.
"""
from __future__ import annotations

import logging

import numpy as np
import pandas as pd
import scipy.stats as st

logger = logging.getLogger(__name__)

BONFERRONI_K = 24
ALPHA = 0.05
PASS_MIN_CELLS = 6

B2_LOCK6_WARNING = (
    "B2 Lock 6: Phase 1 PASS 단독 success 선언 금지. Clustered REIT firm-quarter "
    "events 가 statistically inflated 가능. Phase 1.5 Gate K + Phase 2 Layer D 검증 의무."
)


def _one_sample_t(values: np.ndarray) -> tuple[float, float, int]:
    n = int(len(values))
    if n < 2:
        return (np.nan, np.nan, max(n - 1, 0))
    mean = float(np.mean(values))
    std = float(np.std(values, ddof=1))
    if std == 0 or not np.isfinite(std):
        return (np.nan, np.nan, n - 1)
    t = mean / (std / np.sqrt(n))
    df = n - 1
    p = 2.0 * (1.0 - st.t.cdf(abs(t), df=df))
    return (float(t), float(p), df)


def _bonferroni_critical_t(df: int, k: int = BONFERRONI_K, alpha: float = ALPHA) -> float:
    return float(st.t.ppf(1.0 - (alpha / k) / 2.0, df=df))


def run_bonferroni_24_cell_ttest(
    cells: pd.DataFrame,
    k: int = BONFERRONI_K,
    alpha: float = ALPHA,
) -> pd.DataFrame:
    """Per-cell t-test + Bonferroni-k significance.

    Required columns: property_type, tone_direction, horizon, car.
    """
    rows = []
    for (ptype, direction, hor), g in cells.groupby(
        ["property_type", "tone_direction", "horizon"], sort=False
    ):
        values = g["car"].to_numpy()
        t, p, df = _one_sample_t(values)
        crit = _bonferroni_critical_t(df, k=k, alpha=alpha) if df >= 1 else np.nan
        passes = bool(np.isfinite(t) and np.isfinite(crit) and abs(t) >= crit)
        rows.append({
            "property_type": ptype,
            "tone_direction": direction,
            "horizon": hor,
            "n": int(len(values)),
            "mean_car": float(np.mean(values)) if len(values) else np.nan,
            "t_stat": t,
            "df": df,
            "p_value": p,
            "critical_t_bonferroni": crit,
            "abs_t_passes_bonferroni": passes,
        })
    return pd.DataFrame(rows).sort_values(
        ["horizon", "property_type", "tone_direction"]
    ).reset_index(drop=True)


def layer_a_phase1_decision(result: pd.DataFrame, min_pass: int = PASS_MIN_CELLS) -> dict:
    n_pass = int(result["abs_t_passes_bonferroni"].sum())
    out = {
        "n_pass_cells": n_pass,
        "min_required": min_pass,
        "phase_1_pass": n_pass >= min_pass,
        "b2_lock6_warning": B2_LOCK6_WARNING if n_pass >= min_pass else None,
        "trigger": None if n_pass >= min_pass else "P1-K1",
    }
    if out["phase_1_pass"]:
        logger.warning(B2_LOCK6_WARNING)
    return out


def f_test_heterogeneity(cells: pd.DataFrame) -> pd.DataFrame:
    """Per-horizon one-way ANOVA across (property_type × direction) cells."""
    rows = []
    for hor, hor_grp in cells.groupby("horizon", sort=False):
        groups = [
            g["car"].to_numpy()
            for _, g in hor_grp.groupby(["property_type", "tone_direction"], sort=False)
        ]
        groups = [arr for arr in groups if len(arr) >= 2]
        if len(groups) < 2:
            rows.append({"horizon": hor, "f_stat": np.nan, "p_value": np.nan, "n_groups": len(groups)})
            continue
        f, p = st.f_oneway(*groups)
        rows.append({"horizon": hor, "f_stat": float(f), "p_value": float(p), "n_groups": len(groups)})
    return pd.DataFrame(rows)


__all__ = [
    "ALPHA",
    "B2_LOCK6_WARNING",
    "BONFERRONI_K",
    "PASS_MIN_CELLS",
    "f_test_heterogeneity",
    "layer_a_phase1_decision",
    "run_bonferroni_24_cell_ttest",
]
