# ADR-0002: Provider-Agnostic LLM Adapter & FinOps Token Budget

- **Status:** Accepted
- **Date:** 2026-12-11
- **Authors:** Deivdson Oliveira

## Context

Engineering teams use different LLM providers (OpenAI, Azure OpenAI, local Ollama, or OpenAI-compatible gateways). Hardcoding a single vendor SDK adds lock-in, heavy dependencies, and unpredictable CI bills if large diffs (e.g., lockfiles, generated code) are sent unclipped.

## Decision

1. **Zero-Dependency OpenAI-Compatible HTTP Client:** Implement a clean `LLMProvider` protocol using Python's standard library (`urllib.request`) targeting the `/v1/chat/completions` contract—supporting OpenAI, Azure/proxy gateways, and local Ollama (`LLM_BASE_URL=http://localhost:11434/v1`) via environment variables (`LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL`).
2. **FinOps Token Budget & Diff Filtering:**
   - Exclude lockfiles (`package-lock.json`, `go.sum`, `*.lock.hcl`, binaries) before prompt assembly.
   - Enforce a configurable `MAX_DIFF_CHARS` budget (default: `16,000` chars ≈ 4,000 tokens) with explicit truncation notice.
   - Report estimated token usage and cost in every review output.

## Alternatives Considered

- **Vendor-specific SDKs (`openai`, `anthropic`):** Rejected to avoid heavy dependencies and vendor lock-in; `/v1/chat/completions` works across OpenAI, proxies, and local Ollama.
- **Unlimited diff ingestion:** Rejected due to unpredictable token bills when PRs include lockfiles or generated artifacts.

## FinOps Cost Estimate

| Workload | Avg. Input + Output Tokens | Model Tier | Est. Cost per PR | 1,000 PRs / Month |
| --- | --- | --- | --- | --- |
| **Rules-only (`--mode rules`)** | 0 tokens | Deterministic | $0.00 | $0.00 |
| **Hybrid (`--mode hybrid`)** | ~3,500 in / ~600 out | Small/Fast (e.g., `gpt-4o-mini`) | ~$0.0009 | ~$0.90 / mo |
| **Local Ollama** | ~3,500 in / ~600 out | Local open-weights | $0.00 | $0.00 |

## Consequences

- **Positive:** <$1/month for 1,000 PRs on small/fast models, $0 offline/Ollama, and zero vendor lock-in.
- **Negative:** Truncating very large PRs (>16k diff chars) means reviewers should split oversized PRs (which is itself a good engineering practice).
