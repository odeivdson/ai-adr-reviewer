import json
import urllib.error
import urllib.request
from typing import Protocol

from ai_adr_reviewer.models import Finding, Severity

SYSTEM_RUBRIC_PROMPT = """You are a Staff Software Architect reviewing ADRs and code diffs.
Evaluate:
1. Security (least privilege, secret handling, input validation)
2. Resilience (idempotency, timeouts, retries, DLQs)
3. Observability (structured logging, correlation IDs, metrics)
4. Clean Architecture / SOLID & FinOps trade-offs

Return ONLY valid JSON matching:
{
  "summary": "1-2 sentence architectural assessment",
  "findings": [
    {
      "rule_id": "AI-001",
      "severity": "CRITICAL|WARNING|INFO",
      "dimension": "Security|Resilience|Observability|Design|FinOps",
      "title": "short title",
      "detail": "actionable recommendation"
    }
  ]
}"""


class LLMProvider(Protocol):
    def review(self, prompt: str) -> tuple[list[Finding], str, int]:
        """Return (findings, summary, estimated_tokens)."""
        ...


def estimate_cost_usd(total_tokens: int, usd_per_1m_tokens: float = 0.25) -> float:
    return round((total_tokens / 1_000_000) * usd_per_1m_tokens, 6)


class MockLLMProvider:
    """Deterministic offline provider for local demos and automated tests."""

    def review(self, prompt: str) -> tuple[list[Finding], str, int]:
        approx_tokens = max(120, len(prompt) // 4 + 180)
        findings = [
            Finding(
                rule_id="AI-001",
                severity=Severity.INFO,
                dimension="Resilience",
                title="Verify idempotency and timeout budgets on external calls",
                detail="Ensure asynchronous consumers handle at-least-once duplicates and HTTP/DB clients enforce bounded timeouts.",
            )
        ]
        summary = "Mock semantic review completed: architecture aligns with baseline governance; verify operational resilience boundaries."
        return findings, summary, approx_tokens


class OpenAICompatibleProvider:
    """Zero-dependency OpenAI-compatible /v1/chat/completions client."""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        base_url: str = "https://api.openai.com/v1",
        timeout_seconds: int = 30,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def review(self, prompt: str) -> tuple[list[Finding], str, int]:
        payload = {
            "model": self.model,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_RUBRIC_PROMPT},
                {"role": "user", "content": prompt},
            ],
        }

        req = urllib.request.Request(
            url=f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"LLM API request failed: {exc}") from exc

        choices = raw.get("choices")
        if not isinstance(choices, list) or not choices:
            raise RuntimeError("Malformed LLM API response: missing 'choices'.")

        content = choices[0].get("message", {}).get("content", "")
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("Malformed LLM API response: empty message content.")

        tokens = int(raw.get("usage", {}).get("total_tokens") or (len(prompt) // 4 + 200))
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Malformed LLM JSON content: {exc}") from exc

        findings: list[Finding] = []
        for item in parsed.get("findings", []):
            sev_str = str(item.get("severity", "INFO")).upper()
            severity = Severity(sev_str) if sev_str in Severity.__members__ else Severity.INFO
            findings.append(
                Finding(
                    rule_id=str(item.get("rule_id", "AI-GEN")),
                    severity=severity,
                    dimension=str(item.get("dimension", "Design")),
                    title=str(item.get("title", "Architecture observation")),
                    detail=str(item.get("detail", "")),
                )
            )

        summary = str(parsed.get("summary", "Semantic architecture review completed."))
        return findings, summary, tokens
