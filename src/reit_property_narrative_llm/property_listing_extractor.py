"""Property listing extractor — REIT 10-K Item 1 per-property structured table.

B1 Lock D: structured 10-K Item 1 table is the LLM input starting point.
Parses HTML/text to extract per-property rows: name, location,
property_type_freetext, gross_leasable_sqft, occupancy_pct, lease_terms.

P0-K6 gate: parsable rows / total filings ≥ 80%.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

import pandas as pd
from bs4 import BeautifulSoup


@dataclass
class PropertyRow:
    cik: str
    fiscal_year: int
    accession: str
    name: str
    location: str
    property_type_freetext: str
    gross_leasable_sqft: float | None = None
    occupancy_pct: float | None = None
    lease_terms: str | None = None


ITEM_1_HEADER_PATTERNS = (
    re.compile(r"item\s*1[\.\s]*(?:business|properties|the properties)", re.IGNORECASE),
    re.compile(r"^\s*properties\s*$", re.IGNORECASE | re.MULTILINE),
)


def _section_text_item_1(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    text = soup.get_text("\n", strip=True)
    for pat in ITEM_1_HEADER_PATTERNS:
        m = pat.search(text)
        if m:
            start = m.end()
            return text[start:start + 200_000]
    return ""


def _parse_property_table(section_text: str) -> Iterable[dict]:
    row_pat = re.compile(
        r"([A-Z][A-Za-z0-9&\-\.,' ]{2,}?)\s*\|\s*([A-Za-z ]+,\s*[A-Z]{2})\s*\|\s*"
        r"([\d,]+)\s*(?:sf|sqft)?\s*\|\s*([\d\.]+)\s*%",
        re.IGNORECASE,
    )
    for m in row_pat.finditer(section_text):
        yield {
            "name": m.group(1).strip(),
            "location": m.group(2).strip(),
            "property_type_freetext": "",
            "gross_leasable_sqft": float(m.group(3).replace(",", "")),
            "occupancy_pct": float(m.group(4)),
            "lease_terms": None,
        }


def extract_from_html(
    html: str,
    *,
    cik: str,
    fiscal_year: int,
    accession: str,
) -> list[PropertyRow]:
    section_text = _section_text_item_1(html)
    if not section_text:
        return []
    return [
        PropertyRow(cik=cik, fiscal_year=fiscal_year, accession=accession, **row)
        for row in _parse_property_table(section_text)
    ]


PROPERTY_HEADER_KEYWORDS = (
    "square feet", "sq ft", "rentable", "occupancy", "occupied",
    "number of buildings", "property name", "properties", "location",
)


def _is_property_table_header(headers: list[str]) -> bool:
    """Detect property-listing tables via header keyword overlap."""
    h_text = " ".join(headers).lower()
    hits = sum(1 for kw in PROPERTY_HEADER_KEYWORDS if kw in h_text)
    return hits >= 2


def _norm_cell(s: str) -> str:
    return s.replace("\xa0", " ").strip() if s else ""


def _table_text_blob(tbl, max_chars: int = 800) -> str:
    """Concatenate first few non-empty rows for header inspection."""
    blob = []
    for tr in tbl.find_all("tr")[:5]:
        cells = [_norm_cell(td.get_text(" ", strip=True)) for td in tr.find_all(["td", "th"])]
        blob.extend(c for c in cells if c)
        if sum(len(c) for c in blob) > max_chars:
            break
    return " ".join(blob).lower()


def extract_property_tables_html(
    html: str,
    *,
    cik: str,
    fiscal_year: int,
    accession: str,
) -> list[PropertyRow]:
    """Parse <table> tags that look like property listings.

    Strategy:
      1. Find all <table> tags
      2. Detect property-listing tables via top-5-rows keyword overlap
      3. For each data row, extract (name, location, sqft, occupancy) heuristically
    """
    soup = BeautifulSoup(html, "lxml")
    rows: list[PropertyRow] = []
    for tbl in soup.find_all("table"):
        blob = _table_text_blob(tbl)
        hits = sum(1 for kw in PROPERTY_HEADER_KEYWORDS if kw in blob)
        if hits < 2:
            continue
        for tr in tbl.find_all("tr"):
            raw_cells = [_norm_cell(td.get_text(" ", strip=True)) for td in tr.find_all(["td", "th"])]
            cells = [c for c in raw_cells if c]
            if len(cells) < 3:
                continue
            name = cells[0]
            if len(name) < 3 or name.lower() in (
                "total", "subtotal", "properties", "office", "industrial", "retail",
                "apartment", "healthcare", "data center", "hotel", "self-storage",
                "location", "% occupied", "net rentable square feet",
                "number of buildings", "property name",
            ):
                continue
            # location: cell with City, ST pattern
            loc = next((c for c in cells if re.search(r"[A-Za-z]+,\s*[A-Z]{2}", c)), "")
            # occupancy: cell with "##.#" followed elsewhere by "%", or "##.# %"
            occ = None
            for c in cells:
                m = re.search(r"(?<![\d,])(\d{1,3}(?:\.\d+)?)\s*%?\s*$", c)
                if m:
                    try:
                        val = float(m.group(1))
                        if 0 < val <= 100:
                            occ = val
                            break
                    except Exception:
                        pass
            # sqft: largest digit-comma numeric
            sqft = None
            for c in cells:
                m = re.search(r"^[\d,]{4,}$", c.replace(" ", ""))
                if m:
                    try:
                        val = float(c.replace(",", "").replace(" ", ""))
                        if val > 1000 and (sqft is None or val > sqft):
                            sqft = val
                    except Exception:
                        pass
            if loc == "" and occ is None and sqft is None:
                continue
            rows.append(PropertyRow(
                cik=cik, fiscal_year=fiscal_year, accession=accession,
                name=name, location=loc,
                property_type_freetext="",
                gross_leasable_sqft=sqft,
                occupancy_pct=occ,
                lease_terms=None,
            ))
    return rows


def extraction_yield(rows_observed: int, filings_attempted: int) -> float:
    if filings_attempted <= 0:
        return 0.0
    return rows_observed / filings_attempted


def to_dataframe(rows: list[PropertyRow]) -> pd.DataFrame:
    return pd.DataFrame([r.__dict__ for r in rows])


__all__ = [
    "PropertyRow",
    "extract_from_html",
    "extraction_yield",
    "to_dataframe",
]
