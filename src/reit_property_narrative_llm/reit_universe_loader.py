"""REIT universe loader — CRSP SIC 6798 ∩ Compustat GICS 60101010-60101040.

P0-K3 gate: REIT universe count ≥ 100 firms.

Two-stage lookup:
1. CRSP `crsp_a_stock.dsenames` — historical SICCD = 6798 (Real Estate Investment Trust)
2. Compustat `comp_na_daily_all.company` + `names` — GICS subsector ∈ {60101010, 60101020, 60101030, 60101040}

Intersect by permno↔gvkey link table (CCM standard). Output: list[ReitFirm].
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .wrds_courier_adapter import REIT_SIC_CODE, query_courier

GICS_REIT_SUBSECTORS = (60101010, 60101020, 60101030, 60101040)

UNIVERSE_MIN_COUNT = 100  # P0-K3 trigger


@dataclass(frozen=True)
class ReitFirm:
    permno: int
    gvkey: str
    cik: str
    ticker: str
    company_name: str
    gics_subsector: int
    crsp_first_date: str  # YYYY-MM-DD
    crsp_last_date: str   # YYYY-MM-DD


def load_crsp_reit_permnos() -> pd.DataFrame:
    """Return permno table where SICCD = 6798 historically."""
    sql = f"""
    SELECT DISTINCT permno, namedt, nameenddt, ticker, comnam AS company_name
    FROM crsp_a_stock.dsenames
    WHERE siccd = {REIT_SIC_CODE}
    """
    return query_courier(sql)


def load_compustat_reit_gvkeys() -> pd.DataFrame:
    """Return gvkey table where GICS subsector ∈ REIT range."""
    placeholders = ", ".join(str(s) for s in GICS_REIT_SUBSECTORS)
    sql = f"""
    SELECT DISTINCT c.gvkey, c.conm AS company_name, c.cik, c.tic AS ticker,
           CAST(c.gsubind AS BIGINT) AS gics_subsector
    FROM comp_na_daily_all.company c
    WHERE CAST(c.gsubind AS BIGINT) IN ({placeholders})
    """
    return query_courier(sql)


def load_ccm_link() -> pd.DataFrame:
    """CCM linktable mapping permno ↔ gvkey. Schema depends on courier; we
    select the canonical 4 columns and let downstream join collapse to
    primary-only links via LINKPRIM ∈ {'P', 'C'} when present."""
    sql = """
    SELECT gvkey, lpermno AS permno, linkdt, linkenddt
    FROM comp_na_daily_all.ccmxpf_linktable
    WHERE linkprim IN ('P', 'C') AND lpermno IS NOT NULL
    """
    return query_courier(sql)


def intersect_universe() -> pd.DataFrame:
    """CRSP SIC 6798 ∩ Compustat GICS 60101010-60101040 via CCM link.

    Returns DataFrame with one row per (permno, gvkey) link, carrying ticker
    + CIK + GICS subsector + name + CRSP coverage window.
    """
    crsp = load_crsp_reit_permnos()
    comp = load_compustat_reit_gvkeys()
    link = load_ccm_link()

    crsp_agg = (
        crsp.groupby("permno", as_index=False)
        .agg(
            crsp_first_date=("namedt", "min"),
            crsp_last_date=("nameenddt", "max"),
            ticker=("ticker", "last"),
            company_name=("company_name", "last"),
        )
    )

    linked = link.merge(crsp_agg, on="permno", how="inner")
    universe = linked.merge(
        comp[["gvkey", "cik", "gics_subsector"]],
        on="gvkey",
        how="inner",
    )
    universe = universe.drop_duplicates(subset=["permno", "gvkey"])
    return universe.reset_index(drop=True)


def universe_count(universe: pd.DataFrame) -> int:
    return int(universe["gvkey"].nunique())


def p0_k3_check(universe: pd.DataFrame, min_count: int = UNIVERSE_MIN_COUNT) -> dict:
    """Return P0-K3 decision dict. `ok=False` fires mechanical kill."""
    n = universe_count(universe)
    return {
        "ok": n >= min_count,
        "n_firms": n,
        "min_required": min_count,
        "trigger": "P0-K3" if n < min_count else None,
    }


__all__ = [
    "GICS_REIT_SUBSECTORS",
    "UNIVERSE_MIN_COUNT",
    "ReitFirm",
    "intersect_universe",
    "load_ccm_link",
    "load_compustat_reit_gvkeys",
    "load_crsp_reit_permnos",
    "p0_k3_check",
    "universe_count",
]
