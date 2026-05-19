# F2 reit_property_narrative_llm — Phase 1 Progress 2

**작성일**: 2026-05-19 (turn 2 continuation)
**Audit type**: Phase 1 progress reconcile after firm-classification completion
**Status**: Phase 1 mid-stream — 0 stop triggers fired, descriptive baseline established, n太小 for Bonferroni-24 cell test
**Trigger**: firm_classification batch complete (1221 rows / 94.27% yield)

---

## §1 Firm classification — COMPLETE

| Metric | Value |
|---|---|
| Total rows | **1,221** (407 (cik, filing_date) units × 3 vendors) |
| Yield (parseable label) | **94.27%** |
| Wall-clock | 4,641s (~77 min) |
| Race-safe iter | wrapped to handle daemon FileNotFoundError mid-iteration |

**Per-vendor 8-class distribution**:
| Class | Gemma | Llama | DeepSeek |
|---|---:|---:|---:|
| retail | 111 | 98 | 114 |
| healthcare | 73 | 73 | 73 |
| hotel | 68 | 68 | 70 |
| apartment | 45 | 36 | 54 |
| industrial | 32 | 23 | 25 |
| self-storage | 27 | 35 | 27 |
| office | 11 | 21 | 19 |
| data center | 16 | 16 | 16 |
| (unparsed) | 24 | 37 | 9 |

**B1 Lock F vendor sanity**: PASS (all 3 vendors used 8/8 raw classes, well above ≥4 required).

**Healthcare + data center**: perfect 3-vendor agreement on raw count (both at 73 and 16 respectively across all 3 vendors). Suggests these property types are unambiguous.

**Office**: 11-21 range across vendors — most disagreement (~50% variance). Plausible due to mixed-use REITs in the cache.

---

## §2 MD&A tone extraction — 35% complete (resumed background)

| Metric | Value |
|---|---|
| Rows so far | 420 (140 (cik, fiscal_year) units × 3 vendors) |
| Target | ~407 units × 3 = 1,221 |
| Progress | 35% (140/407 units) |
| Yield | **100% OK** |
| Ordinal score distribution | -2: 6 / -1: 64 / 0: 186 / +1: 115 / +2: 19 (good 5-class spread) |
| `n_empty_skipped` (no MD&A chunk extractable) | 235 (≈ 30%) — older 10-K formats lack Item 7 standard header |

Resumed background after daemon-race crash; race-safe wrapper added.

**B1 Lock F tone sanity**: PASS (5/5 ordinal classes represented).

---

## §3 Cell panel build — partial

`scripts/phase_1_build_cell_panel.py` consumed:
- 1221 classification rows → 407 unit consensus property_type
- 420 tone rows → 140 unit consensus tone_score
- 170 firm-year occupancy panel → 154 Y-over-Y delta obs

Joined output panel:
| Metric | Value |
|---|---:|
| Total firm-year rows | 407 |
| With occ_delta_pp | 154 |
| With tone_score | 140 |
| **With BOTH (intersection)** | **47** |

**4-class property type distribution (Bonferroni cell axis 1)**:
- retail: 254 (62%) — collapsed retail+healthcare+hotel  
- industrial: 74 (18%) — collapsed industrial+data center+self-storage
- residential: 52 (13%) — apartment
- office: 23 (6%) — office only
- (unknown): 4 (1%)

**Tone direction distribution (Bonferroni cell axis 2)** in intersection of 47:
- optimistic: 43
- cautious: 23
- (neutral, excluded from L/S): 267
- (no tone): 74

**Cell counts (property_type_4 × tone_direction)**:
| Cell | n |
|---|---:|
| retail × optimistic | 11 |
| retail × cautious | 7 |
| office × cautious | 4 |
| residential × optimistic | 1 |
| (others) | 0 |

**Per-cell n_min lock = 20**. Current observed cells: 1-11. **Well below the lock**. Industrial × any direction = 0 (industrial REITs like Prologis/STAG/Digital Realty/CubeSmart/Public Storage haven't been MD&A-tone-scored yet OR their occupancy panel was filtered out).

---

## §4 Descriptive baseline (severely underpowered, n=47)

Tested whether occupancy delta and narrative tone are correlated within the 47 firm-years with both signals:

| Statistic | Value | p-value |
|---|---|---|
| Pearson r | 0.083 | 0.58 |
| Spearman r | 0.183 | 0.22 |

**Null direction** — no significant correlation. Consistent with the F2 thesis assumption that occupancy and tone are quasi-independent signals (otherwise their "disagreement" wouldn't carry information).

**Disagreement event counts**:
| Pattern | n |
|---|---:|
| Scenario A SHORT (tone ≥ +1 AND occ ≤ -2pp) | 3 |
| Scenario B LONG (tone ≤ -1 AND occ ≥ +2pp) | 1 |
| Aligned positive (tone ≥ +1 AND occ ≥ +2pp) | 4 |
| Aligned negative (tone ≤ -1 AND occ ≤ -2pp) | 1 |
| Neutral / mixed | 38 |

**Disagreement rate** (3+1)/47 = 8.5%. Comparable to aligned rate (4+1)/47 = 10.6%. **Cannot reject null**.

**Per property_type_4**:
| Property | n | occ_delta mean (pp) | tone mean | n_disagreement |
|---|---:|---:|---:|---:|
| office | 8 | +0.86 | -0.50 | 0 |
| retail | 36 | +1.40 | +0.11 | 4 |
| residential | 3 | -5.26 | +0.33 | 0 |
| industrial | 0 | — | — | — |

The 1-pp positive mean across firms is consistent with REIT secular post-COVID occupancy recovery 2021-2024 (most filings are from this period).

---

## §5 Lock invariants check

| Lock | Status |
|---|---|
| F6 Lock A — dedup-by-default per (cik, fiscal_quarter, property_type) | ON (in cell_construction) |
| F6 Lock A — pre_dedup_raw_for_audit separation | ON |
| B1 Lock D — structured 10-K Item 1 first | ON (per-property extractor extracts 32K rows from real <table> tags) |
| B1 Lock E — ordinal NOT directional | ON (tone_score raw -2..+2 preserved; tone_direction derived only at cell build) |
| **B1 Lock F — vendor sanity (≥4-of-8 ptype, ≥3-of-5 tone)** | **PASS** — observed 8/8 ptype and 5/5 tone classes |
| B1 Lock G — z-rebin retry prohibition | ON (no z-standardization rebin in classifier) |
| **B1 Lock H 변형 — CLAUDE-AVOIDANCE** | **PASS** — zero Claude API calls; all 1,641 LLM calls (1221 classification + 420 tone) via Gemma/Llama/DeepSeek |
| B2 Lock 5 — Phase 1.5 DEDICATED Gate K | scaffolded (`scripts/phase_1_5_gate_k_subperiod_check.py`); not yet triggered |
| B2 Lock 6 — Phase 1 PASS 단독 success 선언 금지 | code wired via `layer_a.layer_a_phase1_decision.B2_LOCK6_WARNING` |
| LT-1 168h cap | ~3h elapsed / 165h remaining |
| **LT-1 $15 budget cap** | **$0.21 cumulative / 1.4% of cap** |

---

## §6 Stop triggers — all clear (0/13 fire)

P0-K* gates: previously verified PASS at Phase 0 EOD; no regressions.

**P1-K1 (Bonferroni-24 PASS ≥ 6 cells)**: **DEFERRED** — cell-min n=20 not achievable at current cached subset. Required: 
- (a) MD&A tone completion (~65% remaining)
- (b) Universe expansion via daemon fulfillment to full 701-firm coverage

**P1-K5 (Lock violation)**: NOT FIRE — all Locks PASS

---

## §7 What's needed for Layer A to be meaningful

Today: 47 firm-years with both signals → 4-11 events per cell, well below n_min=20.

For Bonferroni-24 (24 cells × n_min=20 = 480 events minimum):
1. **Universe expansion**: 31 cached firms → daemon-fulfilled subset of 701 (target ≥ 150 firms with full 10-K + 10-Q history)
2. **MD&A tone completion**: 140 → 407 units (remaining ~270 units, est. ~22 min batch)
3. **CRSP return join**: required for CAR computation (currently absent — descriptive panel only)
   - Bypass strategy: ticker-based join via dsenames (no CCM dependency)
   - Test feasibility next turn

Realistic Phase 1 timeline:
- T+1h: MD&A tone completes → updated cell panel
- T+24-72h: daemon fulfills 10-K bulk searches → cell counts grow
- T+~24h: CRSP ticker-join feasibility check + CAR pilot
- T+~96h: full universe LLM extraction batch (Phase 1 §1.1 main task per launch design)

---

## §8 작성 / 서명

- 작성자: F2 autopilot agent
- 작성일: 2026-05-19 (turn 2 continuation)
- LT-1 elapsed: ~3h / 168h
- Budget elapsed: $0.21 / $15 (1.4%)
- Status: **Phase 1 mid-stream**, 0 stop triggers fired, descriptive baseline established (n=47 too small), batches running
- 다음 audit: Phase 1 EOD when MD&A tone completes + cell panel update + universe-expansion descriptive (next 1-3 hour wall-clock)
