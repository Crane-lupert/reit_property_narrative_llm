"""Narrative tone extractor — 5-class ordinal -2..+2.

Input: management commentary about a property type (10-Q Item 2 MD&A + 10-K Item 7).
Output: ordinal score per (REIT, fiscal_quarter, property_type).

B1 Lock E discipline: ordinal NOT directional. Direction is derived only at
cell-construction; the upstream signal IS the ordinal.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .property_type_classifier import (
    KAPPA_BULK_MIN,
    VENDOR_BULK,
    _assert_not_claude,
)

TONE_CLASSES = (-2, -1, 0, 1, 2)
VENDOR_DISTINCT_TONES_MIN = 3

TONE_PROMPT_TEMPLATE = """Score the management's tone about THE SPECIFIC PROPERTY TYPE
on a 5-class ordinal scale:

-2 = strong negative ("severe pressure", "structural decline", "we are exiting")
-1 = cautious ("demand softening", "we are pruning underperforming assets")
 0 = neutral / mixed
+1 = optimistic ("solid demand", "constructive outlook")
+2 = strong positive ("robust fundamentals", "exceptional demand", "record")

Property type: {property_type}
Filing form: {form}
Fiscal quarter: {fiscal_quarter}

Commentary excerpt:
\"\"\"{commentary}\"\"\"

Reply with ONLY the integer score (-2, -1, 0, 1, or 2). No explanation."""


@dataclass
class ToneResult:
    vendor: str
    cik: str
    fiscal_quarter: str
    property_type: str
    score: int
    raw_response: str


_INT_PAT = re.compile(r"-?\d+")


def _parse_score(text: str) -> int:
    m = _INT_PAT.search(text or "")
    if not m:
        return 0
    v = int(m.group(0))
    return max(-2, min(2, v))


def score_single(
    vendor: str,
    cik: str,
    fiscal_quarter: str,
    property_type: str,
    commentary: str,
    *,
    form: str = "10-Q",
    client=None,
) -> ToneResult:
    _assert_not_claude(vendor)
    prompt = TONE_PROMPT_TEMPLATE.format(
        property_type=property_type,
        form=form,
        fiscal_quarter=fiscal_quarter,
        commentary=commentary[:4000],
    )
    if client is None:
        from shared_utils.openrouter_client import OpenRouterClient  # type: ignore
        client = OpenRouterClient(project="reit_property_narrative_llm")
    resp = client.complete(model=vendor, prompt=prompt, max_tokens=4, temperature=0.0)
    from .property_type_classifier import _extract_text_from_response
    raw_text = _extract_text_from_response(resp)
    return ToneResult(
        vendor=vendor,
        cik=cik,
        fiscal_quarter=fiscal_quarter,
        property_type=property_type,
        score=_parse_score(raw_text),
        raw_response=raw_text,
    )


def ensemble_score(
    cik: str,
    fiscal_quarter: str,
    property_type: str,
    commentary: str,
    vendors: tuple[str, ...] = VENDOR_BULK,
    client=None,
) -> list[ToneResult]:
    return [
        score_single(v, cik, fiscal_quarter, property_type, commentary, client=client)
        for v in vendors
    ]


def aggregate_to_consensus(results: list[ToneResult]) -> int:
    """Median of 3-vendor scores."""
    if not results:
        return 0
    import statistics
    med = statistics.median([r.score for r in results])
    return max(-2, min(2, int(round(med))))


def vendor_distinct_tone_sanity(results: list[ToneResult]) -> dict:
    by_vendor: dict[str, set[int]] = {}
    for r in results:
        by_vendor.setdefault(r.vendor, set()).add(r.score)
    counts = {v: len(s) for v, s in by_vendor.items()}
    ok = all(c >= VENDOR_DISTINCT_TONES_MIN for c in counts.values())
    return {
        "ok": ok,
        "min_required": VENDOR_DISTINCT_TONES_MIN,
        "per_vendor": counts,
        "trigger": None if ok else "B1-Lock-F-tone-sanity",
    }


__all__ = [
    "TONE_CLASSES",
    "TONE_PROMPT_TEMPLATE",
    "ToneResult",
    "VENDOR_DISTINCT_TONES_MIN",
    "aggregate_to_consensus",
    "ensemble_score",
    "score_single",
    "vendor_distinct_tone_sanity",
]
