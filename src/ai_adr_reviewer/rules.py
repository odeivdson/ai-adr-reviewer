import re

from ai_adr_reviewer.models import Finding, Severity
from ai_adr_reviewer.parsers import extract_added_lines, parse_adr_sections

SECRET_PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"(?i)(password|secret|api_key|token)\s*[:=]\s*[\"'][^\"'\s]{6,}[\"']"),
]

WILDCARD_IAM_PATTERN = re.compile(r'(["\']?\*["\']?)')


def evaluate_adr(markdown_text: str, file_path: str) -> list[Finding]:
    """Run deterministic architectural completeness checks on an ADR markdown file."""
    findings: list[Finding] = []
    sections = parse_adr_sections(markdown_text)

    if not sections:
        findings.append(
            Finding(
                rule_id="ADR-001",
                severity=Severity.CRITICAL,
                dimension="Governance",
                title="Missing standard ADR sections",
                detail="No level-2 (##) sections found. Expected Context, Decision, Alternatives Considered, and Consequences.",
                file_path=file_path,
            )
        )
        return findings

    has_decision = any("decision" in k for k in sections)
    has_consequences = any("consequence" in k for k in sections)
    has_context = any("context" in k for k in sections)
    has_alternatives = any("alternative" in k for k in sections)

    if not has_decision or not has_consequences:
        missing = []
        if not has_decision:
            missing.append("Decision")
        if not has_consequences:
            missing.append("Consequences")
        findings.append(
            Finding(
                rule_id="ADR-001",
                severity=Severity.CRITICAL,
                dimension="Governance",
                title=f"ADR missing required section(s): {', '.join(missing)}",
                detail="Every ADR must document the Decision and its Consequences/trade-offs.",
                file_path=file_path,
            )
        )

    if not has_context or not has_alternatives:
        missing = []
        if not has_context:
            missing.append("Context")
        if not has_alternatives:
            missing.append("Alternatives Considered")
        findings.append(
            Finding(
                rule_id="ADR-002",
                severity=Severity.WARNING,
                dimension="Design",
                title=f"ADR missing recommended section(s): {', '.join(missing)}",
                detail="Documenting Context and Alternatives Considered helps reviewers evaluate trade-offs.",
                file_path=file_path,
            )
        )

    lower_text = markdown_text.lower()
    if any(kw in lower_text for kw in ("aws", "rds", "eks", "kafka", "msk", "nat gateway")) and not any(
        fin in lower_text for fin in ("finops", "cost", "pricing", "$", "budget")
    ):
        findings.append(
            Finding(
                rule_id="ADR-003",
                severity=Severity.WARNING,
                dimension="FinOps",
                title="Cloud ADR lacks cost / FinOps trade-off analysis",
                detail="Cloud infrastructure ADRs should include an estimated cost impact or FinOps trade-off.",
                file_path=file_path,
            )
        )

    return findings


def evaluate_diff(diff_text: str) -> list[Finding]:
    """Run deterministic security, resilience, and observability checks on added diff lines."""
    if not diff_text.strip():
        return []

    findings: list[Finding] = []
    added_lines = extract_added_lines(diff_text)

    has_action_star = False
    has_resource_star = False
    iam_file: str | None = None
    iam_line: int | None = None

    for file_path, line_no, content in added_lines:
        for pattern in SECRET_PATTERNS:
            if pattern.search(content):
                findings.append(
                    Finding(
                        rule_id="SEC-001",
                        severity=Severity.CRITICAL,
                        dimension="Security",
                        title="Potential hardcoded secret or credential detected",
                        detail="Avoid committing hardcoded passwords, API keys, or AWS access keys. Use environment variables or Secrets Manager.",
                        file_path=file_path,
                        line=line_no,
                    )
                )
                break

        if "0.0.0.0/0" in content and not content.strip().startswith("#"):
            findings.append(
                Finding(
                    rule_id="SEC-003",
                    severity=Severity.WARNING,
                    dimension="Security",
                    title="Unrestricted CIDR 0.0.0.0/0 detected",
                    detail="Verify that 0.0.0.0/0 is strictly required (e.g., public ALB HTTPS) and never used for SSH/DB/control planes.",
                    file_path=file_path,
                    line=line_no,
                )
            )

        lower_line = content.lower()
        if "actions" in lower_line and WILDCARD_IAM_PATTERN.search(content) and "*" in content:
            has_action_star = True
            iam_file = file_path
            iam_line = line_no
        if "resources" in lower_line and '"*"' in content:
            has_resource_star = True
            iam_file = iam_file or file_path
            iam_line = iam_line or line_no

    if has_action_star and has_resource_star:
        findings.append(
            Finding(
                rule_id="SEC-002",
                severity=Severity.CRITICAL,
                dimension="Security",
                title="Overly permissive wildcard IAM policy (Action: * with Resource: *)",
                detail="Scope IAM actions and resource ARNs to adhere to least-privilege principles.",
                file_path=iam_file,
                line=iam_line,
            )
        )

    return findings
