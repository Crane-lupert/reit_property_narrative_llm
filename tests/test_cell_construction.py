"""TDD-first: cell_construction — Bonferroni-24 cell layout + F6 Lock A/B.

Cell space: 4 property-type × 2 narrative-tone direction × 3 horizons = 24 cells.

Locks under test:
- F6 Lock A: dedup-by-default per (cik, fiscal_quarter, property_type_pair)
- F6 Lock A: pre_dedup_raw_for_audit key separation
- F6 Lock B: unique count cross-check vs raw count
- Minority n_min ≥ 20 per cell
- B1 Lock E: 5-class ordinal -2..+2 NOT directional sign
"""
from __future__ import annotations

import pandas as pd

from reit_property_narrative_llm.cell_construction import (
    BONFERRONI_CELLS,
    CELL_MIN_OBS,
    HORIZONS,
    NARRATIVE_TONE_DIRECTIONS,
    PROPERTY_TYPES_4,
    assign_tone_direction,
    build_cell_panel,
    minority_n_check,
)


def _synthetic_event_panel() -> pd.DataFrame:
    """40 events × 4 ptypes × 3 horizons * 2 directions for cell-coverage check."""
    rows = []
    for cik_i in range(40):
        for ptype in PROPERTY_TYPES_4:
            for hor in HORIZONS:
                # Half cautious (-1), half optimistic (+1) — directional cells balanced
                tone_ord = -1 if (cik_i % 2 == 0) else 1
                rows.append(dict(
                    cik=f"{cik_i:07d}",
                    fiscal_quarter="2020Q2",
                    property_type=ptype,
                    horizon=hor,
                    car=0.001 * hor + 0.0001 * cik_i,
                    tone_ordinal=tone_ord,
                ))
    return pd.DataFrame(rows)


def test_bonferroni_cell_count_is_24():
    assert BONFERRONI_CELLS == 24
    assert len(PROPERTY_TYPES_4) * len(NARRATIVE_TONE_DIRECTIONS) * len(HORIZONS) == 24


def test_assign_tone_direction_ordinal_to_direction():
    """B1 Lock E mitigation: 5-class ordinal NOT directional sign — direction
    is derived ONLY for cell-layout, NOT for upstream signal output."""
    s = pd.Series([-2, -1, 0, 1, 2])
    out = assign_tone_direction(s)
    # 0 is neutral and excluded from L/S decile (NaN), -2/-1 cautious, +1/+2 optimistic
    assert list(out.fillna("NA")) == ["cautious", "cautious", "NA", "optimistic", "optimistic"]


def test_build_cell_panel_dedup_by_default():
    """F6 Lock A: dedup per (cik, fiscal_quarter, property_type_pair) MUST drop duplicates."""
    panel = _synthetic_event_panel()
    duped = pd.concat([panel, panel], ignore_index=True)
    cells, audit = build_cell_panel(duped, return_audit=True)
    assert audit["pre_dedup_raw_for_audit"] >= audit["post_dedup_unique"]
    # No duplicates inside (cik, fiscal_quarter, property_type, horizon, tone_direction)
    keys = ["cik", "fiscal_quarter", "property_type", "horizon", "tone_direction"]
    assert cells.duplicated(subset=keys).sum() == 0


def test_build_cell_panel_audit_keys():
    """Audit dict carries the F6 Lock A + Lock B keys."""
    panel = _synthetic_event_panel()
    _, audit = build_cell_panel(panel, return_audit=True)
    for k in ("pre_dedup_raw_for_audit", "post_dedup_unique",
              "lock_b_dedup_ratio", "lock_b_cross_check_warning"):
        assert k in audit


def test_minority_n_check_pass():
    panel = _synthetic_event_panel()
    cells, _ = build_cell_panel(panel, return_audit=True)
    res = minority_n_check(cells, min_obs=CELL_MIN_OBS)
    # 40 events / 2 tone dirs = 20 per (property × horizon × direction) cell → exactly meets min
    assert res["min_cell_n"] >= 20
    assert res["ok"] is True


def test_minority_n_check_fail():
    """Construct 5-event panel — every cell below 20 → fail."""
    rows = []
    for cik_i in range(5):
        rows.append(dict(
            cik=f"{cik_i:07d}",
            fiscal_quarter="2020Q2",
            property_type="office",
            horizon=30,
            car=0.01,
            tone_ordinal=1,
        ))
    panel = pd.DataFrame(rows)
    cells, _ = build_cell_panel(panel, return_audit=True)
    res = minority_n_check(cells, min_obs=CELL_MIN_OBS)
    assert res["ok"] is False
    assert res["min_cell_n"] < CELL_MIN_OBS
