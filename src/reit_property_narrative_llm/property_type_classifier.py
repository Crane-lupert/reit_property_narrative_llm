"""Property-type classifier — 8-class categorical (B1 Lock E ordinal-not-directional).

Class set: office / industrial / retail / apartment / healthcare / data center / hotel / self-storage

LLM strategy (CLAUDE-AVOIDANCE — 사용자 명시 요청):
- Tier-1 bulk 3-vendor: Gemma 3 27B + Llama 3.3 70B + DeepSeek V3.2
- Tier-2 fallback: Qwen 3.5 235B → DeepSeek V4-Pro
- Claude (Opus/Sonnet/Haiku) 호출 금지 — `_assert_not_claude` 하드 가드

κ check:
- P0-K4: 3-vendor Fleiss κ ≥ 0.60 on n=20 pilot
- P0-K4b: Qwen self-consistency κ ≥ 0.65 fallback
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

_COORD_SUTILS = Path("<internal>/portfolio-coordination/shared-utils")
if str(_COORD_SUTILS) not in sys.path:
    sys.path.insert(0, str(_COORD_SUTILS))


CLASSES_8 = (
    "office", "industrial", "retail", "apartment",
    "healthcare", "data center", "hotel", "self-storage",
)

VENDOR_BULK = (
    "google/gemma-3-27b-it",
    "meta-llama/llama-3.3-70b-instruct",
    "deepseek/deepseek-v3.2",
)
VENDOR_FALLBACK_PRIMARY = "qwen/qwen3.5-235b-a22b"
VENDOR_FALLBACK_SECONDARY = "deepseek/deepseek-v4-pro"

CLAUDE_BANNED_PREFIX = ("anthropic/claude", "claude-")

KAPPA_BULK_MIN = 0.60
KAPPA_FALLBACK_MIN = 0.65
VENDOR_DISTINCT_CLASSES_MIN = 4  # B1 Lock F

PROMPT_TEMPLATE = """You classify REIT properties into ONE of 8 categories.

Categories (pick exactly one, lowercase):
- office: corporate office buildings
- industrial: warehouses, logistics, distribution
- retail: shopping centers, malls, free-standing stores
- apartment: multi-family residential
- healthcare: medical office, senior housing, hospital
- data center: server colocation facilities
- hotel: hospitality, lodging
- self-storage: individual storage units

Input property metadata:
Name: {name}
Location: {location}
Property-type free-text from filing: {property_type_freetext}
Gross leasable sqft: {gross_leasable_sqft}
Occupancy: {occupancy_pct}%

Respond with ONLY the category label (one of the 8 lowercase strings)."""


@dataclass
class ClassificationResult:
    vendor: str
    property_id: str
    label: str
    raw_response: str


def _assert_not_claude(vendor: str) -> None:
    v = vendor.lower()
    for banned in CLAUDE_BANNED_PREFIX:
        if v.startswith(banned):
            raise ValueError(
                f"CLAUDE-AVOIDANCE violation: model '{vendor}' starts with '{banned}'. "
                f"Use cheap-model ensemble or Qwen/DeepSeek fallback."
            )


def _parse_label(text: str) -> str | None:
    if not text:
        return None
    norm = text.strip().lower().splitlines()[0].strip().strip(".,'\" ")
    if norm in CLASSES_8:
        return norm
    for c in CLASSES_8:
        if c in norm:
            return c
    return None


def _extract_text_from_response(resp) -> str:
    """OpenRouterClient.complete returns dict (choices/usage); stub clients
    may return plain strings. Handle both. Guarantees non-None return."""
    if resp is None:
        return ""
    if isinstance(resp, str):
        return resp
    if isinstance(resp, dict):
        try:
            content = resp["choices"][0]["message"]["content"]
            return content if content is not None else ""
        except (KeyError, IndexError, TypeError):
            return str(resp)
    return str(resp)


def classify_single(vendor: str, property_record: dict, client=None) -> ClassificationResult:
    _assert_not_claude(vendor)
    prompt = PROMPT_TEMPLATE.format(**{
        "name": property_record.get("name", ""),
        "location": property_record.get("location", ""),
        "property_type_freetext": property_record.get("property_type_freetext", ""),
        "gross_leasable_sqft": property_record.get("gross_leasable_sqft", ""),
        "occupancy_pct": property_record.get("occupancy_pct", ""),
    })
    if client is None:
        from shared_utils.openrouter_client import OpenRouterClient  # type: ignore
        client = OpenRouterClient(project="reit_property_narrative_llm")
    resp = client.complete(model=vendor, prompt=prompt, max_tokens=8, temperature=0.0)
    raw_text = _extract_text_from_response(resp)
    label = _parse_label(raw_text) or "office"
    return ClassificationResult(
        vendor=vendor,
        property_id=str(property_record.get("name", "")),
        label=label,
        raw_response=raw_text,
    )


def ensemble_classify(
    property_record: dict,
    vendors: tuple[str, ...] = VENDOR_BULK,
    client=None,
) -> list[ClassificationResult]:
    return [classify_single(v, property_record, client=client) for v in vendors]


def fleiss_kappa_from_assignments(assignments: list[list[str]]) -> float:
    """Fleiss κ over items × raters."""
    import numpy as np

    if not assignments:
        return float("nan")
    n_items = len(assignments)
    n_raters = len(assignments[0])
    cats = sorted({lbl for row in assignments for lbl in row})
    M = np.zeros((n_items, len(cats)), dtype=int)
    cat_idx = {c: i for i, c in enumerate(cats)}
    for i, row in enumerate(assignments):
        for lbl in row:
            M[i, cat_idx[lbl]] += 1
    Pi = (M.astype(float) ** 2).sum(axis=1)
    Pi = (Pi - n_raters) / (n_raters * (n_raters - 1))
    P_bar = Pi.mean()
    p = M.sum(axis=0) / (n_items * n_raters)
    Pe_bar = (p ** 2).sum()
    if Pe_bar == 1.0:
        return 1.0
    return float((P_bar - Pe_bar) / (1.0 - Pe_bar))


def p0_k4_decision(kappa: float, kappa_min: float = KAPPA_BULK_MIN) -> dict:
    ok = kappa >= kappa_min
    return {
        "ok": ok,
        "kappa": kappa,
        "kappa_min": kappa_min,
        "trigger": None if ok else "P0-K4",
        "next_action": "PASS" if ok else "retry up to 2; then activate P0-K4b (NOT Claude)",
    }


def p0_k4b_decision(kappa_fallback: float, kappa_min: float = KAPPA_FALLBACK_MIN) -> dict:
    ok = kappa_fallback >= kappa_min
    return {
        "ok": ok,
        "kappa_fallback": kappa_fallback,
        "kappa_min": kappa_min,
        "trigger": None if ok else "P0-K4b",
        "next_action": "Qwen 3.5 235B PASS — single-oracle gold standard" if ok
                       else "Try DeepSeek V4-Pro secondary; final fail → abandon P0-K4 final (CLAUDE 호출 금지)",
    }


def vendor_distinct_class_sanity(results: list[ClassificationResult]) -> dict:
    by_vendor: dict[str, set[str]] = {}
    for r in results:
        by_vendor.setdefault(r.vendor, set()).add(r.label)
    counts = {v: len(s) for v, s in by_vendor.items()}
    ok = all(c >= VENDOR_DISTINCT_CLASSES_MIN for c in counts.values())
    return {
        "ok": ok,
        "min_required": VENDOR_DISTINCT_CLASSES_MIN,
        "per_vendor": counts,
        "trigger": None if ok else "B1-Lock-F-vendor-sanity",
    }


__all__ = [
    "CLASSES_8",
    "CLAUDE_BANNED_PREFIX",
    "ClassificationResult",
    "KAPPA_BULK_MIN",
    "KAPPA_FALLBACK_MIN",
    "PROMPT_TEMPLATE",
    "VENDOR_BULK",
    "VENDOR_DISTINCT_CLASSES_MIN",
    "VENDOR_FALLBACK_PRIMARY",
    "VENDOR_FALLBACK_SECONDARY",
    "_assert_not_claude",
    "classify_single",
    "ensemble_classify",
    "fleiss_kappa_from_assignments",
    "p0_k4_decision",
    "p0_k4b_decision",
    "vendor_distinct_class_sanity",
]
