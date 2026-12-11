# ai-adr-reviewer

![Status](https://img.shields.io/badge/Status-In%20Progress-yellow)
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

## Planned Repository Structure

```text
├── .github/
│   └── workflows/         # Reusable GitHub Action workflow
├── docs/
│   └── adr/               # Project ADRs & prompt rubric design
├── src/                   # CLI & PR/ADR analyzer implementation
└── examples/              # Sample ADRs and generated review reports
```

---

## Roadmap

- [x] Repository & governance scope definition
- [x] Architecture review rubric, ADRs & FinOps token budget
- [ ] CLI implementation for local ADR & diff review
- [ ] GitHub Action integration for automated PR comments
- [ ] Sample ADR reviews & documentation
