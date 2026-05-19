"""Baseline-5-component factor model — verify signal is outside FF+MOM+REIT+FFO.

Frozen-two-layer escape mechanism §4: signal = baseline-外 component.
"""
from __future__ import annotations

import pandas as pd
import statsmodels.api as sm

FACTOR_BASELINE = ("mkt_rf", "smb", "hml", "rmw", "cma", "umd", "reit_caprate", "ffo_surprise")


def regress_signal_on_baseline(
    panel: pd.DataFrame,
    signal_col: str = "narrative_disagreement",
    factor_cols: tuple[str, ...] = FACTOR_BASELINE,
) -> dict:
    missing = [c for c in (signal_col, *factor_cols) if c not in panel.columns]
    if missing:
        return {"ok": False, "missing_cols": missing}
    df = panel.dropna(subset=[signal_col, *factor_cols])
    if len(df) < 30:
        return {"ok": False, "error": f"only {len(df)} obs, need ≥30"}
    X = sm.add_constant(df[list(factor_cols)])
    y = df[signal_col]
    fit = sm.OLS(y, X).fit()
    return {
        "ok": True,
        "alpha": float(fit.params["const"]),
        "alpha_t": float(fit.tvalues["const"]),
        "alpha_p": float(fit.pvalues["const"]),
        "r_squared": float(fit.rsquared),
        "n": int(len(df)),
        "factor_betas": {c: float(fit.params[c]) for c in factor_cols},
    }


__all__ = ["FACTOR_BASELINE", "regress_signal_on_baseline"]
