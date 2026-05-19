"""Property-type classifier tests — CLAUDE-AVOIDANCE + κ logic."""
from __future__ import annotations

import pytest

from reit_property_narrative_llm.property_type_classifier import (
    CLASSES_8,
    ClassificationResult,
    KAPPA_BULK_MIN,
    KAPPA_FALLBACK_MIN,
    VENDOR_BULK,
    VENDOR_DISTINCT_CLASSES_MIN,
    _assert_not_claude,
    _parse_label,
    classify_single,
    fleiss_kappa_from_assignments,
    p0_k4_decision,
    p0_k4b_decision,
    vendor_distinct_class_sanity,
)


def test_classes_8_set():
    assert len(CLASSES_8) == 8
    assert "office" in CLASSES_8
    assert "data center" in CLASSES_8


def test_assert_not_claude_blocks_all_variants():
    for v in [
        "anthropic/claude-opus-4-7",
        "anthropic/claude-sonnet-4-6",
        "anthropic/claude-haiku-4-5",
        "claude-3-opus",
    ]:
        with pytest.raises(ValueError, match="CLAUDE-AVOIDANCE"):
            _assert_not_claude(v)


def test_assert_not_claude_allows_cheap_models():
    for v in VENDOR_BULK + ("qwen/qwen3.5-235b-a22b", "deepseek/deepseek-v4-pro"):
        _assert_not_claude(v)  # no raise


def test_parse_label_handles_variants():
    assert _parse_label("office") == "office"
    assert _parse_label("Office.") == "office"
    assert _parse_label("data center") == "data center"
    assert _parse_label("This property is a self-storage facility") == "self-storage"
    assert _parse_label("ambiguous nonsense") is None


def test_fleiss_kappa_perfect_agreement():
    # 5 items × 3 raters, all agree on "office"
    a = [["office", "office", "office"]] * 5
    k = fleiss_kappa_from_assignments(a)
    assert k == 1.0


def test_fleiss_kappa_chance_agreement_low():
    # 4 items, 3 raters, completely random across 4 categories
    a = [
        ["office", "industrial", "retail"],
        ["industrial", "retail", "office"],
        ["retail", "office", "industrial"],
        ["office", "retail", "industrial"],
    ]
    k = fleiss_kappa_from_assignments(a)
    assert k < 0.20


def test_p0_k4_pass_at_threshold():
    res = p0_k4_decision(kappa=KAPPA_BULK_MIN)
    assert res["ok"] is True


def test_p0_k4_fail_below_threshold():
    res = p0_k4_decision(kappa=0.50)
    assert res["ok"] is False
    assert res["trigger"] == "P0-K4"


def test_p0_k4b_pass_at_threshold():
    res = p0_k4b_decision(kappa_fallback=KAPPA_FALLBACK_MIN)
    assert res["ok"] is True


def test_p0_k4b_fail_below_threshold():
    res = p0_k4b_decision(kappa_fallback=0.60)
    assert res["ok"] is False
    assert res["trigger"] == "P0-K4b"


def test_vendor_distinct_class_sanity_pass():
    # 3 vendors each emit 5 distinct classes
    results = []
    for v in VENDOR_BULK:
        for c in CLASSES_8[:5]:
            results.append(ClassificationResult(vendor=v, property_id="p", label=c, raw_response=c))
    sanity = vendor_distinct_class_sanity(results)
    assert sanity["ok"] is True
    assert all(c >= VENDOR_DISTINCT_CLASSES_MIN for c in sanity["per_vendor"].values())


def test_vendor_distinct_class_sanity_fail():
    results = [
        ClassificationResult(vendor=VENDOR_BULK[0], property_id="p", label="office", raw_response="office")
    ] * 10
    sanity = vendor_distinct_class_sanity(results)
    assert sanity["ok"] is False


class _StubClient:
    def __init__(self, response: str):
        self.response = response
        self.calls: list[dict] = []

    def complete(self, model: str, prompt: str, max_tokens: int = 8, temperature: float = 0.0) -> str:
        self.calls.append({"model": model, "prompt_head": prompt[:80]})
        return self.response


def test_classify_single_uses_stub_client():
    stub = _StubClient("retail")
    res = classify_single(
        VENDOR_BULK[0],
        property_record={"name": "Mall A", "location": "X, NY",
                         "property_type_freetext": "shopping center",
                         "gross_leasable_sqft": 500000, "occupancy_pct": 92.0},
        client=stub,
    )
    assert res.label == "retail"
    assert stub.calls[0]["model"] == VENDOR_BULK[0]
