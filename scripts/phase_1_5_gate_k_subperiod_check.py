"""Phase 1.5 — DEDICATED B2 Lock 5 first-class Gate K sub-period check.

Mandatory PRE-Phase-2 gate. Fail (P1.5-K1) → frozen-two-layer mechanical fire,
Phase 2 진입 X.

특별 주의: COVID 2020 office-WFH shock 가 office property-type sign flip
가능성 매우 큼.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from reit_property_narrative_llm.gate_k_subperiod import (
    assign_subperiod,
    phase_1_5_gate_k_check,
)

AUDIT_OUT = Path("<internal>/reit_property_narrative_llm/audits") / "phase_1_5_gate_k.json"


def main() -> int:
    full_path = Path("<internal>/reit_property_narrative_llm/data/checkpoints/full_sample_summary.parquet")
    sub_path = Path("<internal>/reit_property_narrative_llm/data/checkpoints/subperiod_summary.parquet")
    if not (full_path.exists() and sub_path.exists()):
        print(f"DEFER: missing {full_path} or {sub_path}.")
        return 0
    full = pd.read_parquet(full_path)
    sub = pd.read_parquet(sub_path)

    res = phase_1_5_gate_k_check(full, sub)
    out = {
        "phase": "Phase 1.5 EOD — B2 Lock 5 DEDICATED",
        "gate_k_decision": res,
        "covid_office_wfh_special_note": (
            "COVID 2020 office-WFH shock 가 office property-type sign flip "
            "가능성 매우 큼 — paper §methodology 보고 의무."
        ),
    }
    AUDIT_OUT.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_OUT.write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print(json.dumps(out, indent=2, default=str))
    if res["trigger"] == "P1.5-K1":
        print("MECHANICAL: P1.5-K1 sub-period sign reversal → frozen-two-layer (Phase 2 진입 X)")
        if res.get("covid_office_wfh_flagged"):
            print("  ⚠ COVID office-WFH sub-period 안 reversal — paper 보고 의무")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
