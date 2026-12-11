# ADR-0001: Hybrid Deterministic Rules + LLM Semantic Review Pipeline

- **Status:** Accepted
- **Date:** 2026-12-11
- **Authors:** Deivdson Oliveira

## Context

Relying solely on an LLM to review Pull Requests and Architecture Decision Records (ADRs) introduces three issues:
1. **Non-determinism:** Critical security red flags (hardcoded secrets, IAM `"*"` wildcards, missing ADR sections) can be missed probabilistically.
2. **Token waste:** Sending unparsed or trivial checks to an LLM increases latency and cost.
3. **Offline/CI usability:** Reviewers and contributors without an API key should still be able to run meaningful architecture checks locally.

## Decision

We will implement a **two-stage hybrid review pipeline**:

1. **Stage 1 — Deterministic Static Analyzer (`rules` engine):**
   - Validates ADR structure (`Context`, `Decision`, `Alternatives Considered`, `Consequences`).
   - Scans diffs and IaC/config snippets for high-signal red flags: hardcoded credentials/keys, overly permissive IAM (`Action: "*"` / `Resource: "*"`), missing observability/idempotency considerations in async/API changes, and unbounded retry loops.
2. **Stage 2 — LLM Semantic Reviewer (`llm` engine, optional / `--mode hybrid`):**
   - Evaluates architectural coherence, trade-off depth, SOLID/Clean Architecture boundaries, and failure modes using a structured JSON rubric.
   - Merges deterministic findings with LLM insights into a unified Markdown or JSON report.

## Alternatives Considered

- **Pure LLM review:** Rejected due to non-deterministic security detection and unnecessary token cost on trivial structural checks.
- **Pure static rules:** Rejected because regex/AST rules cannot evaluate semantic architectural trade-offs or SOLID boundaries.

## Consequences

- **Positive:** 100% deterministic catch rate for critical security/ADR structure rules; works completely offline in `--mode rules` with zero API cost.
- **Negative:** Static regex/AST heuristics require periodic tuning to minimize false positives on test fixtures.
