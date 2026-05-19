"""REIT universe loader tests — P0-K3 gate logic only (no live courier)."""
from __future__ import annotations

import pandas as pd

from reit_property_narrative_llm.reit_universe_loader import (
    GICS_REIT_SUBSECTORS,
    UNIVERSE_MIN_COUNT,
    p0_k3_check,
    universe_count,
)


def test_gics_reit_subsectors_4_codes():
    assert len(GICS_REIT_SUBSECTORS) == 4
    assert 60101010 in GICS_REIT_SUBSECTORS
    assert 60101040 in GICS_REIT_SUBSECTORS


def test_universe_count_unique_gvkey():
    df = pd.DataFrame({
        "gvkey": ["A", "B", "C", "A"],  # 3 unique
        "permno": [1, 2, 3, 1],
    })
    assert universe_count(df) == 3


def test_p0_k3_check_pass():
    df = pd.DataFrame({"gvkey": [f"G{i}" for i in range(UNIVERSE_MIN_COUNT + 20)]})
    res = p0_k3_check(df)
    assert res["ok"] is True
    assert res["trigger"] is None


def test_p0_k3_check_fail():
    df = pd.DataFrame({"gvkey": [f"G{i}" for i in range(50)]})
    res = p0_k3_check(df)
    assert res["ok"] is False
    assert res["trigger"] == "P0-K3"
    assert res["n_firms"] == 50
