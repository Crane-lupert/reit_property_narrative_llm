# reit_property_narrative_llm — REIT 10-K Item 1 property narrative × Q-over-Q numeric disagreement cross-section L/S

## §1 목적 (Discovery-form, alpha-research)

REIT 10-K Item 1 property portfolio (per-property listing) × LLM property-type 8-class categorical + narrative tone 5-class ordinal Q-over-Q → REIT cross-section L/S equity (numeric-narrative disagreement direction). Real Estate pod 신설 11번째 portfolio pod 첫 instance.

- Scenario A (SHORT): numeric occupancy 약화 (Q-over-Q ≤ -2pp) + narrative POSITIVE (+1/+2) → downside repricing
- Scenario B (LONG): numeric 강화 (Q-over-Q ≥ +2pp) + narrative CAUTIOUS (-1/-2) → upside repricing
- Market-neutral via VNQ/IYR hedge sleeve, gross 150-200%, quarterly rebalance 30-90d holding

## §2 LLM strategy (CLAUDE-AVOIDANCE — 사용자 명시 요청)

**Claude 호출 금지** (가격 회피). cheap-model ensemble + cheap-model fallback architecture.

### Tier-1 bulk 3-vendor ensemble (epa_enforcement_llm precedent 답습)
- `google/gemma-3-27b-it` — free tier
- `meta-llama/llama-3.3-70b-instruct` — free tier
- `deepseek/deepseek-v3.2` — $0.252 / $0.378 per M

### Tier-2 fallback architecture (B1 Lock H 변형, NOT Claude)
- Primary: `qwen/qwen3.5-235b-a22b` — MoE 17B active, MIT-licensed, 88.4% GPQA Diamond
- Secondary: `deepseek/deepseek-v4-pro` — MIT-licensed, coding/reasoning leader

### Activation rule
- 3-vendor κ < 0.60 retry-2 fail → **immediate architectural switch (NOT new retry)** to Qwen 3.5 235B single-oracle (self-consistency 3-run κ ≥ 0.65 PASS gate)
- Qwen fail → DeepSeek V4-Pro secondary → final fail → abandon P0-K4 final

### Budget (14d cap $15, expected $3-10)
- Tier-1 bulk: ~$2-5 (Gemma+Llama free + DeepSeek V3.2 ~150-200 REITs × 14y × 4q)
- Tier-2 fallback reserve: $5 max
- Phase 0 cap: $5 / Phase 1 cap: $10 / total overflow kill: $15

## §3 Data sources

- WRDS courier 5 schemas (read-only DuckDB):
  - `crsp_a_stock.dsf+msf+dsenames` (REIT equity returns)
  - `comp_na_daily_all.company+names+funda` (GICS REIT subsector 60101010-60101040, FFO/AFFO)
  - `comp_segments_hist_daily.wrds_segmerged` (property-type segment exposure numeric cross-validation)
  - `wrdsapps_subsidiary` (REIT subsidiary property-holding LLC mapping)
  - `tr_ibes.det_epsus+statsumu` (analyst FFO/NAV consensus + revision)
- SEC EDGAR daemon (Gate F LIFTED):
  - 10-K Item 1 (Properties — REIT-specific per-property listing)
  - 10-Q Item 2 (MD&A property commentary, quarterly)
  - 10-K Item 3 (Legal Proceedings — zoning / tenant disputes / property tax appeals)
  - 8-K Item 7.01 (Regulation FD — property acquisition/disposition)
  - 8-K Item 8.01 (Other Events — occupancy update)
- Nareit Research (free public): property-type benchmarks
- Sponsor IR pages (free public): supplemental operating reports

## §4 Signal definition (B1 Lock D structured first, Lock E ordinal not directional)

### 4.1 Property-type classification (LLM 8-class categorical)
- Class set: office / industrial / retail / apartment / healthcare / data center / hotel / self-storage
- Input: structured 10-K Item 1 per-property table (name + location + property-type free-text + sq ft + occupancy + lease terms) — **Lock D structured first**
- Output: top-1 class label per property → per REIT per fiscal quarter exposure vector (8-dim, sum=1)

### 4.2 Narrative tone (LLM 5-class ordinal -2 to +2)
- Class set: -2 strong negative / -1 cautious / 0 neutral / +1 optimistic / +2 strong positive
- Input: management commentary about same property type (10-Q Item 2 MD&A + 10-K Item 7)
- Output: ordinal score per (REIT, fiscal quarter, property-type)

### 4.3 Numeric occupancy / tenant concentration / lease (deterministic, NO LLM)
- Occupancy delta: Q-over-Q pp delta
- Tenant concentration: top-10 Herfindahl
- Lease expiration roll: weighted avg lease term expiry shift

### 4.4 Disagreement signal
- Scenario A SHORT: occupancy Q-over-Q ≤ -2pp AND tone ≥ +1
- Scenario B LONG: occupancy Q-over-Q ≥ +2pp AND tone ≤ -1
- Scenario C/D: aligned → no trade

## §5 Phase plan (B1 Lock D-H 변형 + B2 Lock 5+6 integration)

### Phase 0 (18-30h, Day 1 OBLIGATORY)
- CRSP REIT universe (SIC 6798) + Compustat REIT subsector — ≥ 100 firms
- SEC EDGAR 10-K Item 1 fetch dry-run 5 REITs (Simon / Prologis / Equinix / AvalonBay / Public Storage)
- LLM property-type pilot n=50 (3-vendor cheap-model ensemble)
- (REIT, property-type shift event) pair ≥ 200 + (REIT, observable_CAR) tuple ≥ 1,500
- 3-vendor κ pilot n=20 ≥ 0.60 (8-class + 5-class ordinal)
- **B2 Lock 5 preview**: Gate K early sub-period split (Dodd-Frank 2010 / REIT-surge 2014 / COVID 2020 office-WFH / 2022 high-rates) n_event 분포 — 단일 sub-period > 70% concentrated 시 P0-K8 scope reduce
- LLM extraction yield ≥ 80%
- Phase 0 EOD audit + Day 5 lookahead lock declaration

### Phase 1 (30-50h, LLM batch + Layer A)
- Full sample 3-vendor cheap-model ensemble extraction (or Qwen 3.5 235B if fallback active)
- Boundary case reconfirm + n=20 inter-rater pilot reconfirm
- Q-over-Q property-type shift + (REIT, shift) pair + (REIT, CAR) tuple construction + **dedup audit (F6 Lock A `pre_dedup_raw_for_audit` 분리) + Lock B cross-check**
- CAR computation 30/60/90d horizons (FF5 + Q5 + market-adjusted + VNQ/IYR hedge)
- Bonferroni-24 cell t-test (4 property-type × 2 narrative-tone direction × 3 horizons) ≥ 6 PASS
- F-test heterogeneity at 3 horizons
- **B2 Lock 6 warning**: Phase 1 PASS 단독 success 선언 금지 (clustered REIT firm-quarter events 가 statistically inflated). Phase 2 Layer D + Gate K 가 the test.

### Phase 1.5 (6-10h, B2 Lock 5 DEDICATED first-class gate)
- Sub-period split: pre-2014 / 2014-2020 / 2020-2022 / 2022-2024
- Sub-period sign reversal at 3 horizons (30/60/90d) — opposite sign at 1+ horizon OR Sharpe drop > 50% → **frozen-two-layer mechanical fire (Phase 2 진입 X)**
- **특별 주의**: COVID 2020 office-WFH shock 가 office property-type sign flip 가능성 매우 큼
- REIT regime change boundary diagnostic — paper §methodology 보고 의무

### Phase 2 (30-48h, conditional Phase 1.5 PASS, Layer D)
- L/S decile (Scenario A SHORT / Scenario B LONG, market-cap weighted within GICS REIT subsector) + VNQ/IYR hedge sleeve
- Cost adjustment (REIT bid-ask × 2 + market impact 2-5bp + borrow 50-100bp + VNQ/IYR sleeve 5bp roundtrip)
- Net Sharpe 30/60/90 horizon ≥ 0.30 binding (≥ 1 horizon)
- Gate K Phase 2 sign stability re-confirm
- Gate L lookahead shift sweep (shift 1 → 180 trading days, ratio ≥ 0.5)
- Gate M cost regime (gross_alpha / annual_cost ≥ 2)
- Walk-forward 5-fold ≥ 3/5 PASS

### Phase 3 (close, 2-4h)
- LAYER A LOCKED → status file + paper_v1 draft → meta-harness 복귀 → governance review
- frozen-two-layer → FROZEN.md + minimal postmortem extraction
- mechanical kill → ABANDONED.md + postmortem audit

**Total wall-clock**: 90-150h (mechanical kill 시 18-30h). **LT-1 declared duration**: 168h hard cap.

## §6 Kill triggers (요약, 상세 launch audit §4)

- **P0-K1**: (REIT, property-type shift event) pair < 200 → abandon-pre-Phase0
- **P0-K1b**: (REIT, observable_CAR) tuple < 1,500 → abandon-pre-Phase0
- **P0-K3**: WRDS USAGE blocked OR REIT universe < 100 firms → abandon
- **P0-K4**: 3-vendor κ < 0.60 retry-2 fail → P0-K4b 활성화 (CLAUDE-AVOIDANCE fallback)
- **P0-K4b**: Qwen 3.5 235B κ < 0.65 + DeepSeek V4-Pro fail → abandon P0-K4 final (**Claude 호출 금지**)
- **P0-K5**: Phase 0 budget > $5 → abandon
- **P0-K6**: LLM extraction yield < 80% → scope reduce or abandon
- **P0-K7**: total budget > $15 → kill
- **P0-K8**: 단일 sub-period > 70% concentrated → scope reduce or abandon (B2 Lock 5 preview)
- **P0-#9**: scoop 발견 → freeze
- **P1-K1**: Bonferroni-24 PASS < 6 cells → frozen-two-layer
- **P1-K2**: F-test all 3 horizons FAIL → frozen-as-is
- **P1-K3**: budget > $15 → kill
- **P1-K5**: Day 5 lookahead lock OR Lock A/B/D/E 위반 → frozen-two-layer
- **P1.5-K1** (B2 Lock 5): sub-period sign reversal at Phase 1.5 → frozen-two-layer mechanical fire
- **P2-K1**: Net Sharpe < 0.20 all horizons → frozen-two-layer
- **P2-K2/K3/K4**: Gate K/L/M fail → frozen-two-layer
- **P2-K5**: budget > $15 → kill
- **P2-K6**: WF < 3/5 → frozen-two-layer

## §7 LT-1..LT-5 compliance (protected-long-task SKILL)

- LT-1 declared duration max: 168h
- LT-2 heartbeat: 3h interval mailbox notify (Phase 1 long batch)
- LT-3 reconcile: Phase 0 EOD / Phase 1 EOD / Phase 1.5 EOD / Phase 2 EOD
- LT-4 early termination audit: mechanical kill 시 즉시 audit
- LT-5 fake validator block: 모든 statistical test 결과 git commit hash 안 lock + audit 명시 (post-hoc spec hunt 차단)

## §8 외부 modification policy (governance)

- `.env` 안 OPENROUTER_API_KEY / GITHUB_TOKEN **명시 금지** (portfolio-coordination 중앙 inject)
- `.claude/settings.json` 안 `Bash(gh*)` **미포함** (no public push from F2)
- LAYER A LOCKED 도달 후 meta-harness governance review → 사용자 명시 승인 → gh public push 가능
- frozen-two-layer / mechanical kill → no gh push (alpha-primary lock 답습)

## §9 Day 1 obligatory first task

V4 paste 후 first action:
1. CRSP REIT universe count + Compustat REIT subsector mapping
2. SEC EDGAR REIT 10-K Item 1 fetch dry-run 5 firms
3. LLM property-type extraction pilot n=50 (Gemma 3 27B + Llama 3.3 70B + DeepSeek V3.2)
4. (REIT, property-type shift event) pair ≥ 200 + (REIT, observable_CAR) tuple ≥ 1500
5. 3-vendor κ pilot n=20 ≥ 0.60 (8-class property-type + 5-class tone ordinal)
6. Gate K early sub-period split preview at Phase 0 EOD (B2 Lock 5 preview)
7. Phase 1.5 dedicated B2 Lock 5 first-class gate declaration

**Stop conditions**: P0-K1 / P0-K1b / P0-K3 / P0-K4 / P0-K4b / P0-K6 / P0-K8 / P0-#9 / scoop 발견 / budget > $5

## §10 Inherited skills (mandatory invoke)

- `skills/karpathy-guidelines/SKILL.md` (think before coding / simplicity first / surgical changes)
- `skills/abandon-criteria/SKILL.md` (매 phase 시작 invoke)
- `skills/drift-watchdog/SKILL.md` (매 phase 감사)
- `skills/repo-autonomy-overnight/SKILL.md` (autopilot CRU+웹 허용)
- `skills/protected-long-task/SKILL.md` (LT-1..LT-5)
- `skills/tdd/SKILL.md` (TDD-first, critical-path code)

## §11 References

- Launch design + Change Manifest: `meta-harness/audits/2026-05-19-launch-F2-reit-property-narrative-llm.md`
- Reference-validation: `meta-harness/audits/2026-05-19-F2-reference-validation.md`
- Prior-art strict 5-stage: `meta-harness/audits/2026-05-19-F2-prior-art-strict-checklist-applied.md`
- B1 ABANDONED Lock D-H 변형 출처: `meta-harness/audits/2026-05-18-B1-abandoned-postmortem.md`
- B2 FROZEN-TWO-LAYER Lock 5+6 출처: `<internal>/subsidiary_credit_spillover_llm/FROZEN_TWO_LAYER.md`
- epa_enforcement_llm cheap-model 3-vendor precedent: `meta-harness/audits/2026-05-11-epa-enforcement-llm-launch-design.md`
- CT2+E3 architecture retire (Gate O): `docs/portfolio-research-rules.md` §5.8.1