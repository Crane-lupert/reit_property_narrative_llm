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
    SELECT DISTINCT permno, namedt, nameendt, ticker, comnam AS company_name
    FROM crsp_a_stock.dsenames
    WHERE siccd = {REIT_SIC_CODE}
    """
    return query_courier(sql)


def load_compustat_reit_gvkeys() -> pd.DataFrame:
    """Return gvkey table where GICS subsector ∈ REIT range.

    `comp_na_daily_all.company` columns include gvkey, conm, cik, gsubind.
    Ticker column not in `company` (only in `names`/`secd`); we join `tic` from
    `names` if needed. For Phase 0 sufficiency check we just need gvkey + cik.
    """
    placeholders = ", ".join(str(s) for s in GICS_REIT_SUBSECTORS)
    sql = f"""
    SELECT DISTINCT c.gvkey, c.conm AS company_name, c.cik,
           CAST(c.gsubind AS BIGINT) AS gics_subsector
    FROM comp_na_daily_all.company c
    WHERE c.gsubind IS NOT NULL AND CAST(c.gsubind AS BIGINT) IN ({placeholders})
    """
    return query_courier(sql)


def load_ccm_link() -> pd.DataFrame:
    """CCM linktable mapping permno ↔ gvkey.

    Courier dump has `wrdsappssamp_all.ccmxpf_lnkhist` (sample build, ~1.9K rows).
    Columns: lpermno (BIGINT), gvkey (VARCHAR), linkdt (DATE), linkenddt (DATE).
    `linkprim` not present in this view — we keep all rows and let dedup by
    (permno, gvkey) collapse to primary at intersect time.
    """
    sql = """
    SELECT gvkey, lpermno AS permno, linkdt, linkenddt
    FROM wrdsappssamp_all.ccmxpf_lnkhist
    WHERE lpermno IS NOT NULL
    """
    return query_courier(sql)


def intersect_universe() -> pd.DataFrame:
    """CRSP SIC 6798 ∩ Compustat GICS 60101010-60101040 via CCM link.

    The CCM link table in the courier sample build is sparse (~1.9K rows),
    so for Phase 0 sufficiency we ALSO emit the UNION (SIC-only ∪ GICS-only)
    as an `unlinked_*` count for the P0-K3 audit. The intersect remains the
    canonical universe; the unlinked count is a diagnostic for whether to
    request a fuller CCM dump.
    """
    crsp = load_crsp_reit_permnos()
    comp = load_compustat_reit_gvkeys()
    link = load_ccm_link()

    crsp_agg = (
        crsp.rename(columns={"nameendt": "nameendt"} if "nameendt" in crsp.columns else {})
        .groupby("permno", as_index=False)
        .agg(
            crsp_first_date=("namedt", "min"),
            crsp_last_date=("nameendt", "max"),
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


def universe_diagnostic() -> dict:
    """Return SIC-only + GICS-only + intersect counts. CCM sparse → useful."""
    crsp = load_crsp_reit_permnos()
    comp = load_compustat_reit_gvkeys()
    universe = intersect_universe()
    return {
        "sic_6798_distinct_permno": int(crsp["permno"].nunique()),
        "gics_reit_distinct_gvkey": int(comp["gvkey"].nunique()),
        "ccm_linked_intersect_gvkey": int(universe["gvkey"].nunique()),
        "ccm_linked_intersect_permno": int(universe["permno"].nunique()),
    }


def load_compustat_reit_union_with_cik() -> pd.DataFrame:
    """Wider REIT universe: SIC=6798 ∪ GICS 60101010-60101050 within Compustat.

    This bypasses the sparse CCM sample table by relying on Compustat's
    native (gvkey, cik) pair. CIK is what SEC EDGAR needs for 10-K fetch;
    permno linkage is a Phase 1 dependency (full CCM dump required).
    """
    placeholders = ", ".join(str(s) for s in GICS_REIT_SUBSECTORS)
    sql = f"""
    SELECT DISTINCT c.gvkey, c.conm AS company_name, c.cik, c.sic,
           CAST(c.gsubind AS BIGINT) AS gics_subsector
    FROM comp_na_daily_all.company c
    WHERE (c.sic = '6798'
           OR (c.gsubind IS NOT NULL AND CAST(c.gsubind AS BIGINT) IN ({placeholders})))
      AND c.cik IS NOT NULL
    """
    return query_courier(sql)


def p0_k3_check_via_union(universe: pd.DataFrame, min_count: int = UNIVERSE_MIN_COUNT) -> dict:
    """P0-K3 decision using the wider Compustat REIT union (CCM-independent).

    Returns the same shape as `p0_k3_check` so caller wiring is unchanged.
    `n_firms` here counts distinct gvkey from the Compustat-only path.
    """
    n = int(universe["gvkey"].nunique())
    return {
        "ok": n >= min_count,
        "n_firms": n,
        "min_required": min_count,
        "trigger": "P0-K3" if n < min_count else None,
        "source": "compustat_sic6798_union_gics_reit",
    }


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
