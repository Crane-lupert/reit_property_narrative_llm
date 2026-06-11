"""SEC EDGAR daemon adapter — REIT 10-K Item 1 + 10-Q Item 2 + 8-K Items 7.01/8.01.

Day 1 dry-run: 5 REIT firms (CLAUDE.md §9):
- Simon Property Group (CIK 0000874710)
- Prologis (CIK 0001045609)
- Equinix (CIK 0001101239)
- AvalonBay Communities (CIK 0000915912)
- Public Storage (CIK 0001393311)

B1 Lock D: structured 10-K Item 1 table is the LLM input starting point.
LLM only classifies property-type (8-class) + narrative tone (5-class ordinal).

Cache: data/cache/edgar/<cik>/<form>/<accession>.{html,parsed.json}
"""
from __future__ import annotations

import sys
from pathlib import Path

_COORD_SUTILS = Path("<internal>/portfolio-coordination/shared-utils")
if str(_COORD_SUTILS) not in sys.path:
    sys.path.insert(0, str(_COORD_SUTILS))


DAY1_REIT_CIKS: dict[str, str] = {
    "Simon Property Group": "0000874710",
    "Prologis": "0001045609",
    "Equinix": "0001101239",
    "AvalonBay Communities": "0000915912",
    "Public Storage": "0001393311",
}

FORM_10K = "10-K"
FORM_10Q = "10-Q"
FORM_8K = "8-K"

REIT_PROPERTY_FORMS = (FORM_10K, FORM_10Q, FORM_8K)


def fetch_filing(cik: str, form: str, accession: str | None = None, cache_root: Path | None = None) -> dict:
    """Fetch and cache a filing. Returns dict with {html_path, accession, form, cik}."""
    from shared_utils.sec_client import fetch_filing_html  # type: ignore
    cache_root = cache_root or Path("<internal>/reit_property_narrative_llm/data/cache/edgar")
    out_dir = cache_root / cik / form
    out_dir.mkdir(parents=True, exist_ok=True)
    return fetch_filing_html(cik=cik, form=form, accession=accession, out_dir=out_dir)


def day1_dry_run(cache_root: Path | None = None) -> dict[str, dict]:
    """Day 1 OBLIGATORY: fetch latest 10-K for the 5 anchor REITs.

    P0-K6 gate downstream: parse-yield ≥ 80%.
    """
    out: dict[str, dict] = {}
    for name, cik in DAY1_REIT_CIKS.items():
        try:
            meta = fetch_filing(cik=cik, form=FORM_10K, cache_root=cache_root)
            out[name] = {"cik": cik, "ok": True, **meta}
        except Exception as exc:
            out[name] = {"cik": cik, "ok": False, "error": f"{type(exc).__name__}: {exc}"}
    return out


__all__ = [
    "DAY1_REIT_CIKS",
    "FORM_10K",
    "FORM_10Q",
    "FORM_8K",
    "REIT_PROPERTY_FORMS",
    "day1_dry_run",
    "fetch_filing",
]
