"""Phase 0 Day 1 — pair sufficiency check orchestrator.

P0-K1 + P0-K1b + recovery path (10pp → 5pp → 8→4 aggregation) wiring.

Run via `python scripts/phase_0_day1_pair_sufficiency.py` after Day 1 (c) LLM
property-type pilot writes data/checkpoints/property_type_pilot.parquet.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from reit_property_narrative_llm.pair_sufficiency_check import (
    PAIR_MIN_COUNT,
    SHIFT_THRESHOLD_DEFAULT_PP,
    SHIFT_THRESHOLD_RELAXED_PP,
    TUPLE_MIN_COUNT,
    aggregate_property_types_8_to_4,
    count_observable_car_tuples,
    count_shift_event_pairs,
    pair_sufficiency_full,
)

DATA_ROOT = Path("<internal>/reit_property_narrative_llm/data")
CHECKPOINTS = DATA_ROOT / "checkpoints"
AUDIT_OUT = Path("<internal>/reit_property_narrative_llm/audits") / "phase_0_day1_pair_sufficiency.json"


def _try_count_pairs(panel: pd.DataFrame) -> dict:
    """Round 1: 10pp threshold + 8-class.
    Round 2: 5pp threshold + 8-class.
    Round 3: 5pp threshold + 4-class aggregated.
    """
    rounds = []
    n_pair, audit = count_shift_event_pairs(panel, threshold_pp=SHIFT_THRESHOLD_DEFAULT_PP, return_audit=True)
    rounds.append({"round": 1, "threshold_pp": SHIFT_THRESHOLD_DEFAULT_PP, "classes": "8-class", "n_pair": n_pair, "audit": audit})
    if n_pair >= PAIR_MIN_COUNT:
        return {"chosen_round": 1, "n_pair_final": n_pair, "rounds": rounds}

    n_pair, audit = count_shift_event_pairs(panel, threshold_pp=SHIFT_THRESHOLD_RELAXED_PP, return_audit=True)
    rounds.append({"round": 2, "threshold_pp": SHIFT_THRESHOLD_RELAXED_PP, "classes": "8-class", "n_pair": n_pair, "audit": audit})
    if n_pair >= PAIR_MIN_COUNT:
        return {"chosen_round": 2, "n_pair_final": n_pair, "rounds": rounds}

    panel4 = panel.copy()
    panel4["property_type"] = aggregate_property_types_8_to_4(panel4["property_type"])
    panel4 = panel4.groupby(["cik", "fiscal_quarter", "property_type"], as_index=False).agg(exposure=("exposure", "sum"))
    n_pair, audit = count_shift_event_pairs(panel4, threshold_pp=SHIFT_THRESHOLD_RELAXED_PP, return_audit=True)
    rounds.append({"round": 3, "threshold_pp": SHIFT_THRESHOLD_RELAXED_PP, "classes": "4-class", "n_pair": n_pair, "audit": audit})
    return {"chosen_round": 3, "n_pair_final": n_pair, "rounds": rounds}


def main() -> int:
    panel_path = CHECKPOINTS / "property_type_panel.parquet"
    tuples_path = CHECKPOINTS / "observable_car_tuples.parquet"
    if not panel_path.exists() or not tuples_path.exists():
        print(f"DEFER: required checkpoints missing ({panel_path} or {tuples_path}). "
              f"Run scripts/phase_0_extraction_pilot.py first.")
        return 0

    panel = pd.read_parquet(panel_path)
    tuples_df = pd.read_parquet(tuples_path)

    pair_rounds = _try_count_pairs(panel)
    n_pair = pair_rounds["n_pair_final"]
    n_tuple = count_observable_car_tuples(tuples_df)
    decision = pair_sufficiency_full(pair_count=n_pair, tuple_count=n_tuple)

    out = {
        "phase": "Phase 0 Day 1",
        "n_pair_final": n_pair,
        "n_tuple": n_tuple,
        "pair_rounds": pair_rounds["rounds"],
        "chosen_round": pair_rounds["chosen_round"],
        "p0_k1_min": PAIR_MIN_COUNT,
        "p0_k1b_min": TUPLE_MIN_COUNT,
        "decision": decision,
    }
    AUDIT_OUT.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_OUT.write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print(json.dumps(out, indent=2, default=str))
    if not decision["pass"]:
        print(f"MECHANICAL KILL — triggers: {decision['triggers']}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
