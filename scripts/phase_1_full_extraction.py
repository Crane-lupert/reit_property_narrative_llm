"""Phase 1 — Full sample 3-vendor cheap-model ensemble extraction.

Conditional inputs:
- Phase 0 PASS (n_pair ≥ 200, n_tuple ≥ 1500, κ ≥ 0.60 OR Qwen fallback κ ≥ 0.65)
- All 5 WRDS schemas USAGE PASS

Budget: ≤ $10 (Phase 1 cap). $15 total hard kill.

Heartbeat: 3h interval mailbox notify (LT-2).
"""
from __future__ import annotations

import json
from pathlib import Path

from reit_property_narrative_llm.cell_construction import build_cell_panel, minority_n_check
from reit_property_narrative_llm.layer_a import (
    f_test_heterogeneity,
    layer_a_phase1_decision,
    run_bonferroni_24_cell_ttest,
)

AUDIT_OUT = Path("<internal>/reit_property_narrative_llm/audits") / "phase_1_eod.json"


def main() -> int:
    # Wire-up only — actual LLM batch happens in dedicated runner.
    # This script consumes data/checkpoints/event_panel.parquet (output of LLM
    # batch + CAR engine) and runs Layer A.
    import pandas as pd
    panel_path = Path("<internal>/reit_property_narrative_llm/data/checkpoints/event_panel.parquet")
    if not panel_path.exists():
        print(f"DEFER: missing {panel_path}. Run full LLM extraction first.")
        return 0
    panel = pd.read_parquet(panel_path)

    cells, audit = build_cell_panel(panel, return_audit=True)
    cell_min = minority_n_check(cells)
    bonf = run_bonferroni_24_cell_ttest(cells)
    decision = layer_a_phase1_decision(bonf)
    fhet = f_test_heterogeneity(cells)

    out = {
        "phase": "Phase 1 EOD",
        "cell_audit": audit,
        "minority_n_check": cell_min,
        "bonferroni_table": bonf.to_dict("records"),
        "f_test_heterogeneity": fhet.to_dict("records"),
        "layer_a_decision": decision,
    }
    AUDIT_OUT.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_OUT.write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print(json.dumps(out, indent=2, default=str))
    if decision["trigger"] == "P1-K1":
        print("MECHANICAL: Phase 1 fail → frozen-two-layer close")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
