"""Walk-forward 5-fold CV — P2-K6 gate.

Folds: 2010-2012 / 2012-2015 / 2015-2018 / 2018-2021 / 2021-2024.
PASS: ≥ 3/5 folds positive net Sharpe.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

WF_FOLDS_DEFAULT: tuple[tuple[str, str], ...] = (
    ("2010-01-01", "2012-12-31"),
    ("2012-01-01", "2015-12-31"),
    ("2015-01-01", "2018-12-31"),
    ("2018-01-01", "2021-12-31"),
    ("2021-01-01", "2024-12-31"),
)
WF_PASS_MIN = 3


@dataclass
class FoldResult:
    fold_idx: int
    start: str
    end: str
    n_events: int
    net_sharpe: float
    positive: bool


def run_walk_forward(
    panel: pd.DataFrame,
    sharpe_fn,
    folds: tuple[tuple[str, str], ...] = WF_FOLDS_DEFAULT,
    horizon_days: int = 60,
) -> pd.DataFrame:
    work = panel.copy()
    work["filing_date"] = pd.to_datetime(work["filing_date"])
    out = []
    for i, (s, e) in enumerate(folds):
        sub = work[(work["filing_date"] >= pd.Timestamp(s)) & (work["filing_date"] <= pd.Timestamp(e))]
        if len(sub) < 4:
            out.append(FoldResult(i, s, e, len(sub), float("nan"), False))
            continue
        sh = float(sharpe_fn(sub, horizon_days))
        out.append(FoldResult(i, s, e, len(sub), sh, sh > 0))
    return pd.DataFrame([r.__dict__ for r in out])


def walk_forward_decision(fold_results: pd.DataFrame, pass_min: int = WF_PASS_MIN) -> dict:
    n_pos = int(fold_results["positive"].sum())
    ok = n_pos >= pass_min
    return {
        "ok": ok,
        "n_positive_folds": n_pos,
        "n_folds": int(len(fold_results)),
        "pass_min": pass_min,
        "trigger": None if ok else "P2-K6",
    }


__all__ = [
    "FoldResult",
    "WF_FOLDS_DEFAULT",
    "WF_PASS_MIN",
    "run_walk_forward",
    "walk_forward_decision",
]
