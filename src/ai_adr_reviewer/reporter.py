import json
from dataclasses import asdict

from ai_adr_reviewer.models import ReviewResult


def render_markdown(result: ReviewResult) -> str:
    lines = [
        "## AI-ADR Architecture Review",
        "",
        f"- **Mode:** `{result.mode}`",
        f"- **Findings:** `{result.critical_count}` Critical | `{result.warning_count}` Warning | `{result.info_count}` Info",
        f"- **FinOps Estimate:** ~`{result.estimated_tokens}` tokens (`${result.estimated_cost_usd:.6f}`)",
    ]
    if result.truncated:
        lines.append("- **Note:** Diff was truncated to fit `MAX_DIFF_CHARS` FinOps budget.")

    if result.summary:
        lines.extend(["", f"**Summary:** {result.summary}"])

    if not result.findings:
        lines.extend(["", "No architectural or security issues detected."])
        return "\n".join(lines)

    lines.extend(
        [
            "",
            "| Severity | Rule | Dimension | Location | Finding |",
            "| --- | --- | --- | --- | --- |",
        ]
    )

    for f in result.findings:
        loc = f.file_path or "-"
        if f.file_path and f.line:
            loc = f"{f.file_path}:{f.line}"
        lines.append(
            f"| **{f.severity.value}** | `{f.rule_id}` | {f.dimension} | `{loc}` | **{f.title}** — {f.detail} |"
        )

    return "\n".join(lines)


def render_json(result: ReviewResult) -> str:
    payload = {
        "mode": result.mode,
        "summary": result.summary,
        "counts": {
            "critical": result.critical_count,
            "warning": result.warning_count,
            "info": result.info_count,
        },
        "finops": {
            "estimated_tokens": result.estimated_tokens,
            "estimated_cost_usd": result.estimated_cost_usd,
            "truncated": result.truncated,
        },
        "findings": [
            {**asdict(f), "severity": f.severity.value} for f in result.findings
        ],
    }
    return json.dumps(payload, indent=2)
