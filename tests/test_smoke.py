"""Smoke test — package imports + Lock invariants survive cold-start."""
from __future__ import annotations


def test_package_imports():
    import reit_property_narrative_llm as pkg
    assert pkg.__version__


def test_core_modules_import():
    from reit_property_narrative_llm import (  # noqa: F401
        cell_construction,
        gate_k_subperiod,
        gate_l_shift_sweep,
        layer_a,
        layer_d,
        narrative_tone_extractor,
        pair_sufficiency_check,
        property_type_classifier,
        walk_forward,
    )


def test_claude_avoidance_hard_guard():
    """CLAUDE-AVOIDANCE: any Claude-namespaced vendor must raise."""
    from reit_property_narrative_llm.property_type_classifier import _assert_not_claude
    import pytest

    for banned in ("anthropic/claude-opus-4-7", "claude-opus", "anthropic/claude-sonnet-4-6"):
        with pytest.raises(ValueError, match="CLAUDE-AVOIDANCE"):
            _assert_not_claude(banned)


def test_lock_constants_match_claude_md():
    """Lock invariants from CLAUDE.md / launch audit §0.5 must not drift."""
    from reit_property_narrative_llm import cell_construction as cc
    from reit_property_narrative_llm import gate_k_subperiod as gk
    from reit_property_narrative_llm import gate_l_shift_sweep as gl
    from reit_property_narrative_llm import layer_a as la
    from reit_property_narrative_llm import layer_d as ld
    from reit_property_narrative_llm import pair_sufficiency_check as ps
    from reit_property_narrative_llm import property_type_classifier as pc
    from reit_property_narrative_llm import walk_forward as wf

    assert ps.PAIR_MIN_COUNT == 200
    assert ps.TUPLE_MIN_COUNT == 1500
    assert cc.BONFERRONI_CELLS == 24
    assert cc.CELL_MIN_OBS == 20
    assert la.BONFERRONI_K == 24
    assert la.PASS_MIN_CELLS == 6
    assert la.ALPHA == 0.05
    assert pc.KAPPA_BULK_MIN == 0.60
    assert pc.KAPPA_FALLBACK_MIN == 0.65
    assert gk.SUBPERIOD_BOUNDS == ("2014-01-01", "2020-03-01", "2022-01-01")
    assert gk.COVID_OFFICE_WFH_BOUND == "2020-03-01"
    assert gk.CONCENTRATION_LIMIT == 0.70
    assert gl.SHIFT_DAYS_MAX == 180
    assert gl.SHIFT_SWEEP_RATIO_MIN == 0.50
    assert ld.NET_SHARPE_LOCK_THRESHOLD == 0.30
    assert ld.NET_SHARPE_KILL_THRESHOLD == 0.20
    assert ld.GATE_M_RATIO_MIN == 2.0
    assert wf.WF_PASS_MIN == 3


def test_vendor_models_not_claude():
    """Default vendor tuples must be cheap-model only, never Claude."""
    from reit_property_narrative_llm.property_type_classifier import (
        VENDOR_BULK,
        VENDOR_FALLBACK_PRIMARY,
        VENDOR_FALLBACK_SECONDARY,
    )
    for v in VENDOR_BULK + (VENDOR_FALLBACK_PRIMARY, VENDOR_FALLBACK_SECONDARY):
        assert not v.lower().startswith("anthropic/claude")
        assert not v.lower().startswith("claude-")
