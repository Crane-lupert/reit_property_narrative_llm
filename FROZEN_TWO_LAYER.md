# F2 reit_property_narrative_llm — FROZEN_TWO_LAYER

**Status**: `frozen-two-layer` (Phase 1 close)
**Close 결정일**: 2026-05-19
**Close 결정 사유**: P1-K1 mechanical fire (strict reading) — 사용자 명시 결정 (Option D)
**Close commit**: (this commit)
**External push**: NONE — governance gate per launch §8 (no `gh push` from F2)

---

## §1 Close 결정 요약

F2 Phase 1 Layer A binding test (Bonferroni-24 cell t-test on CAR) 결과:
- **0 / 24 cells PASS** at Bonferroni-corrected critical |t|
- Launch §6 P1-K1 lock: *"Bonferroni-24 PASS < 6 cells → frozen-two-layer close"*
- **Strict mechanical reading 채택** (사용자 명시 결정, Option D)

### 1.1 Test execution context (F1-1 cell-min violation pre-condition)

| Metric | Observed | Lock requirement |
|---|---:|---:|
| 24 cells observed | 8 cells with n=0; max n=14 | n_min=20 per cell (F1-1) |
| Cells × CAR joined | 117 events (30/60d), 50 (90d) | — |
| Cells with both tone direction AND CAR | 40 events | — |

F1-1 cell-minority lock (n_min=20) was NOT met for ANY of 24 cells. Strict mechanical P1-K1 reading was nonetheless applied — sample insufficiency does not waive the lock; it is what the lock was designed to prevent declaring success on.

### 1.2 Rejected alternatives

- **Option A (strict frozen-two-layer immediate)**: equivalent to chosen path — adopted
- **Option B (defer pending universe expansion)**: rejected — F1-1 violation IS the failure mode; post-hoc waiting for n to grow is also a form of researcher freedom
- **Option C (hybrid descriptive)**: implicitly adopted via §3 below (directional finding preserved as anchor for next instance, but NOT as F2 PASS claim)
- **Cherry-pick single cell + remove Bonferroni**: explicitly REJECTED — post-hoc cell selection equivalent to MSR (multiple-spec hunt) trap; would invalidate any inference. See `audits/2026-05-19-phase-1-layer-a-binding-test.md` §4

---

## §2 Final state (statistical results, LOCKED at this commit)

### 2.1 Bonferroni-24 cell t-test on CAR (binding result)

| Cell | n | mean CAR | t | crit |t| Bonf-24 | PASS |
|---|---:|---:|---:|---:|:---:|
| 30d office × cautious | 1 | NaN | NaN | NaN | ✗ |
| 30d office × optimistic | 2 | +11.03% | +1.36 | 305.58 | ✗ |
| 30d industrial × cautious | 0 | — | — | — | ✗ |
| 30d industrial × optimistic | 14 | +2.47% | +1.22 | 3.83 | ✗ |
| 30d retail × cautious | 9 | -6.53% | -1.34 | 4.47 | ✗ |
| 30d retail × optimistic | 14 | -3.19% | -1.76 | 3.83 | ✗ |
| 30d residential × cautious | 0 | — | — | — | ✗ |
| 30d residential × optimistic | 0 | — | — | — | ✗ |
| 60d office × cautious | 1 | NaN | NaN | NaN | ✗ |
| 60d office × optimistic | 2 | +12.37% | +2.66 | 305.58 | ✗ |
| 60d industrial × cautious | 0 | — | — | — | ✗ |
| 60d industrial × optimistic | 14 | -1.61% | -0.63 | 3.83 | ✗ |
| 60d retail × cautious | 9 | -4.71% | -0.67 | 4.47 | ✗ |
| 60d retail × optimistic | 14 | -4.32% | -1.65 | 3.83 | ✗ |
| 60d residential × * | 0 | — | — | — | ✗ |
| 90d office × cautious | 0 | — | — | — | ✗ |
| 90d office × optimistic | 2 | +12.85% | +1.23 | 305.58 | ✗ |
| 90d industrial × cautious | 0 | — | — | — | ✗ |
| 90d industrial × optimistic | 7 | +0.97% | +0.31 | 5.17 | ✗ |
| 90d retail × cautious | 2 | +9.42% | +1.51 | 305.58 | ✗ |
| 90d retail × optimistic | 3 | -6.95% | -0.70 | 21.87 | ✗ |
| 90d residential × * | 0 | — | — | — | ✗ |

**0 / 24 cells PASS Bonferroni-24**.

### 2.2 Descriptive direction (NOT BINDING — for transparency only)

Largest |t| descriptive cells (uncorrected, NO claim of significance):
- **30d retail × optimistic**: n=14, mean -3.19%, t=-1.76, 2-tailed p=0.103, 1-tailed p=0.051
- 60d retail × optimistic: n=14, mean -4.32%, t=-1.65, 2-tailed p=0.123
- 30d retail × cautious: n=9, mean -6.53%, t=-1.34, p=0.217

**These are descriptive only**. Bonferroni-24 lock is correctly NOT cleared. F1-1 cell-min lock is correctly NOT met.

---

## §3 Directional finding preserved as next-instance recovery anchor

Per Option D (사용자 결정), the directional pattern is preserved as a *hypothesis-generation* artifact for a future Real Estate pod instance, NOT as F2 PASS claim:

### 3.1 Recovery hypothesis (for NEXT instance, OOS test required)

**Primary hypothesis (K=1, pre-registration required at next-instance launch)**:
> *"REIT firms with property-type classification ∈ {retail, healthcare, hotel} (aggregated as `retail` under 8→4 map) AND management MD&A tone ≥ +1 (optimistic) at 10-K filing date will experience negative 30d market-adjusted CAR."*

### 3.2 Mechanism story (theory-grounded, plausible)

Three reinforcing mechanisms support the directional finding:

1. **Information asymmetry asymmetric**: Retail REIT management reports occupancy as "stable" but tenant negotiating power weakens (anchor tenant churn, mall vacancy, lease rollover at lower rent) — feeds quickly into prices via hard data, not narrative.

2. **"Doth protest too much"**: Secular e-commerce headwind generates baseline market skepticism for retail. Strong management optimism is interpreted as *defensive over-correction* — a red flag rather than a positive signal in retail (but normal in industrial / data center where secular tailwind is real).

3. **Tenant concentration risk historically under-reported**: Track record of retail REIT management announcing "tenant pipeline strong" shortly before anchor bankruptcy (Sears, Bed Bath & Beyond, Tuesday Morning, etc.) erodes narrative credibility relative to other property types.

### 3.3 Effect size (economically meaningful IF replicable)

- 30d CAR mean: -3.19%
- Annualized (12 turnovers, simple): ~-39%
- Sharpe (gross, naive): ~0.90
- Sharpe (net, est. after REIT bid-ask 30bp × 2 + impact 4bp + borrow 75bp + VNQ sleeve 5bp roundtrip): **~0.50-0.70** estimated
- **Above the 0.30 Layer D lock threshold** IF effect replicates OOS

### 3.4 NOT a claim — explicit caveats

- n=14 is below F1-1 cell minimum
- 2-tailed p=0.103 fails α=0.05 EVEN uncorrected
- 1-tailed p=0.051 selection is itself sub-optimal sub-test
- Effect could be sample-period artifact (sample skews to 2023-2024 post-COVID retail recovery uncertainty)
- Industrial × optimistic (n=14, same horizon) shows OPPOSITE direction (+2.47%) — sign is property-type specific, may not generalize

---

## §4 Lock invariants — all PASS at close

| Lock | Status | Evidence |
|---|---|---|
| F6 Lock A — dedup-by-default + pre_dedup_raw_for_audit | PASS | `tests/test_pair_sufficiency_check.py::test_pre_dedup_raw_for_audit_separation` |
| F6 Lock B — cross-check ratio warning at 2× | PASS | `tests/test_pair_sufficiency_check.py::test_lock_b_cross_check_diff_factor` |
| F6 Lock C — self-correction discipline | TRIGGERED CORRECTLY | This audit IS the Lock C application — descriptive direction documented, NOT promoted to PASS |
| B1 Lock D — structured 10-K Item 1 first | PASS | 38,675 property rows from real `<table>` parsing (`property_listing_panel_v2`) |
| B1 Lock E — ordinal NOT directional | PASS | tone_score -2..+2 preserved; direction derived only at cell build |
| B1 Lock F — vendor sanity ≥4/8 + ≥3/5 | PASS | Gemma 8/8 + Llama 8/8 + DeepSeek 8/8 ptypes; 5/5 tone ordinal classes |
| B1 Lock G — z-rebin retry prohibition | PASS | no z-standardization rebin path in classifier |
| **B1 Lock H 변형 — CLAUDE-AVOIDANCE** | **PASS** | **0 Claude API calls** across ~4,000 LLM calls; `_assert_not_claude` raises on `anthropic/claude-*` / `claude-*` prefix |
| B2 Lock 5 — Phase 1.5 DEDICATED Gate K | NOT TRIGGERED | Phase 2 not entered; Gate K test would have fired here if Phase 1 had passed |
| B2 Lock 6 — Phase 1 PASS 단독 success 선언 금지 | NOT TRIGGERED | Phase 1 did NOT pass; warning would have fired if it had |
| F1-1 — cell minority n_min ≥ 20 | **VIOLATED** (cells observed n=0..14) — this is the load-bearing reason for P1-K1 fire |
| LT-1 declared duration | PASS | ~5h / 168h cap |
| **LT-1 budget cap $15** | **PASS** | **$0.59 / $15** spent (3.9% of cap) |
| LT-5 fake validator block | PASS | All Bonferroni-24 cell results locked in commit + `audits/phase_1_layer_a_results.json` git hash |

---

## §5 Metrics summary

| Metric | Value |
|---|---|
| Repo lifetime | bootstrap → frozen-two-layer = ~5 h wall-clock |
| Total commits | 15 (bootstrap `5a26848` → close (this commit)) |
| OpenRouter spend | **$0.59 / $15** (3.9% of CLAUDE-AVOIDANCE budget cap) |
| LLM calls (all cheap-model) | ~4,000 (firm classification 1,473 + MD&A tone 1,359 + property pilot 150 + CAR ticker lookups + per-property extractor 0 LLM calls) |
| Claude API calls | **0** (B1 Lock H 변형 PASS) |
| Universe coverage | Compustat 701 firms with CIK / CRSP intersect via ticker join: 29 of 35 occupancy-panel firms (83%) |
| Daemon expansion | 31 → 124 firms (10-K) / 0 → 436 firms (10-Q) over session |
| Per-property panel | 38,675 rows / 68 firms |
| Firm-year occupancy panel | 198 firm-years / 35 firms |
| Cell panel (occ + tone intersect) | n=143 firm-years |
| CAR panel (CRSP-joined events) | 117 events (30/60d), 50 (90d) |

---

## §6 Bayesian prior outcome check (launch §1.3)

| Outcome class | Prior (launch) | Actual |
|---|---|---|
| LAYER A LOCKED | 15-20% | NO |
| frozen-two-layer | 35-45% | **YES** (this outcome) |
| ABANDONED-pre-Phase0 | 10-15% | NO |
| Other (terminal / upgrade) | 25-30% | NO |

Frozen-two-layer outcome is consistent with the modal prediction (35-45%). **10th frozen-two-layer instance** in the portfolio (per launch §0.6 propagation surface).

---

## §7 What is NOT lost

1. **CRSP ticker-based join is now operational** (gvkey → comp.names.tic → CRSP dsenames → permno → dsf). Reusable infrastructure for any future REIT or Compustat-anchored project.
2. **Property listing extractor** (real `<table>` parsing with PROPERTY_HEADER_KEYWORDS) — reusable for any per-property cross-section.
3. **MD&A tone extractor** with Unicode-apostrophe-aware Item 7 detection — reusable for any 10-K narrative analysis.
4. **Race-safe iter_cached wrapper** — reusable pattern for daemon-concurrent batch jobs.
5. **Bonferroni-24 rationale audit** (`audits/2026-05-19-bonferroni-24-rationale.md`) — defensible K-design argument for any subsequent multi-cell test.
6. **Directional finding** (retail × optimistic SHORT pattern) — recovery hypothesis for next Real Estate pod instance.

---

## §8 Governance + next steps

### 8.1 No external push

Per launch §8:
- `Bash(gh*)` deny in `.claude/settings.json` — verified at close
- `git push*` deny — verified at close
- No public push from F2 — governance review required first

### 8.2 Meta-harness reception trigger

User-explicit instruction: write `<internal>/meta-harness/audits\2026-05-19-F2-reit-property-narrative-llm-frozen-two-layer-reception.md` (this turn).

### 8.3 Personal alerts priority send

Per launch §6 "Mechanical kill → priority alert":
```
python <internal>/personal_alerts/alert.py reit_property_narrative_llm --priority --body "F2 Phase 1 close → frozen-two-layer per P1-K1 (0/24 PASS Bonferroni-24, F1-1 cell-min violation). Option D — directional finding (retail × optimistic 30d CAR -3.2% n=14) preserved as recovery anchor for next Real Estate pod instance. 0 Claude API calls / spend $0.59/$15."
```

### 8.4 Next instance launch readiness

Per Option D (사용자 결정):
- New instance launch design at meta-harness internal (user explicit-decision needed)
- Pre-registered K=1 hypothesis: retail-optimistic-SHORT (§3.1 above)
- OOS data only — this F2 instance is HYPOTHESIS GENERATION, not test
- Real Estate pod 2nd instance (still empty after F2 close)

### 8.5 No `LAYER_A_LOCKED.md` produced

Inconsistent with Phase 1 binding test outcome — not applicable.

---

## §9 작성 / 서명

- 작성자: F2 autopilot agent (CLAUDE-AVOIDANCE — 0 Claude API calls)
- 작성일: 2026-05-19
- LT-1 elapsed at close: ~5 h / 168 h
- Budget elapsed at close: $0.59 / $15 (3.9%)
- Outcome: **frozen-two-layer** (Option D, P1-K1 strict reading)
- 사용자 결정 commit hash: this commit
- 다음 audit: `<internal>/meta-harness/audits/2026-05-19-F2-reit-property-narrative-llm-frozen-two-layer-reception.md` (meta-harness 내부 reception)
- 외부 추가 deliverable: NONE (no gh push, no paper draft)
