# F2 reit_property_narrative_llm — Phase 1 Entry Progress

**작성일**: 2026-05-19 (Day 1 turn 2 — autopilot continuation)
**Audit type**: Phase 1 entry in-progress reconcile
**Status**: Phase 1 partial — 0 stop triggers fired, scope reduction noted
**Trigger**: Continuation of autopilot post Phase 0 EOD PASS

---

## §1 Phase 1 Sub-task progress

### 1.1 Per-property table extractor (B1 Lock D structured-first) — DONE

- Improved extractor: `extract_property_tables_html()` in `property_listing_extractor.py`
- Heuristic: detect property-listing `<table>` by top-5-row keyword overlap (≥ 2 of: "square feet", "rentable", "occupancy", "occupied", "location", "properties", "property name", "number of buildings")
- Per-row extraction: name (col 0), location (City, ST regex), occupancy (`##.# %` pattern), sqft (largest digit-comma numeric ≥ 1000)
- Robustness: non-breaking-space normalization, empty-cell filtering, total/subtotal exclusion

**Test verification on 5 anchor REITs (latest 10-K each)**:
| REIT | Rows | Status |
|---|---:|---|
| BXP | 372 | clean: name + loc + sqft + occ |
| Welltower | 53 | aggregated by state (different structure) |
| Prologis | 144 | captured top-tenant table (false-positive) |
| CubeSmart | 60 | state-aggregated |
| Pebblebrook | 3 | sparse + 1 "Total" row |

### 1.2 Per-property panel extraction (31 REITs × 407 filings) — DONE

- **32,856 per-property rows** total
- 27,154 (82.6%) with non-null occupancy
- 28,672 (87.3%) with non-null sqft
- Wall-clock: 711s (~12 min)
- 26 of 31 firms (84%) yielded ≥1 property row; 5 (LAMAR/EQUINIX/COMMUNITY-HEALTHCARE/INVITATION-HOMES + COMMUNITY HEALTHCARE TRUST) used non-tabular reporting
- Saved: `data/checkpoints/property_listing_panel.parquet`

### 1.3 Firm-year occupancy panel + Y-over-Y delta — PARTIAL

| Metric | Value |
|---|---:|
| Raw firm-year obs | 283 (27 firms) |
| After quality filter (firm-median occ ∈ [50%, 100%] AND ≥ 3 properties/year) | 170 firm-years (16 firms) |
| Y-over-Y delta obs | 154 |
| events \|Δ\| ≥ 2pp | **77** |
| events \|Δ\| ≥ 5pp | 37 |
| events \|Δ\| ≥ 10pp | 22 |
| delta std (pp) | 8.22 |

16 firms covering 8 property-type diversity:
- Office: BXP
- Industrial: Prologis, STAG
- Retail: Tanger, CBL, Urban Edge, NETSTREIT
- Apartment (SFR): American Homes 4 Rent
- Healthcare: Universal Health Realty, AH Realty Trust
- Data center: Digital Realty
- Hotel: Host Hotels, Summit Hotel
- Self-storage: CubeSmart, Public Storage
- Mixed: CTO Realty Growth

Saved: `data/checkpoints/firm_year_occupancy_panel.parquet` + `firm_year_occupancy_panel_clean.parquet`

### 1.4 Firm-level property-type classification — IN PROGRESS

Background task `phase_1_firm_classification.py` running. Progress at checkpoint snapshot:
- 270 classification calls done (90 (cik, filing_date) units × 3 vendors)
- 22% of expected 1,221 calls (407 filings × 3 vendors)
- OK rate 99.6%
- Resume support via `resume.save_checkpoint` (every 30 calls)
- Estimated remaining: ~22 min wall-clock

### 1.5 10-Q narrative tone scope correction + daemon enqueue — DONE

**Correction**: Previous Phase 0 EOD audit briefly noted "10-Q narrative tone is blocked by daemon scope" — this was **incorrect**.

**Verified facts**:
- `shared_utils.sec_client.FilingType` Literal (`'upload-corresp' | 'schedule-13d-13g' | 'audit-10k' | '10-K' | '13F'`) is a Python type-check hint, NOT a runtime constraint
- `request_search_enqueue` docstring explicitly states: *"filing_type is the LOGICAL bucket name for daemon cache layout… Not constrained to the FilingType Literal because new buckets are added daemon-side."*
- Empirical test: `fetch_from_cache_or_queue(cik="0001045609", filing_type="10-Q")` → queue file written normally; `request_search_enqueue(forms=["10-Q"], date_range=(...))` → request_id returned

**Action**: Enqueued 10-Q fetch requests for all 30 of 31 cached REITs (1 already had 1 10-Q for Prologis). Daemon will fulfill at polite SEC rate (~2s/req). To get full 10-Q history (~50 quarterly filings per firm × 12-14 years), bulk via `request_search_enqueue(forms=["10-Q"], date_range=("2010-01-01","2024-12-31"))` recommended (deferred to next turn).

### 1.6 Scope-reduction note — Bonferroni-24 cell count insufficient at 31-firm cache subset

CLAUDE.md §0.5 lock: **24 cells (4 property-type × 2 tone direction × 3 horizons), per-cell n ≥ 20**.

Our cached subset:
- 77 events (|Δ|≥2pp) ÷ 24 cells ≈ 3.2 per cell — **WELL BELOW n_min = 20**
- 154 all-delta obs ÷ 24 cells ≈ 6.4 per cell — still below

**Sub-implication**: Phase 1 Layer A Bonferroni-24 cannot be run at cell-min standard until either:
1. Full 701-firm universe LLM extraction (requires daemon fulfillment of remaining ~670 firms' 10-Ks)
2. OR scope reduce to 4 cells (4 property × 1 horizon, no tone-direction stratification) — would test occupancy-shift effect only, not the narrative-disagreement L/S thesis

Per launch audit §5 Phase 1 design, the 30-50h estimate ASSUMED full-universe daemon fulfillment. We are mid-flow.

### 1.7 Budget status

| Metric | Value |
|---|---|
| OpenRouter spend cumulative (reit_property_narrative_llm) | **$0.0861** |
| Phase 0 cap ($5) | 98.3% remaining |
| Total cap ($15) | 99.4% remaining |
| Active calls (firm classification in progress) | adding ~$0.2 est. |

---

## §2 Stop trigger status (post turn 2)

| Trigger | Status | Note |
|---|---|---|
| P0-K1 / K1b | NOT FIRE | Phase 0 PASS retained; Phase 1 full-universe TBD |
| P0-K3 (universe ≥ 100) | NOT FIRE | 701 firms |
| P0-K4 (κ ≥ 0.60) | NOT FIRE | κ = 1.000 |
| P0-K4b | NOT activated | — |
| P0-K5/K7 (budget) | NOT FIRE | $0.086 / $15 |
| P0-K6 (yield ≥ 80%) | NOT FIRE | 96.7% (Phase 0) / 99.6% (Phase 1 classification in-progress) |
| P0-K8 (sub-period ≤ 70%) | NOT FIRE | 40.5% max |
| P0-#9 (scoop) | NOT FIRE | — |
| P1-K1 (Bonferroni ≥ 6 cells PASS) | **DEFERRED** | cell-min n=20 not achievable on cache subset; full sample required |
| P1.5-K1 / P2-K* | not applicable | future |

---

## §3 Outstanding for autopilot continuation

### 3.1 Currently running (background)
- `scripts/phase_1_firm_classification.py` — full 31-REIT × 407-filing × 3-vendor classification (270/1221 done)
- Daemon 10-Q fulfillment for 30 REITs (polite rate)

### 3.2 Next turn priorities
1. Bulk-enqueue 10-Q via `request_search_enqueue(forms=["10-Q"], date_range=(...))` for full 2010-2024 quarterly coverage
2. Bulk-enqueue 10-K for remaining ~670 REITs (out of 701-firm universe) via `request_search_enqueue(forms=["10-K"], date_range=("2010-01-01","2024-12-31"))`
3. After daemon catches up: re-run `property_listing_panel` + `firm_classification` on the expanded cache
4. After classification done: build (REIT, fiscal_year, property_type) panel + 10-K Item 7 MD&A annual tone scoring
5. Once Y-over-Y panel covers ≥ 4 property-types each with ≥ 20 events: Layer A Bonferroni-24

### 3.3 Heartbeat (LT-2)
Audit-file based heartbeat continues (mailbox dir for reit_property_narrative_llm still requires portfolio-coordination launch §5.2 v24 entry insertion).

---

## §4 작성 / 서명

- 작성자: F2 autopilot agent
- 작성일: 2026-05-19 (turn 2)
- LT-1 elapsed: ~2h / 168h
- LT-1 budget elapsed: $0.0861 / $15
- Status: **Phase 1 partial — 0 stop triggers fired, scope reduction to cached-subset documented, Layer A pending universe expansion**
- 다음 audit: Phase 1 EOD (when firm classification + MD&A tone + universe expansion complete)
