"""Phase 2 — Layer D tradability + Gate K/L/M + Walk-forward CV.

Conditional: Phase 1.5 PASS (Gate K sub-period stability).

Outcomes:
- LAYER A LOCKED: ≥ 6 Bonferroni cells, Net Sharpe ≥ 0.30, Gate K/L/M PASS, WF ≥ 3/5
- frozen-two-layer: any P2-K trigger fires
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from reit_property_narrative_llm.gate_l_shift_sweep import gate_l_decision, shift_sweep
from reit_property_narrative_llm.layer_d import (
    gate_m_cost_regime,
    net_sharpe,
    phase_2_layer_d_decision,
)
from reit_property_narrative_llm.walk_forward import (
    run_walk_forward,
    walk_forward_decision,
)

AUDIT_OUT = Path("<internal>/reit_property_narrative_llm/audits") / "phase_2_eod.json"


def _sharpe_fn(panel: pd.DataFrame, horizon_days: int) -> float:
    return net_sharpe(panel["car"], horizon_days=horizon_days)


def main() -> int:
    panel_path = Path("<internal>/reit_property_narrative_llm/data/checkpoints/event_panel.parquet")
    if not panel_path.exists():
        print(f"DEFER: missing {panel_path}.")
        return 0
    panel = pd.read_parquet(panel_path)

    sharpes = {h: _sharpe_fn(panel[panel["horizon"] == h], h) for h in (30, 60, 90)}
    layer_d_dec = phase_2_layer_d_decision(sharpes)

    # Gate L sweep (engine-agnostic; assumes upstream computed shifted alphas)
    shifted_alphas_path = Path("<internal>/reit_property_narrative_llm/data/checkpoints/shifted_alphas.json")
    if shifted_alphas_path.exists():
        shifted_alphas = {int(k): float(v) for k, v in json.loads(shifted_alphas_path.read_text()).items()}
        sweep = shift_sweep(panel, shifted_alphas)
        gate_l = gate_l_decision(sweep)
    else:
        gate_l = {"ok": None, "note": "shifted_alphas.json missing — engine deferred"}

    gate_m = gate_m_cost_regime(gross_alpha_bp=float(panel.get("gross_alpha_bp", pd.Series([0.0])).mean()))

    folds = run_walk_forward(panel, _sharpe_fn, horizon_days=60)
    wf = walk_forward_decision(folds)

    out = {
        "phase": "Phase 2 EOD",
        "net_sharpes": sharpes,
        "layer_d_decision": layer_d_dec,
        "gate_l": gate_l,
        "gate_m": gate_m,
        "walk_forward": wf,
    }
    AUDIT_OUT.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_OUT.write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print(json.dumps(out, indent=2, default=str))

    triggers = [
        d.get("trigger") for d in (layer_d_dec, gate_l, gate_m, wf)
        if isinstance(d, dict) and d.get("trigger")
    ]
    if triggers:
        print(f"MECHANICAL: Phase 2 triggers fired → {triggers} → frozen-two-layer")
        return 1
    print("LAYER A candidate — confirm all gates PASS before LAYER_A_LOCKED commit.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
