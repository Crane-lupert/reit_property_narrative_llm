"""Phase 1 firm-level property-type classification — full 31 cached REITs × 407 filings.

Output:
- data/checkpoints/firm_classification.parquet  (one row per (cik, filing_date, vendor))
- audits/phase_1_firm_classification.json

Heartbeat: print every 20 units.
Budget: estimated ~$0.25 at $0.0002/call × 1221 calls.
"""
from __future__ import annotations

import json
import os
import re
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

from bs4 import BeautifulSoup  # noqa: E402
from shared_utils.openrouter_client import OpenRouterClient  # noqa: E402
from shared_utils.sec_client import iter_cached  # noqa: E402

from reit_property_narrative_llm.property_type_classifier import (  # noqa: E402
    VENDOR_BULK, _extract_text_from_response, _parse_label,
)
from reit_property_narrative_llm.resume import (  # noqa: E402
    load_checkpoint, save_checkpoint,
)


PROMPT = """You classify a REIT firm's PRIMARY property type into ONE of 8 categories:
- office, industrial, retail, apartment, healthcare, data center, hotel, self-storage

Firm name: {company}
Filing date: {date}

10-K Item 1 excerpt:
\"\"\"{chunk}\"\"\"

Reply with ONLY the single lowercase category label."""


def extract_business_chunk(html: str, max_chars: int = 4500) -> str:
    soup = BeautifulSoup(html, "lxml")
    text = soup.get_text("\n", strip=True)
    pat = re.compile(r"item\s*1[\.\s\|]{1,5}business", re.IGNORECASE)
    matches = list(pat.finditer(text))
    if len(matches) >= 2:
        start = matches[1].end()
        return text[start:start + max_chars]
    m = re.search(r"real estate investment trust", text, re.IGNORECASE)
    if m:
        return text[m.start():m.start() + max_chars]
    return text[:max_chars]


def main() -> int:
    universe = pd.read_parquet("<internal>/reit_property_narrative_llm/data/checkpoints/reit_universe.parquet")
    universe["cik_pad10"] = universe["cik"].astype(str).str.zfill(10)
    name_map = dict(zip(universe["cik_pad10"], universe["company_name"]))

    # Prefer v2 cache state (expanded universe post daemon-fulfillment) if present
    v2_path = Path("<internal>/reit_property_narrative_llm/data/checkpoints/edgar_reit_cache_state_v2.parquet")
    v1_path = Path("<internal>/reit_property_narrative_llm/data/checkpoints/edgar_reit_cache_state.parquet")
    cache_state = pd.read_parquet(v2_path if v2_path.exists() else v1_path)
    target_ciks = set(cache_state["cik"].tolist())
    print(f"Target CIK count: {len(target_ciks)} (source: {v2_path.name if v2_path.exists() else v1_path.name})")

    # Resume support
    done = load_checkpoint("firm_classification")
    done_keys: set = set()
    if done is not None and not done.empty:
        for _, r in done.iterrows():
            done_keys.add((r["cik"], r["filing_date"], r["vendor"]))
        print(f"Resume: {len(done_keys)} (cik, filing_date, vendor) tuples already done")

    client = OpenRouterClient(project="reit_property_narrative_llm")
    rows: list[dict] = []
    if done is not None and not done.empty:
        rows.extend(done.to_dict("records"))

    t0 = time.time()
    n_new = 0
    n_skip_race = 0

    def _safe_iter():
        it = iter_cached("10-K")
        while True:
            try:
                yield next(it)
            except StopIteration:
                return
            except FileNotFoundError:
                nonlocal n_skip_race
                n_skip_race += 1
                continue

    for cache_key, data in _safe_iter():
        cik = data.get("cik", "")
        if cik not in target_ciks:
            continue
        for f in data.get("filings", []):
            chunk = extract_business_chunk(f.get("text", ""))
            if not chunk.strip():
                continue
            for vendor in VENDOR_BULK:
                key = (cik, f.get("date", ""), vendor)
                if key in done_keys:
                    continue
                prompt = PROMPT.format(
                    company=name_map.get(cik, "?"), date=f.get("date", ""), chunk=chunk
                )
                try:
                    resp = client.complete(model=vendor, prompt=prompt, max_tokens=8, temperature=0.0)
                    text = _extract_text_from_response(resp)
                    label = _parse_label(text)
                    cost = float(resp.get("cost_usd", 0.0)) if isinstance(resp, dict) else 0.0
                except Exception as exc:
                    text = f"ERROR: {type(exc).__name__}: {exc}"[:100]
                    label = None
                    cost = 0.0
                rows.append({
                    "cik": cik,
                    "company_name": name_map.get(cik, "?"),
                    "filing_date": f.get("date", ""),
                    "accession": f.get("accession", ""),
                    "vendor": vendor,
                    "raw_response": text[:80],
                    "label": label or "(unparsed)",
                    "ok": label is not None,
                    "cost_usd": cost,
                })
                n_new += 1
                if n_new % 30 == 0:
                    spent = sum(r["cost_usd"] for r in rows[-n_new:])
                    elapsed = time.time() - t0
                    print(f"  progress: {n_new} new calls, elapsed {elapsed:.0f}s, spent ${spent:.4f}")
                    # Persist intermediate state
                    save_checkpoint("firm_classification", pd.DataFrame(rows))

    df = pd.DataFrame(rows)
    save_checkpoint("firm_classification", df)
    print(f"\nSaved {len(df)} total classification rows (+{n_new} new)")

    # Summary
    summary = {
        "n_total_rows": int(len(df)),
        "n_new_in_run": int(n_new),
        "elapsed_sec": time.time() - t0,
        "total_cost_run": float(df["cost_usd"].sum() if "cost_usd" in df.columns else 0.0),
        "yield_pct": float(df["ok"].mean() * 100) if len(df) else 0.0,
        "per_vendor_label_counts": {
            v: df[df["vendor"] == v]["label"].value_counts().to_dict()
            for v in VENDOR_BULK
        },
    }
    out = Path("<internal>/reit_property_narrative_llm/audits/phase_1_firm_classification.json")
    out.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print(json.dumps(summary, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
