"""Narrative tone extractor tests — 5-class ordinal, B1 Lock E."""
from __future__ import annotations

from reit_property_narrative_llm.narrative_tone_extractor import (
    TONE_CLASSES,
    ToneResult,
    VENDOR_DISTINCT_TONES_MIN,
    _parse_score,
    aggregate_to_consensus,
    score_single,
    vendor_distinct_tone_sanity,
)
from reit_property_narrative_llm.property_type_classifier import VENDOR_BULK


def test_tone_classes_set():
    assert TONE_CLASSES == (-2, -1, 0, 1, 2)


def test_parse_score_clamps_to_range():
    assert _parse_score("-2") == -2
    assert _parse_score("2") == 2
    assert _parse_score("3") == 2  # clamp
    assert _parse_score("-9") == -2  # clamp
    assert _parse_score("") == 0
    assert _parse_score("0") == 0
    assert _parse_score("the answer is 1") == 1


def test_aggregate_to_consensus_median():
    rs = [
        ToneResult(vendor="a", cik="0", fiscal_quarter="q", property_type="office", score=-1, raw_response=""),
        ToneResult(vendor="b", cik="0", fiscal_quarter="q", property_type="office", score=1, raw_response=""),
        ToneResult(vendor="c", cik="0", fiscal_quarter="q", property_type="office", score=1, raw_response=""),
    ]
    assert aggregate_to_consensus(rs) == 1


def test_aggregate_to_consensus_empty():
    assert aggregate_to_consensus([]) == 0


def test_vendor_distinct_tone_sanity_pass():
    rs = []
    for v in VENDOR_BULK:
        for s in (-2, -1, 0, 1, 2):
            rs.append(ToneResult(vendor=v, cik="0", fiscal_quarter="q",
                                 property_type="office", score=s, raw_response=""))
    sanity = vendor_distinct_tone_sanity(rs)
    assert sanity["ok"] is True
    assert all(c >= VENDOR_DISTINCT_TONES_MIN for c in sanity["per_vendor"].values())


def test_vendor_distinct_tone_sanity_fail():
    rs = [
        ToneResult(vendor=VENDOR_BULK[0], cik="0", fiscal_quarter="q",
                   property_type="office", score=0, raw_response="")
    ] * 10
    sanity = vendor_distinct_tone_sanity(rs)
    assert sanity["ok"] is False


class _StubClient:
    def __init__(self, response: str):
        self.response = response

    def complete(self, model: str, prompt: str, max_tokens: int = 4, temperature: float = 0.0) -> str:
        return self.response


def test_score_single_stub_client():
    res = score_single(
        VENDOR_BULK[0], cik="0", fiscal_quarter="2020Q2",
        property_type="office",
        commentary="We see exceptional demand for office space.",
        client=_StubClient("2"),
    )
    assert res.score == 2
