# ADR-003: LLM-Primary + Rule Fallback vs Rules-Only vs LLM-Only

## Status
Accepted

## Context
The recommendation engine needs to produce actionable, trustworthy advice. Three approaches were considered:
1. **Rules-only**: Deterministic, fast, but generic and rigid.
2. **LLM-only**: Creative, contextual, but can hallucinate, is slow, costly, and non-deterministic.
3. **LLM-primary with rule fallback** (hybrid): LLM writes insights grounded in deterministic signals; rules serve as validation reference and fallback.

## Decision
Use approach 3: **statistics ground, LLM reasons, validators verify, rules backstop**.

## Rationale
- The LLM excels at synthesis, prioritization, and natural-language advice—tasks where rules are rigid.
- Deterministic analysis ensures all numbers are verifiable.
- Validation catches hallucinations (ungrounded evidence, invented numbers).
- Rules guarantee ≥ 3 recommendations even when the LLM is unavailable (no key, timeout, quota).
- The system is auditable: every recommendation cites signal IDs traceable to real data.

## Trade-offs
- Added complexity vs. pure rules: validation layer, repair logic, caching strategy.
- LLM latency (2–4 s) vs. instant rule-based output: mitigated by caching.
- Cost: ~$0.001–0.003 per call at Flash-class pricing.

## Consequences
- `?engine=ai` (default): full pipeline. `?engine=rules`: deterministic-only.
- Fallback status is explicit in every response (`ai.status`, `source` per recommendation).
- The app is fully functional without a Gemini API key.
