"""Day 1 OBLIGATORY (c) — 3-vendor cheap-model property-type pilot n=50.

Input: data/checkpoints/property_pilot_units.parquet  (10 REITs × 5 filings = 50 units)
Output:
- data/checkpoints/property_type_pilot.parquet  (50 × 3 = 150 classification rows)
- audits/phase_0_n50_pilot.json (summary)
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import pandas as pd

_COORD = Path(os.environ.get("PORTFOLIO_COORD_ROOT", "<internal>/portfolio-coordination"))
sys.path.insert(0, str(_COORD / "shared-utils"))
from dotenv import load_dotenv
load_dotenv(_COORD / ".env")

from shared_utils.openrouter_client import OpenRouterClient  # noqa: E402

from reit_property_narrative_llm.property_type_classifier import (  # noqa: E402
    CLASSES_8,
    VENDOR_BULK,
    _extract_text_from_response,
    _parse_label,
)


PROMPT = """You classify a REIT firm's PRIMARY property type into ONE of 8 categories:
- office: corporate office buildings
- industrial: warehouses, logistics, distribution
- retail: shopping centers, malls, free-standing stores
- apartment: multi-family residential
- healthcare: medical office, senior housing, hospital
- data center: server colocation facilities
- hotel: hospitality, lodging
- self-storage: individual storage units

Read the excerpt from the REIT's 10-K Item 1 Business section below. Reply with ONLY the
single category label (lowercase) for the firm's DOMINANT property type.

Firm name: {company}
Filing date: {date}

10-K Item 1 excerpt:
\"\"\"{chunk}\"\"\"

Category label:"""


def main() -> int:
    pilot = pd.read_parquet("<internal>/reit_property_narrative_llm/data/checkpoints/property_pilot_units.parquet")
    print(f"Loaded {len(pilot)} pilot units")
    client = OpenRouterClient(project="reit_property_narrative_llm")

    rows = []
    t0 = time.time()
    for i, unit in pilot.iterrows():
        prompt = PROMPT.format(
            company=unit["company_name"],
            date=unit["filing_date"],
            chunk=unit["chunk_text"][:4500],
        )
        for vendor in VENDOR_BULK:
            try:
                resp = client.complete(model=vendor, prompt=prompt, max_tokens=8, temperature=0.0)
                text = _extract_text_from_response(resp)
                label = _parse_label(text)
                ok = label is not None
                usage = resp.get("usage", {}) if isinstance(resp, dict) else {}
                cost = float(resp.get("cost_usd", 0.0)) if isinstance(resp, dict) else 0.0
            except Exception as exc:
                text, label, ok, cost, usage = f"ERROR: {exc}", None, False, 0.0, {}
            rows.append({
                "unit_idx": int(i),
                "cik": unit["cik"],
                "company_name": unit["company_name"],
                "filing_date": unit["filing_date"],
                "vendor": vendor,
                "raw_response": text[:80],
                "label": label or "(unparsed)",
                "ok": ok,
                "prompt_tokens": usage.get("prompt_tokens", 0),
                "completion_tokens": usage.get("completion_tokens", 0),
                "cost_usd": cost,
            })
        if (i + 1) % 5 == 0:
            elapsed = time.time() - t0
            spent = sum(r["cost_usd"] for r in rows)
            print(f"  progress: {i+1}/{len(pilot)} units, elapsed {elapsed:.0f}s, spent ${spent:.4f}")

    df = pd.DataFrame(rows)
    df.to_parquet("<internal>/reit_property_narrative_llm/data/checkpoints/property_type_pilot.parquet", index=False)
    print(f"\nSaved {len(df)} classification rows")

    # Summary
    summary = {
        "n_units": int(pilot.shape[0]),
        "n_classification_rows": int(len(df)),
        "n_ok": int(df["ok"].sum()),
        "n_failed": int((~df["ok"]).sum()),
        "yield_pct": float(df["ok"].mean() * 100),
        "total_cost_usd": float(df["cost_usd"].sum()),
        "per_vendor_label_counts": {
            v: df[df["vendor"] == v]["label"].value_counts().to_dict()
            for v in VENDOR_BULK
        },
    }
    out_audit = Path("<internal>/reit_property_narrative_llm/audits/phase_0_n50_pilot.json")
    out_audit.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print(json.dumps(summary, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
