"""reit_property_narrative_llm — F2 Real Estate pod 신설 1st instance.

REIT 10-K Item 1 property portfolio × LLM property-type 8-class categorical
+ narrative tone 5-class ordinal Q-over-Q → REIT cross-section L/S equity
(numeric-narrative disagreement direction).

CLAUDE-AVOIDANCE: cheap-model 3-vendor ensemble (Gemma / Llama / DeepSeek V3.2)
+ Qwen 3.5 235B fallback. Claude (Opus / Sonnet / Haiku) 호출 금지.
"""

__version__ = "0.1.0"
