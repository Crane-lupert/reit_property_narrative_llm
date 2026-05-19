"""TDD-first: layer_a — Bonferroni-24 cell t-test + F-test heterogeneity.

Locks:
- K = 24 (Bonferroni family size: 4 property-type × 2 direction × 3 horizons)
- PASS minimum: ≥ 6 cells with |t| ≥ critical_t at α=0.05/24
- B2 Lock 6 warning: Phase 1 PASS 단독 success 선언 금지 — emit warning when invoked
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from reit_property_narrative_llm.cell_construction import HORIZONS, PROPERTY_TYPES_4
from reit_property_narrative_llm.layer_a import (
    ALPHA,
    BONFERRONI_K,
    PASS_MIN_CELLS,
    f_test_heterogeneity,
    run_bonferroni_24_cell_ttest,
)


def _make_cells(mean_per_cell: dict[tuple, float], n_per_cell: int = 25,
                std: float = 0.02, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for ptype in PROPERTY_TYPES_4:
        for direction in ("cautious", "optimistic"):
            for hor in HORIZONS:
                mu = mean_per_cell.get((ptype, direction, hor), 0.0)
                for i in range(n_per_cell):
                    rows.append(dict(
                        cik=f"{i:07d}",
                        fiscal_quarter="2020Q2",
                        property_type=ptype,
                        tone_direction=direction,
                        horizon=hor,
                        car=rng.normal(mu, std),
                    ))
    return pd.DataFrame(rows)


def test_bonferroni_k_is_24():
    assert BONFERRONI_K == 24


def test_layer_a_zero_effect_no_pass():
    """All cells null → 0 cells pass → Layer A FAIL."""
    cells = _make_cells({}, n_per_cell=30, std=0.02, seed=1)
    res = run_bonferroni_24_cell_ttest(cells, k=BONFERRONI_K, alpha=ALPHA)
    n_pass = int(res["abs_t_passes_bonferroni"].sum())
    assert n_pass <= 2  # may be 0 or 1 by chance


def test_layer_a_strong_effect_passes_min():
    """Inject strong effect into ≥ 6 cells → Layer A PASS."""
    means = {
        ("office", "optimistic", h): -0.03
        for h in HORIZONS
    }
    means.update({
        ("industrial", "cautious", h): 0.03 for h in HORIZONS
    })
    means.update({
        ("retail", "optimistic", h): -0.03 for h in HORIZONS
    })
    cells = _make_cells(means, n_per_cell=60, std=0.02, seed=2)
    res = run_bonferroni_24_cell_ttest(cells, k=BONFERRONI_K, alpha=ALPHA)
    n_pass = int(res["abs_t_passes_bonferroni"].sum())
    assert n_pass >= PASS_MIN_CELLS


def test_f_test_heterogeneity_shape():
    cells = _make_cells({}, n_per_cell=30)
    res = f_test_heterogeneity(cells)
    assert set(res.columns) >= {"horizon", "f_stat", "p_value"}
    assert len(res) == len(HORIZONS)
