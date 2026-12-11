import argparse
import os
import subprocess
import sys
from pathlib import Path

from ai_adr_reviewer.llm import LLMProvider, MockLLMProvider, OpenAICompatibleProvider, estimate_cost_usd
from ai_adr_reviewer.models import ReviewResult
from ai_adr_reviewer.parsers import filter_and_truncate_diff
from ai_adr_reviewer.reporter import render_json, render_markdown
from ai_adr_reviewer.rules import evaluate_adr, evaluate_diff


def run_review(
    adr_paths: list[Path],
    diff_text: str,
    mode: str = "rules",
    max_diff_chars: int = 16000,
    provider: LLMProvider | None = None,
) -> ReviewResult:
    findings = []
    adr_contents: list[str] = []

    for path in adr_paths:
        text = path.read_text(encoding="utf-8")
        adr_contents.append(f"### ADR: {path.as_posix()}\n{text}")
        findings.extend(evaluate_adr(text, path.as_posix()))

    filtered_diff, truncated = filter_and_truncate_diff(diff_text, max_chars=max_diff_chars)
    if filtered_diff:
        findings.extend(evaluate_diff(filtered_diff))

    summary = "Deterministic architectural & security rubric completed."
    tokens = 0

    if mode in ("hybrid", "mock"):
        llm_client = provider
        if llm_client is None:
            if mode == "mock":
                llm_client = MockLLMProvider()
            else:
                api_key = os.getenv("LLM_API_KEY", "")
                if not api_key:
                    raise ValueError("LLM_API_KEY is required for --mode hybrid (use --mode rules or --mode mock offline).")
                llm_client = OpenAICompatibleProvider(
                    api_key=api_key,
                    model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
                    base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
                )

        prompt_parts = []
        if adr_contents:
            prompt_parts.append("\n\n".join(adr_contents))
        if filtered_diff:
            prompt_parts.append(f"### Git Diff\n```diff\n{filtered_diff}\n```")

        if prompt_parts:
            ai_findings, ai_summary, tokens = llm_client.review("\n\n".join(prompt_parts))
            findings.extend(ai_findings)
            summary = ai_summary

    return ReviewResult(
        findings=findings,
        summary=summary,
        mode=mode,
        estimated_tokens=tokens,
        estimated_cost_usd=estimate_cost_usd(tokens),
        truncated=truncated,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-adr-reviewer",
        description="AI-Augmented Architecture & ADR Reviewer CLI.",
    )
    parser.add_argument("--adr", nargs="*", default=[], help="Path(s) to ADR markdown files.")
    parser.add_argument("--diff", help="Path to a unified diff file.")
    parser.add_argument("--git-diff", help="Git base ref to diff against (e.g., origin/main).")
    parser.add_argument(
        "--mode",
        choices=["rules", "hybrid", "mock"],
        default="rules",
        help="Review mode: 'rules' (offline deterministic), 'mock' (offline + mock LLM), or 'hybrid' (rules + live LLM).",
    )
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown", help="Output format.")
    parser.add_argument("--max-diff-chars", type=int, default=16000, help="FinOps diff character budget.")
    parser.add_argument("--output", help="Optional file path to write the report.")
    parser.add_argument("--fail-on-critical", action="store_true", help="Exit with code 2 if any CRITICAL finding is detected.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    adr_paths = [Path(p) for p in args.adr]
    for p in adr_paths:
        if not p.is_file():
            print(f"Error: ADR file not found: {p}", file=sys.stderr)
            return 1

    diff_text = ""
    if args.diff:
        diff_path = Path(args.diff)
        if not diff_path.is_file():
            print(f"Error: Diff file not found: {diff_path}", file=sys.stderr)
            return 1
        diff_text = diff_path.read_text(encoding="utf-8")
    elif args.git_diff:
        proc = subprocess.run(
            ["git", "diff", args.git_diff],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if proc.returncode != 0:
            print(f"Error running git diff: {proc.stderr}", file=sys.stderr)
            return 1
        diff_text = proc.stdout

    if not adr_paths and not diff_text.strip():
        print("Error: Provide at least --adr, --diff, or --git-diff.", file=sys.stderr)
        return 1

    result = run_review(
        adr_paths=adr_paths,
        diff_text=diff_text,
        mode=args.mode,
        max_diff_chars=args.max_diff_chars,
    )

    rendered = render_json(result) if args.format == "json" else render_markdown(result)
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    else:
        print(rendered)

    if args.fail_on_critical and result.critical_count > 0:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
