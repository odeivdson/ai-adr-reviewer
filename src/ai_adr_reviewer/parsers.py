import re

EXCLUDED_LOCKFILES = (
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "go.sum",
    "poetry.lock",
    "Cargo.lock",
    ".terraform.lock.hcl",
)


def parse_adr_sections(markdown_text: str) -> dict[str, str]:
    """Extract level-2 (##) markdown sections into a normalized lowercase map."""
    sections: dict[str, list[str]] = {}
    current_heading: str | None = None

    for line in markdown_text.splitlines():
        match = re.match(r"^##\s+(.+?)\s*$", line)
        if match:
            current_heading = match.group(1).strip().lower()
            sections.setdefault(current_heading, [])
        elif current_heading is not None:
            sections[current_heading].append(line)

    return {k: "\n".join(v).strip() for k, v in sections.items()}


def filter_and_truncate_diff(diff_text: str, max_chars: int = 16000) -> tuple[str, bool]:
    """Strip noisy lockfile hunks and enforce a FinOps character budget."""
    if not diff_text.strip():
        return "", False

    chunks = re.split(r"(?=^diff --git )", diff_text, flags=re.MULTILINE)
    kept: list[str] = []

    for chunk in chunks:
        if not chunk.strip():
            continue
        first_line = chunk.splitlines()[0]
        if any(lockfile in first_line for lockfile in EXCLUDED_LOCKFILES):
            continue
        kept.append(chunk)

    filtered = "".join(kept)
    if len(filtered) <= max_chars:
        return filtered, False

    return filtered[:max_chars] + "\n... [diff truncated for FinOps token budget]", True


def extract_added_lines(diff_text: str) -> list[tuple[str | None, int, str]]:
    """Return (file_path, line_number, content) for added lines in a unified diff."""
    results: list[tuple[str | None, int, str]] = []
    current_file: str | None = None
    current_line = 0

    for raw_line in diff_text.splitlines():
        if raw_line.startswith("+++ b/"):
            current_file = raw_line[6:].strip()
            continue
        if raw_line.startswith("@@ "):
            m = re.search(r"\+(\d+)", raw_line)
            current_line = int(m.group(1)) if m else 1
            continue
        if raw_line.startswith("+") and not raw_line.startswith("+++"):
            results.append((current_file, current_line, raw_line[1:]))
            current_line += 1
        elif not raw_line.startswith("-") and not raw_line.startswith("diff "):
            current_line += 1

    return results
