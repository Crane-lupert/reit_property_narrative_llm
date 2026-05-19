"""Property listing extractor tests (B1 Lock D — structured first)."""
from __future__ import annotations

from reit_property_narrative_llm.property_listing_extractor import (
    extract_from_html,
    extraction_yield,
)


SYNTH_10K = """
<html><body>
<h1>Form 10-K</h1>
<h2>Item 1. Properties</h2>
<pre>
Mall at Anytown | Anytown, CA | 850,000 sf | 95.2%
Logistics Park 12 | Phoenix, AZ | 1,200,000 sf | 98.5%
Tower Plaza | Boston, MA | 540,000 sf | 88.1%
</pre>
<h2>Item 1A. Risk Factors</h2>
</body></html>
"""


def test_extract_from_html_parses_3_rows():
    rows = extract_from_html(
        SYNTH_10K,
        cik="0000874710",
        fiscal_year=2024,
        accession="0000874710-25-000001",
    )
    assert len(rows) == 3
    names = sorted(r.name for r in rows)
    assert names == sorted(["Mall at Anytown", "Logistics Park 12", "Tower Plaza"])


def test_extract_from_html_carries_fields():
    rows = extract_from_html(
        SYNTH_10K,
        cik="0000874710",
        fiscal_year=2024,
        accession="0000874710-25-000001",
    )
    row = next(r for r in rows if r.name == "Logistics Park 12")
    assert row.location == "Phoenix, AZ"
    assert row.gross_leasable_sqft == 1_200_000.0
    assert row.occupancy_pct == 98.5


def test_extraction_yield():
    assert extraction_yield(rows_observed=8, filings_attempted=10) == 0.8
    assert extraction_yield(rows_observed=0, filings_attempted=0) == 0.0


def test_extract_empty_when_item_1_missing():
    rows = extract_from_html("<html></html>", cik="0", fiscal_year=2024, accession="x")
    assert rows == []
