# ai-adr-reviewer

![Status](https://img.shields.io/badge/Status-Ready-brightgreen)
[![CI](https://github.com/odeivdson/ai-adr-reviewer/actions/workflows/ci.yml/badge.svg)](https://github.com/odeivdson/ai-adr-reviewer/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)
![AI-Augmented](https://img.shields.io/badge/AI--Augmented-Engineering-blueviolet)
![GitHub Actions](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF)
![License](https://img.shields.io/badge/License-MIT-blue)

An **AI-Augmented Engineering & Architecture Governance** tool (CLI & GitHub Action) that analyzes Pull Requests and Markdown Architecture Decision Records (ADRs) to generate structured architecture reviews covering **security**, **resilience**, **observability**, and **Clean Architecture / SOLID** adherence.

---

## Problem & Solution

Architecture reviews and ADR governance often become bottlenecks in fast-moving teams, leading to inconsistent documentation, overlooked failure modes, or missed security/observability requirements.

`ai-adr-reviewer` augments Tech Leads and Architects by:
- Automatically reviewing PR diffs and `/docs/adr/*.md` files in CI/CD.
- Evaluating changes against a structured architectural checklist (Security by Design, Resilience, Observability, SOLID / Clean Architecture).
- Posting actionable, non-blocking or gated review feedback directly on Pull Requests.

---

## Architecture Overview

```mermaid
flowchart LR
    PR["Pull Request / ADR Markdown"] --> Action["GitHub Action / CLI"]
    Action --> Parser["Diff & ADR Parser"]
    Parser --> Rules["Architecture Rubric (Security, Resilience, Observability, SOLID)"]
    Rules --> LLM["LLM Review Engine"]
    LLM --> Output["Structured PR Comment / Report"]
```

---

## Key Evaluation Dimensions

- **Security:** Least privilege, secret handling, input validation, threat surface.
- **Resilience:** Retries, timeouts, idempotency, circuit breakers, DLQs.
- **Observability:** Structured logging, metrics, distributed tracing readiness.
- **Design & Maintainability:** Separation of concerns, Clean Architecture, SOLID principles, clear trade-off documentation.
- **Architecture Governance:** ADRs in [`docs/adr/`](docs/adr/README.md) ([ADR-0001](docs/adr/0001-hybrid-deterministic-and-llm-review-pipeline.md), [ADR-0002](docs/adr/0002-provider-agnostic-llm-and-finops-token-budget.md), [ADR-0003](docs/adr/0003-github-action-non-blocking-vs-gated-governance.md)).

---

## Repository Structure

```text
├── .github/workflows/     # CI self-review & unit tests
├── docs/adr/              # Project ADRs & FinOps token budget
├── examples/              # Sample ADR, PR diff & generated Markdown report
├── src/ai_adr_reviewer/   # Zero-dependency Python CLI, rules, LLM adapter & tests
├── action.yml             # Reusable composite GitHub Action
├── Makefile               # macOS / Linux developer shortcuts
└── pyproject.toml         # Package metadata & CLI entrypoint
```

---

## Quick Start

### 1. Run Locally (Zero External Dependencies)

**macOS / Linux:**
```bash
make test
make demo
```

**Windows (PowerShell):**
```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s src/ai_adr_reviewer/tests -v
python -m ai_adr_reviewer.cli --adr examples/sample-adr.md --diff examples/sample-pr.diff --mode mock
```

### 2. Run with a Live OpenAI-Compatible LLM (OpenAI / Ollama)

```bash
export LLM_API_KEY="your-key"
export LLM_MODEL="gpt-4o-mini"
ai-adr-reviewer --adr docs/adr/*.md --git-diff origin/main --mode hybrid --fail-on-critical
```

### 3. Use as a GitHub Action

```yaml
- uses: odeivdson/ai-adr-reviewer@main
  with:
    adr_glob: "docs/adr/*.md"
    mode: "rules"
    fail_on_critical: "true"
```

---

## Roadmap

- [x] Repository & governance scope definition
- [x] Architecture review rubric, ADRs & FinOps token budget
- [x] CLI implementation for local ADR & diff review (`rules`, `mock`, `hybrid`)
- [x] GitHub Action integration (`action.yml`) & CI self-review
- [x] Sample ADR/diff reviews & co-located unit tests
