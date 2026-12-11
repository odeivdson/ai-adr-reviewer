## AI-ADR Architecture Review

- **Mode:** `mock`
- **Findings:** `2` Critical | `3` Warning | `1` Info
- **FinOps Estimate:** ~`308` tokens (`$0.000077`)

**Summary:** Mock semantic review completed: architecture aligns with baseline governance; verify operational resilience boundaries.

| Severity | Rule | Dimension | Location | Finding |
| --- | --- | --- | --- | --- |
| **CRITICAL** | `ADR-001` | Governance | `examples/sample-adr.md` | **ADR missing required section(s): Consequences** — Every ADR must document the Decision and its Consequences/trade-offs. |
| **WARNING** | `ADR-002` | Design | `examples/sample-adr.md` | **ADR missing recommended section(s): Alternatives Considered** — Documenting Context and Alternatives Considered helps reviewers evaluate trade-offs. |
| **WARNING** | `ADR-003` | FinOps | `examples/sample-adr.md` | **Cloud ADR lacks cost / FinOps trade-off analysis** — Cloud infrastructure ADRs should include an estimated cost impact or FinOps trade-off. |
| **WARNING** | `SEC-003` | Security | `infra/iam.tf:4` | **Unrestricted CIDR 0.0.0.0/0 detected** — Verify that 0.0.0.0/0 is strictly required (e.g., public ALB HTTPS) and never used for SSH/DB/control planes. |
| **CRITICAL** | `SEC-002` | Security | `infra/iam.tf:2` | **Overly permissive wildcard IAM policy (Action: * with Resource: *)** — Scope IAM actions and resource ARNs to adhere to least-privilege principles. |
| **INFO** | `AI-001` | Resilience | `-` | **Verify idempotency and timeout budgets on external calls** — Ensure asynchronous consumers handle at-least-once duplicates and HTTP/DB clients enforce bounded timeouts. |