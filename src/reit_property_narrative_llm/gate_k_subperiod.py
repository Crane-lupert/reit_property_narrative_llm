"""Gate K — sub-period sign-stability check (B2 Lock 5 Phase 1.5 first-class).

Sub-period boundaries (launch §0.5):
- 2014-01-01 (post-Dodd-Frank / pre-REIT-surge)
- 2020-03-01 **COVID office-WFH shock + data-center surge onset (특별 주의)**
- 2022-01-01 (high-rates compression era)

→ 4 sub-periods: pre-2014 / 2014-2020 / 2020-2022 / 2022-2024

P0-K8 preview (Phase 0 EOD): single sub-period > 70% concentrated → scope reduce.

P1.5-K1 (Phase 1.5 first-class):
- Sub-period sign reversal at 3 horizons (30/60/90d) vs full sample → fire
- Sharpe drop > 50% vs full sample → fire
- Phase 2 진입 X — frozen-two-layer mechanical fire
"""
from __future__ import annotations

import pandas as pd

SUBPERIOD_BOUNDS: tuple[str, ...] = ("2014-01-01", "2020-03-01", "2022-01-01")
COVID_OFFICE_WFH_BOUND = "2020-03-01"

CONCENTRATION_LIMIT = 0.70
SHARPE_DROP_LIMIT = 0.50


def assign_subperiod(dates: pd.Series) -> pd.Series:
    ts = pd.to_datetime(dates)
    bounds = [pd.Timestamp(b) for b in SUBPERIOD_BOUNDS]

    def _bucket(d):
        if pd.isna(d):
            return None
        if d < bounds[0]:
            return "pre-2014"
        if d < bounds[1]:
            return "2014-2020"
        if d < bounds[2]:
            return "2020-2022"
        return "2022-2024"
    return ts.apply(_bucket)


def p0_k8_preview(subperiod_counts: dict[str, int]) -> dict:
    total = sum(subperiod_counts.values())
    if total == 0:
        return {"ok": False, "max_share": None, "trigger": "P0-K3", "subperiod_counts": subperiod_counts}
    shares = {k: v / total for k, v in subperiod_counts.items()}
    max_share = max(shares.values())
    over_limit = max_share > CONCENTRATION_LIMIT
    return {
        "ok": not over_limit,
        "max_share": max_share,
        "shares": shares,
        "subperiod_counts": subperiod_counts,
        "trigger": "P0-K8" if over_limit else None,
    }


def phase_1_5_gate_k_check(
    full_sample: pd.DataFrame,
    sub_results: pd.DataFrame,
) -> dict:
    sign_reversals: list[dict] = []
    sharpe_drops: list[dict] = []

    full_by_h = full_sample.set_index("horizon")[["mean_car", "sharpe"]].to_dict("index")

    for _, row in sub_results.iterrows():
        h = row["horizon"]
        if h not in full_by_h:
            continue
        ref = full_by_h[h]
        ref_car = float(ref["mean_car"])
        ref_sh = float(ref["sharpe"])
        sub_car = float(row["mean_car"])
        sub_sh = float(row["sharpe"])

        if ref_car != 0 and ((ref_car > 0 and sub_car < 0) or (ref_car < 0 and sub_car > 0)):
            sign_reversals.append({
                "subperiod": row["subperiod"],
                "horizon": h,
                "full_mean_car": ref_car,
                "sub_mean_car": sub_car,
                "is_covid_office_wfh": row["subperiod"] == "2020-2022",
            })
        if ref_sh != 0:
            drop_frac = (ref_sh - sub_sh) / abs(ref_sh)
            if drop_frac > SHARPE_DROP_LIMIT:
                sharpe_drops.append({
                    "subperiod": row["subperiod"],
                    "horizon": h,
                    "full_sharpe": ref_sh,
                    "sub_sharpe": sub_sh,
                    "drop_frac": drop_frac,
                })

    fired = bool(sign_reversals) or bool(sharpe_drops)
    return {
        "pass": not fired,
        "sign_reversals": sign_reversals,
        "sharpe_drops": sharpe_drops,
        "trigger": "P1.5-K1" if fired else None,
        "covid_office_wfh_flagged": any(
            d.get("subperiod") == "2020-2022" for d in sign_reversals + sharpe_drops
        ),
    }


__all__ = [
    "CONCENTRATION_LIMIT",
    "COVID_OFFICE_WFH_BOUND",
    "SHARPE_DROP_LIMIT",
    "SUBPERIOD_BOUNDS",
    "assign_subperiod",
    "p0_k8_preview",
    "phase_1_5_gate_k_check",
]
