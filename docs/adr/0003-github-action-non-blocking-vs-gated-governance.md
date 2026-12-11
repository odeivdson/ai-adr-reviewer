# ADR-0003: Advisory vs. Gated Architecture Governance in CI/CD

- **Status:** Accepted
- **Date:** 2026-12-11
- **Authors:** Deivdson Oliveira

## Context

Automated governance tools that block every Pull Request on subjective style/architecture suggestions create developer friction and get disabled by teams. Conversely, purely silent reports fail to stop critical security regressions (e.g., leaked secrets or wildcard IAM).

## Decision

`ai-adr-reviewer` defaults to **advisory mode** (exit code `0`, posts structured Markdown feedback) and supports an explicit **`--fail-on-critical`** flag for CI pipelines:
- **Critical findings** (hardcoded secrets, `Action: "*"` + `Resource: "*"` IAM policies, missing required ADR `Decision`/`Consequences`): fail the CI check when `--fail-on-critical` is enabled.
- **Warning / Info findings** (SOLID/Clean Architecture suggestions, observability improvements, FinOps hints): reported as actionable guidance without blocking merges.

## Alternatives Considered

- **Always-blocking CI gate:** Rejected because blocking merges on subjective design/style suggestions causes teams to bypass or disable governance checks.
- **Always-advisory only:** Rejected because teams still need an opt-in `--fail-on-critical` switch for leaked secrets and wildcard IAM policies.

## Consequences

- **Positive:** High signal-to-noise ratio; teams adopt it smoothly as an advisory reviewer first and enable `--fail-on-critical` for security/compliance gates.
- **Negative:** Requires clear severity classification in every rule and rubric prompt.
