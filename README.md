# reit_property_narrative_llm (F2)

QR Scout alpha-research repo — Real Estate pod 신설 1st instance (CLAUDE-AVOIDANCE strategy).

**Hypothesis**: REIT 10-K Item 1 property portfolio × LLM-extracted property-type exposure shift (8-class categorical) + Q-over-Q narrative tone shift (5-class ordinal) → REIT cross-section L/S equity (numeric-narrative disagreement direction).

**Status**: launching (2026-05-19, autopilot 진입 대기)

Governance (§4.7):
- `.env` 안 OPENROUTER_API_KEY 명시 금지
- `.claude/settings.json` 안 `Bash(gh*)` + `git push*` + Claude API direct 모두 deny
- public push 시 사용자 meta-harness 복귀 + governance review

**🚨 CLAUDE-AVOIDANCE LLM strategy** (사용자 명시 요청):
- Tier-1 bulk 3-vendor: Gemma 3 27B (free) + Llama 3.3 70B (free) + DeepSeek V3.2 ($0.252/$0.378/M) — epa precedent 답습
- Tier-2 fallback: Qwen 3.5 235B (88.4% GPQA Diamond > Claude Opus 4.7 86.2%) → DeepSeek V4-Pro
- Budget cap $15 (B1/B2/CT2/D8/E3 의 $20-30 대비 50% 절감). Expected $3-10.
- Claude (Opus / Sonnet / Haiku) 호출 금지

**3-lesson 통합**:
- B1 Lock D-H: structured 10-K Item 1 first / 8-class + 5-class categorical NOT directional / Lock H CLAUDE-AVOIDANCE cheap-model fallback / vendor sanity ≥4-of-8 / z-rebin 금지
- B2 Lock 5-6: Phase 1.5 DEDICATED Gate K pre-Phase-2 (Dodd-Frank / REIT-surge / COVID office-WFH / high-rates 4 boundary) / Phase 1 inflated n trap warning
- CT2/E3 architecture distinct (Gate O §4.9): F2 = within-REIT numeric-narrative disagreement, NOT cross-firm spillover

**Day 1 OBLIGATORY FIRST TASK** (7 sub-tasks): CRSP REIT universe + REIT 10-K Item 1 dry-run + LLM pilot n=50 + pair sufficiency + κ pilot n=20 + Gate K early preview + Phase 1.5 scaffold.

Reference: <internal>/meta-harness/audits/2026-05-19-F2-*
See CLAUDE.md.
