"""Build a clean challenge bundle without copying local datasets or credentials."""
from __future__ import annotations

import argparse
import zipfile
from pathlib import Path

REQUIRED = (
    Path("code.zip"),
    Path("output.csv"),
    Path("chat_transcript.zip"),
    Path("evaluation/evaluation.md"),
    Path("evaluation/usage_report.md"),
)
FORBIDDEN_PARTS = {".git", ".venv", "venv", "__pycache__", "dataset", "node_modules"}
FORBIDDEN_NAMES = {".env", ".env.local", "credentials", "secrets.json"}


def validate_inputs(root: Path) -> list[str]:
    problems = [f"Missing required artifact: {p}" for p in REQUIRED if not (root / p).is_file()]
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in FORBIDDEN_PARTS for part in path.parts) or path.name in FORBIDDEN_NAMES:
            problems.append(f"Sensitive or local-only path present: {path.relative_to(root)}")
    return problems


def package(root: Path, destination: Path) -> dict:
    root = root.resolve()
    destination = destination.resolve()
    problems = validate_inputs(root)
    if problems:
        return {"passed": False, "problems": problems, "bundle": None}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for relative in REQUIRED:
            archive.write(root / relative, relative.as_posix())
    with zipfile.ZipFile(destination, "r") as archive:
        bad = archive.testzip()
        names = set(archive.namelist())
    expected = {p.as_posix() for p in REQUIRED}
    if bad:
        problems.append(f"Corrupt ZIP member: {bad}")
    if names != expected:
        problems.append("Bundle contents differ from the required artifact list")
    return {"passed": not problems, "problems": problems,
            "bundle": str(destination), "files": sorted(names)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, default=Path("submission_bundle.zip"))
    args = parser.parse_args()
    result = package(args.root, args.output)
    print(result)
    raise SystemExit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
