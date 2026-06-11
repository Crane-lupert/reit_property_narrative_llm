"""Phase 1 — per-property listing panel on v2 expanded cache (124 firms)."""
from __future__ import annotations

import os
import sys
import time
import warnings
from pathlib import Path

import pandas as pd

_COORD = Path(os.environ.get("PORTFOLIO_COORD_ROOT", "<internal>/portfolio-coordination"))
sys.path.insert(0, str(_COORD / "shared-utils"))
from dotenv import load_dotenv
load_dotenv(_COORD / ".env")
warnings.filterwarnings("ignore")

from shared_utils.sec_client import iter_cached  # noqa: E402

from reit_property_narrative_llm.property_listing_extractor import (  # noqa: E402
    extract_property_tables_html,
)

DATA = Path("<internal>/reit_property_narrative_llm/data/checkpoints")


def _safe_iter(ftype: str):
    it = iter_cached(ftype)
    while True:
        try:
            yield next(it)
        except StopIteration:
            return
        except (FileNotFoundError, OSError):
            continue


def main() -> int:
    v2 = DATA / "edgar_reit_cache_state_v2.parquet"
    v1 = DATA / "edgar_reit_cache_state.parquet"
    cache_state = pd.read_parquet(v2 if v2.exists() else v1)
    target_ciks = set(cache_state["cik"].tolist())
    universe = pd.read_parquet(DATA / "reit_universe.parquet")
    universe["cik_pad10"] = universe["cik"].astype(str).str.zfill(10)
    name_map = dict(zip(universe["cik_pad10"], universe["company_name"]))
    print(f"Target CIK count: {len(target_ciks)} ({v2.name if v2.exists() else v1.name})")

    all_rows = []
    t0 = time.time()
    n_firms = 0
    for cache_key, data in _safe_iter("10-K"):
        cik = data.get("cik", "")
        if cik not in target_ciks:
            continue
        n_firms += 1
        name = name_map.get(cik, "?")
        for f in data.get("filings", []):
            fy_str = f.get("date", "")
            fy = int(fy_str[:4]) - 1 if fy_str[:4].isdigit() else 2024
            rows = extract_property_tables_html(
                f.get("text", ""), cik=cik, fiscal_year=fy, accession=f.get("accession", ""),
            )
            for r in rows:
                d = r.__dict__.copy()
                d["filing_date"] = fy_str
                d["company_name"] = name
                all_rows.append(d)
        if n_firms % 20 == 0:
            print(f"  progress: {n_firms} firms, {len(all_rows)} property rows, elapsed {time.time()-t0:.0f}s")

    panel = pd.DataFrame(all_rows)
    out = DATA / "property_listing_panel_v2.parquet"
    panel.to_parquet(out, index=False)
    print(f"\nDone: {n_firms} firms / {len(panel)} rows in {time.time()-t0:.0f}s")
    print(f"Non-null occupancy: {panel['occupancy_pct'].notna().sum()}, sqft: {panel['gross_leasable_sqft'].notna().sum()}")
    print(f"Distinct firms with rows: {panel['cik'].nunique()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
