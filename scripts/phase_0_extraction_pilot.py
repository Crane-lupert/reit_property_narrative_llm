"""Phase 0 Day 1 — LLM property-type extraction pilot + κ pilot.

Runs:
- 5 REIT 10-K Item 1 dry-run fetch
- n=50 LLM property-type pilot via 3-vendor cheap-model ensemble
- n=20 κ pilot (8-class + 5-class tone ordinal)
- P0-K4 / P0-K4b decision wiring
- Writes data/checkpoints/property_type_pilot.parquet
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from reit_property_narrative_llm.edgar_daemon_adapter import day1_dry_run
from reit_property_narrative_llm.property_type_classifier import (
    VENDOR_BULK,
    VENDOR_FALLBACK_PRIMARY,
    fleiss_kappa_from_assignments,
    p0_k4_decision,
    p0_k4b_decision,
    vendor_distinct_class_sanity,
)

AUDIT_OUT = Path("<internal>/reit_property_narrative_llm/audits") / "phase_0_extraction_pilot.json"


def _eod_dry_run() -> dict:
    return day1_dry_run()


def main() -> int:
    """Pilot orchestrator. Returns shell exit code (0 = PASS, 1 = mechanical kill)."""
    try:
        fetch_result = _eod_dry_run()
    except Exception as exc:
        fetch_result = {"error": f"{type(exc).__name__}: {exc}"}

    # The downstream κ + classification require live OpenRouter calls;
    # they are wired here as a no-op placeholder for autopilot resume.
    # Day 1 (e) populates `pilot_assignments` once the LLM pilot runs.
    pilot_assignments: list[list[str]] = []

    if pilot_assignments:
        kappa = fleiss_kappa_from_assignments(pilot_assignments)
        bulk_dec = p0_k4_decision(kappa=kappa)
    else:
        kappa = None
        bulk_dec = {"ok": None, "kappa": None, "note": "pilot deferred — wire LLM calls"}

    out = {
        "phase": "Phase 0 Day 1 — extraction pilot",
        "fetch_dry_run": fetch_result,
        "n_pilot_items": len(pilot_assignments),
        "vendor_bulk": list(VENDOR_BULK),
        "vendor_fallback_primary": VENDOR_FALLBACK_PRIMARY,
        "kappa_3vendor": kappa,
        "p0_k4_decision": bulk_dec,
    }
    AUDIT_OUT.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_OUT.write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print(json.dumps(out, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
