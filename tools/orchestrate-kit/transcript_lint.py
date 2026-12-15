"""Privacy and evidence-quality checks for a plain-text agent transcript."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

SECRET_PATTERNS = {
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private key block": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "Google API key": re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"),
    "generic credential assignment": re.compile(
        r"(?i)\b(?:api[_-]?key|secret|password|access[_-]?token)\s*[:=]\s*['\"]?[^\s'\"]{12,}"
    ),
}
UNSUPPORTED_CLAIMS = (
    "guaranteed top 100", "guarantee top 100", "guaranteed rank", "official score improved",
    "leaderboard position improved", "100% winning",
)


def lint_text(text: str) -> dict:
    issues = []
    warnings = []
    for label, pattern in SECRET_PATTERNS.items():
        if pattern.search(text):
            issues.append(f"Possible {label} exposed in transcript")
    lowered = text.lower()
    for phrase in UNSUPPORTED_CLAIMS:
        if phrase in lowered:
            warnings.append(f"Review unsupported performance claim: {phrase}")
    if not text.strip():
        warnings.append("Transcript is empty")
    if len(text) > 2_000_000:
        warnings.append("Transcript exceeds 2 MB; consider retaining a focused trace")
    return {
        "passed": not issues,
        "character_count": len(text),
        "issue_count": len(issues),
        "warning_count": len(warnings),
        "issues": issues,
        "warnings": warnings,
        "note": "This linter checks plain text only; it does not inspect the contents of ZIP archives or prove that tool calls occurred.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcript", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    result = lint_text(args.transcript.read_text(encoding="utf-8", errors="replace"))
    rendered = json.dumps(result, indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    raise SystemExit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
