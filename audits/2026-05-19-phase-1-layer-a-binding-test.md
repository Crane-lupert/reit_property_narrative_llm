# F2 reit_property_narrative_llm — Phase 1 Layer A Binding Test (CAR)

**작성일**: 2026-05-19 (turn 3 continuation, post wake-up)
**Audit type**: Phase 1 Layer A first BINDING test execution (CAR-based)
**Status**: **ambiguous P1-K1 trigger** — 0/24 cells PASS Bonferroni-24, but cell n_min=20 lock (F1-1) NOT met → user decision required
**Trigger**: CRSP ticker join + CAR computation operational

---

## §1 CAR computation — pipeline operational

1. **cik → permno mapping**: 35 firms with occupancy panel → 29 (83%) joined via gvkey → comp.names.tic → CRSP dsenames.ticker → permno
2. **CRSP daily returns**: 72,390 rows across 24 permnos (2010-2024)
3. **FF factors_daily**: 4,024 rows, no missing factor for our window
4. **CAR T+1..T+30/60/90 trading days, market-adjusted** (`ret - mktrf - rf`):
   - n=117 events for 30d/60d
   - n=50 events for 90d (some recent filings have <90 days post-filing data)
   - Mean CAR slightly negative: -2.1% (30d), -3.2% (60d), -2.1% (90d) — sample skewed to 2023-2024 filings during REIT sector decline

---

## §2 Layer A Bonferroni-24 cell t-test on CAR

K=24, α=0.05, per-cell α'=0.05/24=0.00208, critical |t| (df-dependent) at df=∞ ≈ 3.09.

**Cells with sufficient sample (n≥9)**:
| Cell | n | mean CAR | t | p (uncorrected) | crit |t| (Bonf) | PASS |
|---|---:|---:|---:|---:|---:|:---:|
| 30d retail × optimistic | 14 | -3.19% | -1.76 | **0.10** | 3.83 | ✗ |
| 60d retail × optimistic | 14 | -4.32% | -1.65 | 0.12 | 3.83 | ✗ |
| 30d retail × cautious | 9 | -6.53% | -1.34 | 0.22 | 4.47 | ✗ |
| 30d industrial × optimistic | 14 | +2.47% | +1.22 | 0.24 | 3.83 | ✗ |

**All other cells**: n < 4, mostly n=0-2 (residential cells empty, office cells sparse).

**Cells PASS Bonferroni-24: 0/24**

### 2.1 Strict mechanical reading: P1-K1 FIRE

P1-K1 per launch §6: *"Bonferroni-24 PASS < 6 cells → frozen-two-layer close"*

0 < 6 → **P1-K1 fires mechanically**.

### 2.2 Contextual reading: F1-1 cell-minority precondition NOT met

Launch §0.5 lock: *"Cell minority n minimum | 20 | per Bonferroni cell, dedup-by-default per (cik, fiscal_quarter, property_type_pair)"*

Our cells observed: 0, 1, 2, 9, 14 — none reach n_min=20. 8 of 24 cells have n=0 (empty).

**Effective situation**: the binding test was RUN on a sample that violates its own pre-condition. This is more like *"test deferred — insufficient sample"* than *"test executed and failed"*.

### 2.3 P1-K5 (Lock violation) — NOT FIRE

P1-K5 enumerates: *"Day 5 lookahead lock OR Lock A/B/D/E 위반 → frozen-two-layer"*

Lock list (§0.5):
- Lock A/B (F6 dedup) — ON, no violation
- Lock D (structured first) — ON, 38K property rows extracted from real `<table>` parsing
- Lock E (ordinal not directional) — ON, tone -2..+2 preserved

F1-1 minority n_min=20 is NOT in the A/B/D/E enumeration. So P1-K5 does not fire on this basis.

But F1-1 IS a documented Lock in §0.5. Whether its violation triggers P1-K5 is **interpretive**.

---

## §3 Directional finding (descriptive, not binding)

Despite no cell clearing Bonferroni-24, the **directional pattern** is interesting:

**Retail × Optimistic** (n=14, both horizons):
- 30d mean CAR: **-3.2%**, t=-1.76 (uncorrected p=0.10)
- 60d mean CAR: **-4.3%**, t=-1.65 (uncorrected p=0.12)
- **Direction consistent with Scenario A SHORT thesis** (optimistic tone → subsequent negative repricing)

**Office × Optimistic** (n=2, 30d): mean +11% (too few events; not interpretable)

**Industrial × Optimistic** (n=14, 30d): mean +2.5%, opposite direction.

**Retail × Cautious** (n=9, 30d): mean -6.5% — both tone-cautious AND negative CAR, but this is *aligned* not disagreement.

### 3.1 What this descriptive direction suggests

IF the retail × optimistic cell were properly powered (n=20+ with cluster-bootstrap SE), the directional sign-flip (positive tone followed by ~3-4% negative return over 30-60d) is the *exact* Scenario A SHORT pattern the thesis predicts.

This is consistent with the launch design's hypothesis: REITs whose management is publicly optimistic but whose underlying operating metrics suggest weakness experience subsequent downside repricing.

**BUT — this is descriptive only**. The cell minority n lock exists precisely to prevent making claims on undersampled cells.

---

## §4 Decision required from user

Three possible interpretations of current state:

| Option | Justification | Action |
|---|---|---|
| **A. Strict P1-K1 FIRE** | 0/24 PASS Bonferroni < 6 lock; launch §6 explicit | Commit FROZEN_TWO_LAYER.md + minimal postmortem + meta-harness reception audit |
| **B. F1-1 violation = test deferred, NOT FAIL** | Cell n_min=20 pre-condition not met; test wasn't valid to begin with | Continue autopilot: daemon expansion to 200+ firms + occupancy quality fix + re-run Layer A |
| **C. Hybrid — Phase 1 FROZEN with descriptive direction documented** | Strict reading mechanically fires; descriptive direction (retail × optimistic SHORT) is interesting enough to preserve for next-instance design | Commit FROZEN_TWO_LAYER.md noting directional finding as recovery anchor for next Real Estate pod instance |

**Recommendation (autopilot agent's reading)**:
- The strict reading is mechanically correct
- BUT applying P1-K1 at this stage feels premature because:
  - F1-1 cell minority lock NOT met (we know we under-sampled)
  - Daemon is actively expanding the universe (cache state grew from 31→124 firms over this session)
  - Occupancy quality issue is identified and fixable
  - 14-day Phase 1 EOD plan (launch §3) was Day 8; we're at Day 1 wall-clock
- Honest framing: **"Phase 1 binding test executed early on insufficient sample, technically fires P1-K1 but pre-condition fail rather than effect-size fail"**

**This requires explicit user decision**. The autopilot has gone as far as it can without making an interpretive call on whether to declare Phase 1 close.

---

## §5 Lock invariants status (post binding test)

| Lock | Status |
|---|---|
| F6 Lock A — dedup-by-default | ON |
| F6 Lock B — cross-check ratio | ON |
| F6 Lock C — self-correction | not yet triggered (no PASS state to correct) |
| B1 Lock D — structured 10-K first | PASS (38K rows from real `<table>`) |
| B1 Lock E — ordinal not directional | PASS (tone -2..+2 preserved) |
| B1 Lock F — vendor sanity ≥4/8 ≥3/5 | PASS (8/8 + 5/5) |
| B1 Lock G — z-rebin prohibition | ON |
| **B1 Lock H 변형 — CLAUDE-AVOIDANCE** | **PASS** (0 Claude API calls, 3,832 cheap-model calls) |
| **F1-1 — cell minority n ≥ 20** | **VIOLATED** (cells observed n=0..14, max=14 vs lock=20) |
| B2 Lock 5 Gate K Phase 1.5 | not yet invoked |
| B2 Lock 6 warning | code wired, would fire IF Layer A passed (which it didn't) |
| LT-1 (168h cap) | ~5h elapsed |
| **LT-1 budget cap ($15)** | **$0.59 / $15 (3.9%)** |
| LT-5 fake validator block | binding test result locked in commit + audit JSON file |

---

## §6 작성 / 서명

- 작성자: F2 autopilot agent
- 작성일: 2026-05-19 (turn 3 continuation post wake-up)
- LT-1 elapsed: ~5h / 168h
- Budget: $0.59 / $15 (3.9%)
- Status: **Phase 1 Layer A binding test EXECUTED on insufficient sample (F1-1 violation)** — 0/24 cells PASS, descriptive direction observed (retail × optimistic 30d CAR -3.2%, t=-1.76 uncorrected) but no formal PASS. **User decision required**: P1-K1 mechanical close vs continue autopilot with universe expansion.
- 다음 audit (조건부):
  - Option A: FROZEN_TWO_LAYER.md + postmortem
  - Option B: Phase 1 continuation audit after daemon expansion + occupancy quality fix + re-run
