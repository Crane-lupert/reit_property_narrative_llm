"""Phase 1 — 10-K Item 7 MD&A narrative tone extraction (annual, 5-class ordinal).

Tone is per (cik, fiscal_year) — annual cadence from 10-K Item 7 (MD&A).
Per-firm-year score: median across 3-vendor ensemble.

Output:
- data/checkpoints/md_and_a_tone.parquet (one row per (cik, fiscal_year, vendor))
- audits/phase_1_md_and_a_tone.json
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

from reit_property_narrative_llm.narrative_tone_extractor import _parse_score  # noqa: E402
from reit_property_narrative_llm.property_type_classifier import (  # noqa: E402
    VENDOR_BULK, _extract_text_from_response,
)
from reit_property_narrative_llm.resume import (  # noqa: E402
    load_checkpoint, save_checkpoint,
)


PROMPT = """Score the management's tone on a 5-class ordinal scale based on the MD&A excerpt below:

-2 = strong negative ("severe pressure", "structural decline", "we are exiting")
-1 = cautious ("demand softening", "we are pruning underperforming assets")
 0 = neutral / mixed
+1 = optimistic ("solid demand", "constructive outlook")
+2 = strong positive ("robust fundamentals", "exceptional demand", "record")

Firm: {company}
Fiscal year: {fiscal_year}

MD&A excerpt (10-K Item 7):
\"\"\"{chunk}\"\"\"

Reply with ONLY the integer score (-2, -1, 0, 1, or 2). No explanation."""


def extract_mdna_chunk(html: str, max_chars: int = 5000) -> str:
    """Find Item 7 MD&A section (2nd occurrence = body, 1st = TOC).

    Apostrophe class includes both ASCII `'` (U+0027) and Unicode right-single-quote
    `’` since many DFIN-generated REIT 10-Ks use the typographic variant.
    """
    soup = BeautifulSoup(html, "lxml")
    text = soup.get_text("\n", strip=True)
    # `management's` or `management’s` or `management's` (with whitespace)
    apos = r"[’'\s]"
    pat = re.compile(
        rf"item\s*7[\.\s\| ]{{1,5}}management{apos}+s\s+discussion",
        re.IGNORECASE,
    )
    matches = list(pat.finditer(text))
    if len(matches) >= 2:
        start = matches[1].end()
        return text[start:start + max_chars]
    pat2 = re.compile(rf"management{apos}+s\s+discussion\s+and\s+analysis", re.IGNORECASE)
    matches2 = list(pat2.finditer(text))
    if len(matches2) >= 2:
        start = matches2[1].end()
        return text[start:start + max_chars]
    if matches2:
        return text[matches2[0].end():matches2[0].end() + max_chars]
    return ""


def main() -> int:
    universe = pd.read_parquet("<internal>/reit_property_narrative_llm/data/checkpoints/reit_universe.parquet")
    universe["cik_pad10"] = universe["cik"].astype(str).str.zfill(10)
    name_map = dict(zip(universe["cik_pad10"], universe["company_name"]))

    v2_path = Path("<internal>/reit_property_narrative_llm/data/checkpoints/edgar_reit_cache_state_v2.parquet")
    v1_path = Path("<internal>/reit_property_narrative_llm/data/checkpoints/edgar_reit_cache_state.parquet")
    cache_state = pd.read_parquet(v2_path if v2_path.exists() else v1_path)
    target_ciks = set(cache_state["cik"].tolist())
    print(f"Target CIK count: {len(target_ciks)} (source: {v2_path.name if v2_path.exists() else v1_path.name})")

    done = load_checkpoint("md_and_a_tone")
    done_keys: set = set()
    if done is not None and not done.empty:
        for _, r in done.iterrows():
            done_keys.add((r["cik"], int(r["fiscal_year"]), r["vendor"]))
        print(f"Resume: {len(done_keys)} (cik, fy, vendor) tuples already done")

    client = OpenRouterClient(project="reit_property_narrative_llm")
    rows: list[dict] = []
    if done is not None and not done.empty:
        rows.extend(done.to_dict("records"))

    t0 = time.time()
    n_new = 0
    n_empty = 0
    n_skip_race = 0

    def _safe_iter():
        """Wrap iter_cached so daemon-induced FileNotFoundError race on new
        file writes doesn't kill the long-running batch."""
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
            fy_str = f.get("date", "")
            if not fy_str[:4].isdigit():
                continue
            fy = int(fy_str[:4]) - 1
            chunk = extract_mdna_chunk(f.get("text", ""))
            if not chunk.strip() or len(chunk) < 500:
                n_empty += 1
                continue
            for vendor in VENDOR_BULK:
                key = (cik, fy, vendor)
                if key in done_keys:
                    continue
                prompt = PROMPT.format(
                    company=name_map.get(cik, "?"), fiscal_year=fy, chunk=chunk[:4500]
                )
                try:
                    resp = client.complete(model=vendor, prompt=prompt, max_tokens=4, temperature=0.0)
                    text = _extract_text_from_response(resp)
                    score = _parse_score(text)
                    cost = float(resp.get("cost_usd", 0.0)) if isinstance(resp, dict) else 0.0
                    ok = True
                except Exception as exc:
                    text = f"ERROR: {type(exc).__name__}: {exc}"[:100]
                    score = 0
                    cost = 0.0
                    ok = False
                rows.append({
                    "cik": cik,
                    "company_name": name_map.get(cik, "?"),
                    "fiscal_year": fy,
                    "filing_date": fy_str,
                    "vendor": vendor,
                    "raw_response": text[:60],
                    "score": int(score),
                    "ok": ok,
                    "cost_usd": cost,
                })
                n_new += 1
                if n_new % 30 == 0:
                    elapsed = time.time() - t0
                    print(f"  progress: {n_new} new calls, elapsed {elapsed:.0f}s, n_empty_skipped={n_empty}")
                    save_checkpoint("md_and_a_tone", pd.DataFrame(rows))

    df = pd.DataFrame(rows)
    save_checkpoint("md_and_a_tone", df)
    summary = {
        "n_rows": int(len(df)),
        "n_new_in_run": int(n_new),
        "n_filings_no_mdna_chunk": int(n_empty),
        "elapsed_sec": time.time() - t0,
        "ok_rate": float(df["ok"].mean()) if len(df) else 0.0,
        "total_cost_run": float(df["cost_usd"].sum()),
        "score_distribution": df["score"].value_counts().to_dict() if len(df) else {},
    }
    out = Path("<internal>/reit_property_narrative_llm/audits/phase_1_md_and_a_tone.json")
    out.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print(json.dumps(summary, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
